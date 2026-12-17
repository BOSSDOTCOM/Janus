// Test hook appears before the search subject, after the E9 reference implementation.
struct Stop{};
const Ref *whole;
U observed=0,good=0,interruptions=0,errors=0;
bool collide=false;
int fault=0,stop=0;
int judge(int p,int a,int b,const unsigned short* moves,const Answer& z,bool backed){
    if(stop&&!--stop)throw Stop{};
    auto ref=whole;
    for(int i=0;i<p;++i)ref=&ref->child(moves[i]);
    validate(z.value,a,b,ref->v);
    if(backed|| (a<z.value&&z.value<b)){
        insist(z.value==ref->v,"false exact");
        ref->line(z.line);
        good++;
    }
    observed++;
    return z.value;
}
