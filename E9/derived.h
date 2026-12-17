#pragma once
inline int derived(int p,int d,int ply,int i,int,int){
    switch(p){
    case 20:return (d>=2)?(i==1?0:1):0;
    case 21:return (d>=2)?(i==1?0:32):0;
    case 22:return (d>=2)?(i==1?1:1):0;
    case 23:return (d>=2)?(i==1?1:32):0;
    case 24:return (d>=2)?(i==1?16:1):0;
    case 25:return (d>=2)?(i==1?16:32):0;
    case 26:return (d>=3)?(i==1?0:1):0;
    case 27:return (d>=3)?(i==1?0:32):0;
    case 28:return (d>=3)?(i==1?1:1):0;
    case 29:return (d>=3)?(i==1?1:32):0;
    case 30:return (d>=3)?(i==1?16:1):0;
    case 31:return (d>=3)?(i==1?16:32):0;
    case 32:return (ply>0)?(i==1?0:1):0;
    case 33:return (ply>0)?(i==1?0:32):0;
    case 34:return (ply>0)?(i==1?1:1):0;
    case 35:return (ply>0)?(i==1?1:32):0;
    case 36:return (ply>0)?(i==1?16:1):0;
    case 37:return (ply>0)?(i==1?16:32):0;
    case 38:return (ply==0||d>=3)?(i==1?0:1):0;
    case 39:return (ply==0||d>=3)?(i==1?0:32):0;
    case 40:return (ply==0||d>=3)?(i==1?1:1):0;
    case 41:return (ply==0||d>=3)?(i==1?1:32):0;
    case 42:return (ply==0||d>=3)?(i==1?16:1):0;
    case 43:return (ply==0||d>=3)?(i==1?16:32):0;
    default:return 0;
    }
}
