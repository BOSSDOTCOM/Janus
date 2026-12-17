struct Admit{int type,need;};
inline Admit plan(int mode,int depth){
    switch(mode){
    case 13:return {2,1};
    case 14:return {0,1};
    case 15:return {1,1};
    case 18:return {0,16384};
    case 19:return {0,0};
    case 50:return {0,1};
    case 51:return {0,(depth>=2?1:16384)};
    case 52:return {0,4};
    case 53:return {0,(depth>=2?4:16384)};
    case 54:return {0,9};
    case 55:return {0,(depth>=2?9:16384)};
    case 56:return {0,25};
    case 57:return {0,(depth>=2?25:16384)};
    case 58:return {1,1};
    case 59:return {1,(depth>=2?1:16384)};
    case 60:return {1,4};
    case 61:return {1,(depth>=2?4:16384)};
    case 62:return {1,9};
    case 63:return {1,(depth>=2?9:16384)};
    case 64:return {1,25};
    case 65:return {1,(depth>=2?25:16384)};
    case 66:return {2,1};
    case 67:return {2,(depth>=2?1:16384)};
    case 68:return {2,4};
    case 69:return {2,(depth>=2?4:16384)};
    case 70:return {2,9};
    case 71:return {2,(depth>=2?9:16384)};
    case 72:return {2,25};
    case 73:return {2,(depth>=2?25:16384)};
    default:return {-1,0};
    }
}
