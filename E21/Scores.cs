using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;

// Same 17 measurements as E20/terms.h, independent generation from mailbox geometry.
// Also the exact packed trainer record used to price admission through conversion.
sealed partial class Board {
    static readonly int[] Weights={1,2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1};
    int[] features=new int[17];
    internal int Conventional(){
        int[] f=features;
        Array.Clear(f,0,17);
        ulong wp=0,bp=0;
        for(int i=0;i<64;i++)if(b[i]==1)wp|=1UL<<i;else if(b[i]==7)bp|=1UL<<i;
        for(int c=0;c<2;c++){
            int sign=c==side?1:-1,bishops=0;
            ulong own=c==0?wp:bp,other=c==0?bp:wp,zone=Zone[king[1-c]],seen=0;
            for(int i=0;i<64;i++){
                int j=b[i]-1-c*6;if((uint)j>=6)continue;
                int x=i%8,y=(i/8)^(c*7);
                f[0]+=sign*Value[j];
                ulong file=0x0101010101010101UL<<x;
                if(j==0){
                    f[2]+=sign*y;
                    if((x==3||x==4)&&y>=2&&y<=4)f[7]+=sign;
                    ulong near=(x==0?0:file>>1)|(x==7?0:file<<1);
                    if((seen&file)!=0)f[8]+=sign;
                    seen|=file;
                    if((near&own)==0)f[9]+=sign;
                    ulong ahead=c==0?ulong.MaxValue<<(i/8*8+8):(1UL<<(i/8*8))-1;
                    if((ahead&(near|file)&other)==0)f[10]+=sign*(y-1)*(y-1);
                    if(x==0||x==7)f[12]+=sign*(y-1);
                }else{
                    if(j<=2){f[3]+=sign*(Math.Min(x,7-x)+Math.Min(y,7-y));if(y>0)f[4]+=sign;}
                    if(j==2&&++bishops==2)f[6]+=sign;
                    if(j==3&&(own&file)==0)f[11]+=sign;
                    if(j==5){
                        if(x==3||x==4)f[13]+=sign;
                        if(y>0)f[13]+=sign;
                        if(y<7)for(int u=0;u<3;u++){
                            int sq=(i/8+1-2*c)*8+Math.Max(1,Math.Min(6,x))-1+u;
                            if(b[sq]==1+6*c)f[14]-=sign;
                        }
                    }
                    int count=0;ulong reach=0;
                    if(j==1){
                        foreach(int t in Knights[i]){reach|=1UL<<t;if(b[t]==0||Color(b[t])!=c)count++;}
                    }else for(int d=j==2?4:0;d<(j==3?4:8);d++)
                        foreach(int t in Rays[i][d]){reach|=1UL<<t;count++;if(b[t]!=0)break;}
                    f[j==5?15:j==1?5:1]+=sign*count;
                    if(j!=5&&(reach&zone)!=0)f[16]-=sign;
                }
            }
        }
        int v=0;for(int j=0;j<17;j++)v+=f[j]*Weights[j];
        return Math.Max(-26000,Math.Min(26000,v));
    }
    internal string Packed(int cp){
        Conventional();var stream=new MemoryStream();
        using(var w=new BinaryWriter(stream)){
            int n=0;
            for(int p=1;p<=12;p++)for(int s=0;s<64;s++)if(b[s]==p){w.Write((ushort)((p-1)*64+s));n++;}
            for(int j=n;j<32;j++)w.Write((ushort)0);
            w.Write((short)cp);w.Write((short)features[0]);w.Write((byte)n);w.Write((byte)side);
            w.Write((byte)king[0]);w.Write((byte)king[1]);for(int j=1;j<17;j++)w.Write((short)features[j]);
        }
        return Convert.ToBase64String(stream.ToArray());
    }
    static short[][] W;
    static int bias;
    internal static void Load(string file,string id){
        var data=File.ReadAllBytes(file);
        string payload=BitConverter.ToString(SHA256.Create().ComputeHash(data,0,data.Length-64)).Replace("-","").ToLowerInvariant();
        if(data.Length!=98800||id!=payload||Encoding.ASCII.GetString(data,data.Length-64,64)!=payload)throw new Exception("model identity");
        var r=new BinaryReader(new MemoryStream(data));
        foreach(int x in new[]{0x30324e4a,1,64,1,768,1,1024,8,8192,26000,1})if(r.ReadInt32()!=x)throw new Exception("JN20");
        bias=r.ReadInt32();W=new short[771][];
        for(int j=0;j<771;j++){
            W[j]=new short[64];
            for(int i=0;i<64;i++)W[j][i]=r.ReadInt16();
        }
    }
    internal int[][] acc={new int[64],new int[64]};
    internal int material;
    internal static int Index(int p,int piece,int square){return (((Color(piece)^p)*6+Type(piece))<<6)+(square^(56*p));}
    internal void Edit(int piece,int s,int sign){
        if(piece==0)return;
        material+=sign*(Color(piece)==0?1:-1)*Value[Type(piece)];
        for(int p=0;p<2;p++){
            var v=W[Index(p,piece,s)];var a=acc[p];
            for(int j=0;j<64;j++)a[j]+=sign*v[j];
        }
    }
    internal void Start(){
        material=0;
        for(int p=0;p<2;p++)for(int j=0;j<64;j++)acc[p][j]=W[768][j];
        for(int s=0;s<64;s++)Edit(b[s],s,1);
    }
    internal void Step(Board parent,int k){
        for(int p=0;p<2;p++)Array.Copy(parent.acc[p],acc[p],64);
        material=parent.material;
        int s=k>>9,t=k>>3&63,j=Type(parent.b[s]);
        Edit(parent.b[s],s,-1);Edit(b[t],t,1);
        int g=j==0&&t==parent.ep?t^8:t;
        Edit(parent.b[g],g,-1);
        if(j==5&&Math.Abs(s-t)==2){
            int u=parent.side*56+(s<t?7:0);
            Edit(parent.b[u],u,-1);Edit(b[(s+t)/2],(s+t)/2,1);
        }
    }
    internal int Neural(){
        long total=bias*8192L;
        for(int p=0;p<2;p++){
            var a=acc[p^side];var w=W[769+p];
            for(int j=0;j<64;j++){
                int v=Math.Min(1024,Math.Max(0,a[j]));
                total+=((v*v+64)>>7)*w[j];
            }
        }
        int cp=(side==0?material:-material)+(int)((total+(total>=0?32768:-32768))/65536);
        return Math.Max(-26000,Math.Min(26000,cp));
    }
}
