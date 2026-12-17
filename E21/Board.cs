using System;
using System.Collections.Generic;
using System.Text;
using System.IO;
using System.Linq;

// Independent mailbox walk, a1=0. A move has Janus's public from/to/promotion key.
sealed partial class Board {
    internal const string Alphabet=".PNBRQKpnbrqk";
    internal const string Initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    internal static readonly int[] Value={100,320,330,500,900,0,0};
    static int[] Keep=Enumerable.Repeat(15,64).ToArray();
    internal static int[][] Knights=new int[64][], Kings=new int[64][];
    internal static int[][][] Rays=new int[64][][];
    internal static ulong[] Zone=new ulong[64], Terms=new ulong[850];
    internal int[] b=new int[64], king=new int[2];
    internal int side,rights,ep=-1,half,full=1;
    internal ulong key;
    internal static ulong Mix(ulong x){
        x=(x^(x>>30))*0xbf58476d1ce4e5b9UL;
        x=(x^(x>>27))*0x94d049bb133111ebUL;
        return x^(x>>31);
    }
    static Board(){
        for(int i=0;i<Terms.Length;i++)Terms[i]=Mix((ulong)(i+1)*0x9e3779b97f4a7c15UL);
        for(int c=0;c<2;c++){
            Keep[56*c+4]^=3<<(2*c);Keep[56*c]^=2<<(2*c);Keep[56*c+7]^=1<<(2*c);
        }
        for(int s=0;s<64;s++){
            var k=new List<int>();var n=new List<int>();
            for(int i=0;i<64;i++){
                int dx=Math.Abs(s%8-i%8),dy=Math.Abs(s/8-i/8);
                if(dx*dy==2)n.Add(i);
                if(Math.Max(dx,dy)==1){k.Add(i);Zone[s]|=1UL<<i;}
            }
            Knights[s]=n.ToArray();Kings[s]=k.ToArray();
            Rays[s]=new int[8][];int j=0;
            foreach(int step in new[]{1,-1,8,-8,7,-7,9,-9}){
                var ray=new List<int>();
                for(int t=s+step;t>=0&&t<64&&Math.Abs(t%8-(t-step)%8)<=1;t+=step)ray.Add(t);
                Rays[s][j++]=ray.ToArray();
            }
        }
    }
    internal static int Type(int p){return (p-1)%6;}
    internal static int Color(int p){return (p-1)/6;}
    internal static int Square(string s,int at){return (s[at]-'a')+8*(s[at+1]-'1');}
    internal static string Coord(int x){return ""+(char)('a'+x%8)+(char)('1'+x/8);}
    internal static string Uci(int k){return Coord(k>>9)+Coord((k>>3)&63)+((k&7)==0?"":" nbrq"[k&7].ToString());}
    internal static int Move(string u){return 512*Square(u,0)+8*Square(u,2)+(u.Length>4?" nbrq".IndexOf(u[4]):0);}
    internal static Board Fen(string fen){
        var x=new Board();var f=fen.Split(' ');int sq=56;
        foreach(char ch in f[0]){
            if(ch=='/')sq-=16;
            else if(char.IsDigit(ch))sq+=ch-'0';
            else {int p=Alphabet.IndexOf(ch);x.b[sq]=p;if(Type(p)==5)x.king[Color(p)]=sq;sq++;}
        }
        x.side=f[1]=="w"?0:1;
        if(f[2]!="-")foreach(char c in f[2])x.rights|=1<<"KQkq".IndexOf(c);
        if(f[3]!="-")x.ep=Square(f[3],0);
        if(f.Length>4)x.half=int.Parse(f[4]);if(f.Length>5)x.full=int.Parse(f[5]);
        x.Refresh();return x;
    }
    public override string ToString(){
        var z=new StringBuilder();
        for(int r=7;r>=0;r--){
            int gaps=0;
            for(int s=8*r;s<8*r+8;s++)if(b[s]==0)gaps++;else{
                if(gaps!=0)z.Append(gaps);gaps=0;z.Append(Alphabet[b[s]]);
            }
            if(gaps!=0)z.Append(gaps);if(r!=0)z.Append('/');
        }
        z.Append(side==0?" w ":" b ");if(rights==0)z.Append('-');
        for(int i=0;i<4;i++)if((rights&(1<<i))!=0)z.Append("KQkq"[i]);
        return z+" "+(ep<0?"-":Coord(ep))+" "+half+" "+full;
    }
    internal bool Attacked(int s,int by){
        int off=by*6,baseSq=s+(by==0?-8:8);
        if(baseSq>=0&&baseSq<64&&((s%8>0&&b[baseSq-1]==off+1)||(s%8<7&&b[baseSq+1]==off+1)))return true;
        foreach(int t in Knights[s])if(b[t]==off+2)return true;
        if((Zone[s]&(1UL<<king[by]))!=0)return true;
        for(int j=0;j<8;j++){
            foreach(int t in Rays[s][j])if(b[t]!=0){
                int a=b[t]-off;
                if(a==5||a==(j<4?4:3))return true;
                break;
            }
        }
        return false;
    }
    internal bool Check(){return Attacked(king[side],1-side);}
    bool Safe(int s,int t,int gone){
        int a=b[s],v=b[t],removed=gone<0?0:b[gone];
        b[s]=0;b[t]=a;if(gone>=0)b[gone]=0;
        bool ok=!Attacked(Type(a)==5?t:king[side],1-side);
        b[s]=a;b[t]=v;if(gone>=0)b[gone]=removed;
        return ok;
    }
    internal int Effective(){
        if(ep<0)return -1;
        int g=ep^8;
        for(int file=-1;file<=1;file+=2)if((uint)(g%8+file)<8&&b[g+file]==1+side*6&&Safe(g+file,ep,g))return ep;
        return -1;
    }
    internal void Refresh(){
        int e=Effective();key=Terms[768+side]^Terms[770+rights]^(e<0?0UL:Terms[786+e]);
        for(int i=0;i<64;i++)if(b[i]!=0)key^=Terms[(b[i]-1)*64+i];
    }
    internal bool Same(Board o){
        if(side!=o.side||rights!=o.rights||Effective()!=o.Effective())return false;
        return Input(o);
    }
    internal bool Input(Board o){
        if(side!=o.side)return false;
        for(int i=0;i<64;i++)if(b[i]!=o.b[i])return false;
        return true;
    }
    internal bool Dead(){
        int n=0,colors=0;
        for(int i=0;i<64;i++)if(b[i]!=0){
            int j=Type(b[i]);
            if(j==1)n++;else if(j==2)colors|=1<<((i^(i>>3))&1);else if(j!=5)return false;
        }
        return n==0?colors!=3:n==1&&colors==0;
    }
    internal bool Capture(int k){return b[(k>>3)&63]!=0||(Type(b[k>>9])==0&&((k>>3)&63)==ep);}
    internal int Victim(int k){
        int t=(k>>3)&63;
        return b[t]!=0?Type(b[t]):(Type(b[k>>9])==0&&t==ep?0:6);
    }
    internal void After(Board x,int k){
        int s=k>>9,t=(k>>3)&63,p=k&7,a=x.b[s],c=x.side,j=Type(a);
        Array.Copy(x.b,b,64);king[0]=x.king[0];king[1]=x.king[1];
        half=j==0||b[t]!=0?0:x.half+1;full=x.full+c;
        side=1-c;rights=x.rights&Keep[s]&Keep[t];ep=j==0&&Math.Abs(s-t)==16?(s+t)/2:-1;
        b[s]=0;b[t]=p!=0?1+6*c+p:a;
        if(j==0&&t==x.ep)b[t^8]=0;
        if(j==5){
            king[c]=t;
            if(Math.Abs(s-t)==2){b[56*c+(s<t?7:0)]=0;b[(s+t)/2]=4+6*c;}
        }
        Refresh();
    }
    internal Board Next(int k){var x=new Board();x.After(this,k);return x;}
    internal Board Push(int k){
        var a=new int[256];if(Array.IndexOf(a,k,0,Legal(a,false,false))<0)throw new Exception("illegal "+Uci(k)+" "+this);
        return Next(k);
    }
    bool Emit(int[] a,ref int n,bool one,int s,int t,int gone){
        if(!Safe(s,t,gone))return false;
        int k=(s<<9)+(t<<3);
        if(Type(b[s])==0&&(t<8||t>=56))for(int j=1;j<5;j++)a[n++]=k+j;
        else a[n++]=k;
        return one;
    }
    internal int Legal(int[] a,bool narrow,bool one){
        int n=0;
        for(int s=0;s<64;s++){
            if(b[s]==0||Color(b[s])!=side)continue;
            int j=Type(b[s]);
            if(j==0){
                int step=side==0?8:-8,y=s+step;
                if(b[y]==0&&(!narrow||y<8||y>=56)){
                    if(Emit(a,ref n,one,s,y,-1))return n;
                    if((s/8==(side==0?1:6))&&b[y+step]==0&&Emit(a,ref n,one,s,y+step,-1))return n;
                }
                for(int dx=-1;dx<=1;dx+=2){
                    int t=y+dx;if((uint)(s%8+dx)>=8)continue;
                    if((t==ep||b[t]!=0&&Color(b[t])!=side)&&Emit(a,ref n,one,s,t,t==ep?t^8:-1))return n;
                }
            }else if(j==1||j==5){
                foreach(int t in (j==1?Knights[s]:Kings[s])){
                    if(b[t]!=0?Color(b[t])==side:narrow)continue;
                    if(Emit(a,ref n,one,s,t,-1))return n;
                }
                if(j==5&&!narrow&&(rights>>(2*side)&3)!=0&&!Check()){
                    for(int q=0;q<=1;q++)if((rights&(1<<(2*side+q)))!=0){
                        int d=1-2*q,rook=56*side+(q==0?7:0);
                        if(b[rook]!=4+6*side||b[s+d]!=0||b[s+2*d]!=0||(q==1&&b[s-3]!=0))continue;
                        if(Safe(s,s+d,-1)&&Emit(a,ref n,one,s,s+2*d,-1))return n;
                    }
                }
            }else {
                for(int dir=j==2?4:0;dir<(j==3?4:8);dir++)
                foreach(int t in Rays[s][dir]){
                    if(b[t]!=0&&Color(b[t])==side)break;
                    if((b[t]!=0||!narrow)&&Emit(a,ref n,one,s,t,-1))return n;
                    if(b[t]!=0)break;
                }
            }
        }
        return n;
    }
    internal int San(string san){
        string v=san.TrimEnd('+','#');bool castle=v=="O-O"||v=="O-O-O";
        int j=castle?5:"PNBRQK".IndexOf(v[0]),pr=0;
        if(j<0)j=0;
        if(v.Length>2&&v[v.Length-2]=='='){pr=" NBRQ".IndexOf(v.Last());v=v.Substring(0,v.Length-2);}
        int dest=castle?side*56+(v.Length==3?6:2):Square(v,v.Length-2);
        string dis=castle?"":v.Substring(0,v.Length-2).TrimEnd('x');
        if(j>0&&!castle)dis=dis.Substring(1);
        int[] a=new int[256];int n=Legal(a,false,false),key0=-1;
        for(int i=0;i<n;i++){
            int k=a[i];if((k&511)!=dest*8+pr||Type(b[k>>9])!=j||Capture(k)!=v.Contains("x"))continue;
            string pos=Coord(k>>9);if(!dis.All(c=>pos.Contains(c)))continue;
            if(key0!=-1)throw new Exception("ambiguous SAN");key0=k;
        }
        if(key0<0)throw new Exception("invalid SAN "+san+" "+this);
        return key0;
    }
    internal static List<Board> History(string text){
        var h=new List<Board>{Fen(Initial)};
        foreach(string u in text.Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries))h.Add(h.Last().Push(Move(u)));
        return h;
    }
    internal static string End(List<Board> h){
        var x=h.Last();if(x.Legal(new int[256],false,true)==0)return x.Check()?"mate":"stalemate";
        if(x.Dead())return "dead";if(x.half>=100)return "fifty";
        if(h.Count(o=>x.Same(o))>=3)return "threefold";return "";
    }
}
