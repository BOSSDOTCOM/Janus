inline int allowance(int m,int v,int a,int d,int w){
 switch(m){
 case 20:return (true)?v/2:10;
 case 21:return (true)?v/6:10;
 case 22:return (d>=2)?v/2:10;
 case 23:return (d>=2)?v/6:10;
 case 24:return (d==1)?v/2:10;
 case 25:return (d==1)?v/6:10;
 case 26:return (w==1)?v/2:10;
 case 27:return (w==1)?v/6:10;
 case 28:return (true)?a/2:10;
 case 29:return (true)?a/6:10;
 case 30:return (d>=2)?a/2:10;
 case 31:return (d>=2)?a/6:10;
 case 32:return (d==1)?a/2:10;
 case 33:return (d==1)?a/6:10;
 case 34:return (w==1)?a/2:10;
 case 35:return (w==1)?a/6:10;
 case 36:return (true)?(a==320||a==330?330:0)/2:10;
 case 37:return (true)?(a==320||a==330?330:0)/6:10;
 case 38:return (d>=2)?(a==320||a==330?330:0)/2:10;
 case 39:return (d>=2)?(a==320||a==330?330:0)/6:10;
 case 40:return (d==1)?(a==320||a==330?330:0)/2:10;
 case 41:return (d==1)?(a==320||a==330?330:0)/6:10;
 case 42:return (w==1)?(a==320||a==330?330:0)/2:10;
 case 43:return (w==1)?(a==320||a==330?330:0)/6:10;
 default:return 0;
 }
}
