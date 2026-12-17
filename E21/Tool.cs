using System;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Runtime.InteropServices;
sealed partial class Tool {
    static JavaScriptSerializer J=new JavaScriptSerializer{MaxJsonLength=500000000};
    static int[] Keys(string line){return line.Split(new[]{' '},StringSplitOptions.RemoveEmptyEntries).Select(Board.Move).ToArray();}
    static object Info(List<Board> h,string pv,int cp,bool walk){
        var x=h.Last();var leg=new int[256];int n=x.Legal(leg,false,false);
        string fen=x.ToString(),end=Board.End(h);
        int[] path=Keys(pv);
        bool cap=path.Length>0&&x.Capture(path[0]),promo=path.Length>0&&(path[0]&7)!=0;
        var frames=new List<string>();
        foreach(int k in path){h.Add(h.Last().Push(k));if(walk)frames.Add(h.Last().ToString());}
        x.Start();
        return new {fen,end,check=x.Check(),cap,promo,n,h=x.Conventional(),net=x.Neural(),packed=x.Packed(cp),frames,
            moves=walk?leg.Take(n).Select(Board.Uci).ToArray():null};
    }
    static long Perft(Board x,int d){
        int[] a=new int[256];int n=x.Legal(a,false,false);
        if(d==1)return n;long count=0;
        for(int i=0;i<n;i++)count+=Perft(x.Next(a[i]),d-1);
        return count;
    }
    static object ProcessLine(string msg){
        var f=msg.Split('|');
        if(f[0]=="perft")return Perft(Board.Fen(f[1]),int.Parse(f[2]));
        if(f[0]=="fen")return Info(new List<Board>{Board.Fen(f[1])},f[2],int.Parse(f[3]),true);
        if(f[0]=="affinity"){
            var p=Process.GetCurrentProcess();
            return new {mask=p.ProcessorAffinity.ToInt64(),pid=p.Id,hz=Stopwatch.Frequency};
        }
        var h=Board.History(f[1]);
        if(f[0]=="info"||f[0]=="walk")return Info(h,f[2],int.Parse(f[3]),f[0]=="walk");
        if(f[0]=="solve")return new Solve(h,f[2]=="N",f[3]=="1",f[4]=="1",f[5]==""?null:Keys(f[5]),
            f[6]==""?(int?)null:int.Parse(f[6]),f[7]=="1",f[8]==""?(int?)null:Board.Move(f[8])).Run(f[9]=="1");
        throw new Exception("unknown job");
    }
    public static int Main(string[] args){
        try {
            if(args[0]=="pin"){
                using(var proc=Process.GetCurrentProcess()){
                    proc.ProcessorAffinity=(IntPtr)(1<<int.Parse(args[1]));
                    if(proc.ProcessorAffinity.ToInt64()!=(1<<int.Parse(args[1])))throw new Exception("affinity");
                    var child=Process.Start(new ProcessStartInfo("node.exe",string.Join(" ",args.Skip(2))){UseShellExecute=false});
                    child.WaitForExit();return child.ExitCode;
                }
            }
            Board.Load(args[0],args[1]);
            string text;
            while((text=Console.ReadLine())!=null)Console.WriteLine(J.Serialize(ProcessLine(text)));
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
        return 0;
    }
}
