using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;

// Diagnostic implementation of sequential PVS and Q4. No training or UCI clock here.
sealed class Solve {
    const int Inf=32000;
    sealed class Entry {
        public int[] path;
        public int d,low=-Inf,high=Inf;
        public Board b;
        public bool Valid(int[] trail,int p,int depth,Board x){
            if(d!=depth||p!=path.Length)return false;
            for(int i=0;i<p;i++)if(path[i]!=trail[i]){
                return x.half<4-depth&&b.half<4-depth&&b.Same(x);
            }
            return true;
        }
    }
    sealed class Row {
        public Board pos=new Board();
        public int[] moves=new int[256],priority=new int[256],line=new int[10];
        public int len,first,second;
    }
    readonly List<Board> past;
    readonly Row[] rows=Enumerable.Range(0,10).Select(i=>new Row()).ToArray();
    readonly int[] trail=new int[10],hist=new int[8192],tips=new int[2048];
    readonly ulong[] keys=new ulong[2048];
    int[] prev=new int[0],target;
    Board input;
    readonly Entry[] cache;
    readonly bool neural, trace, shared;
    readonly int? change;
    readonly int? only;
    int iteration;
    int nodes,evals,qnodes,probes,writes,hits,retries;
    MemoryStream tape=new MemoryStream();
    List<object> demands=new List<object>();
    internal Solve(List<Board> h,bool net,bool reuse,bool record,int[] path,int? set,bool all,int? force){
        past=h;neural=net;trace=record;target=path;shared=all;change=set;only=force;
        if(reuse)cache=new Entry[4092];
        if(set!=null&&reuse)throw new Exception("cache forbidden");
        rows[0].pos=h.Last();
        if(net)rows[0].pos.Start();
        if(target!=null){input=rows[0].pos;foreach(int k in path)input=input.Push(k);}
    }
    bool Draw(int p,Board x){
        if(x.half>=100||x.Dead())return true;
        if(x.half<8)return false;
        int n=1;
        for(int i=p-2;i>=p-x.half&&i> -past.Count;i-=2){
            Board f=i<0?past[past.Count-1+i]:rows[i].pos;
            if(f.key==x.key&&x.Same(f)&&++n>=3)return true;
        }
        return false;
    }
    int Score(int p,Board x){
        evals++;
        int raw=neural?x.Neural():x.Conventional();
        if(trace&&iteration==4){
            tape.WriteByte((byte)p);
            for(int i=0;i<p;i++){tape.WriteByte((byte)trail[i]);tape.WriteByte((byte)(trail[i]>>8));}
            tape.WriteByte((byte)raw);tape.WriteByte((byte)(raw>>8));
        }
        if(input!=null&&input.Input(x)){
            bool exact=target.Length==p;
            for(int i=0;exact&&i<p;i++)exact=target[i]==trail[i];
            bool apply=change.HasValue&&(shared||exact);
            demands.Add(new {d=iteration,pv=trail.Take(p).Select(Board.Uci).ToArray(),fen=x.ToString(),raw,exact,apply});
            if(apply)return change.Value;
        }
        return raw;
    }
    int Rank(Board x,int k,Row row,int pv,int tt,bool tactical){
        int pr=k&7,v=x.Victim(k),gain=Board.Value[v]+(pr==0?0:Board.Value[pr]);
        if(tactical)return 32768*gain-k;
        if(k==pv)return 9000000;
        if(k==tt)return 8000000;
        if(v!=6||pr!=0){
            int s=k>>9,piece=x.b[s],val=Board.Value[Board.Type(piece)];
            bool risky=false;
            if(v!=6&&pr==0&&val>Board.Value[v]+10){
                x.b[s]=0;risky=x.Attacked((k>>3)&63,1-x.side);x.b[s]=piece;
            }
            return (risky?500000:4000000)+16*gain-val;
        }
        if(k==row.first)return 3000000;
        if(k==row.second)return 2000000;
        int z=hist[4096*x.side+(k>>3)];return z==0?0:1000000+z;
    }
    int Search(int p,int d,int q,int alpha,int beta,bool follow,out bool known){
        Row row=rows[p];Board x=row.pos;row.len=0;nodes++;if(d==0)qnodes++;
        known=true;int best=-Inf,initial=alpha;
        bool use=cache!=null&&d>0&&p>0;
        int index=use?(int)(x.key%4092):-1;
        if(use){
            probes++;
            Entry entry=cache[index];
            if(entry!=null&&(entry.high<=alpha||entry.low>=beta)&&entry.Valid(trail,p,d,x)){
                hits++;known=false;return entry.high<=alpha?entry.high:entry.low;
            }
        }
        bool check=x.Check(),draw=Draw(p,x);
        int[] a=row.moves,r=row.priority;
        if((d==0&&q==0)||draw){
            best=x.Legal(a,false,true)==0?(check?p-30000:0):draw?0:Score(p,x);
        }else{
            int n=x.Legal(a,d==0&&!check,false);
            if(n==0&&(d>0||check||x.Legal(a,false,true)==0))best=check?p-30000:0;
            else{
                if(p==0&&only.HasValue){
                    if(Array.IndexOf(a,only.Value,0,n)<0)throw new Exception("force illegal");
                    a[0]=only.Value;n=1;
                }
                known=false;
                if(d==0&&!check){
                    best=Score(p,x);known=true;
                    if(best>=beta){known=n==0;return best;}
                    alpha=Math.Max(alpha,best);
                }
                int slot=(int)(x.key&2047),pv=follow&&p<prev.Length?prev[p]:-1,tt=keys[slot]==x.key?tips[slot]:-1;
                for(int i=0;i<n;i++){
                    int k=a[i],rank=Rank(x,k,row,pv,tt,d==0),u=i;
                    while(u>0&&(r[u-1]<rank||r[u-1]==rank&&a[u-1]>k)){
                        r[u]=r[u-1];a[u]=a[u-1];u--;
                    }
                    r[u]=rank;a[u]=k;
                }
                int choice=-1;
                for(int i=0;i<n;i++){
                    int k=a[i];trail[p]=k;Row child=rows[p+1];
                    child.pos.After(x,k);if(neural)child.pos.Step(x,k);
                    bool scout=d>0&&i>0&&beta>alpha+1,proof;
                    int v=-Search(p+1,d>0?d-1:0,d>0?q:q-1,scout?-alpha-1:-beta,-alpha,k==pv,out proof);
                    if(scout&&v>alpha&&v<beta){
                        retries++;v=-Search(p+1,d-1,q,-beta,-alpha,k==pv,out proof);
                    }
                    if(v>best){
                        best=v;choice=k;known=proof;row.line[0]=k;row.len=1+child.len;
                        Array.Copy(child.line,0,row.line,1,child.len);
                    }
                    if(best>=beta){
                        known=known&&i+1==n;
                        if(d>0&&(k&7)==0&&!x.Capture(k)){
                            if(k!=row.first){row.second=row.first;row.first=k;}
                            int j=4096*x.side+(k>>3);hist[j]+=d*d-(hist[j]*d*d)/16384;
                        }
                        break;
                    }
                    alpha=Math.Max(alpha,best);
                }
                if(d>0&&choice>=0){keys[slot]=x.key;tips[slot]=choice;}
            }
        }
        if(use){
            writes++;
            Entry e=cache[index];
            if(e==null||!e.Valid(trail,p,d,x)){
                var copy=new Board();Array.Copy(x.b,copy.b,64);copy.king[0]=x.king[0];copy.king[1]=x.king[1];
                copy.side=x.side;copy.ep=x.ep;copy.rights=x.rights;copy.half=x.half;
                e=cache[index]=new Entry{d=d,path=trail.Take(p).ToArray(),b=copy};
            }
            if(known||best>initial)e.low=Math.Max(best,e.low);
            if(known||best<beta)e.high=Math.Min(best,e.high);
            if(e.low>e.high)throw new Exception("crossed bounds");
        }
        return best;
    }
    internal object Run(bool single){
        List<object> it=new List<object>();
        for(iteration=single?4:1;iteration<=4;iteration++){
            bool backed;int score=Search(0,iteration,4,-Inf,Inf,true,out backed);
            if(!backed)throw new Exception("unproved");
            prev=rows[0].line.Take(rows[0].len).ToArray();
            it.Add(new {d=iteration,score,nodes,pv=prev.Select(Board.Uci).ToArray()});
        }
        return new {it,evals,qnodes,probes,writes,hits,retries,demands,tape=trace?Convert.ToBase64String(tape.ToArray()):null};
    }
}
