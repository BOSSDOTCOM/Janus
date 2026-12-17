// Offline layout audit, no search or timing tests.
#include "../memory.h"
#include <iostream>
#include <cstddef>
template<int M> void inspect(int capacity){
    using T=mem::Record<M>;
    mem::Bank<M> t(capacity);
    std::cout << M << ',' << capacity << ',' << sizeof(T) << ',' << alignof(T)
              << ',' << offsetof(T,lower) << ',' << offsetof(T,upper) << ',' << sizeof(mem::Bank<M>)
              << ',' << sizeof(mem::Worker<M>) << ',' << t.data.size()*sizeof(T)
              << ',' << t.data.capacity()*sizeof(T) << '\n';
}
int main(){
    using namespace janus;
    std::cout<<"Base full search "<<sizeof(full::Search)<<" E9 worker "<<sizeof(proof::detail::Worker)
        <<" proof slot "<<sizeof(proof::detail::Slot)<<" E9 lower offset "<<offsetof(proof::detail::Slot,lower)
        <<" Stats "<<sizeof(mem::Counts)<<" lifecycle "<<sizeof(mem::Life)<<" board "<<sizeof(Board)<<"\n";
    static_assert(sizeof(proof::detail::Slot)==184);
    std::cout<<"method,slots,entry,align,offsetLo,offsetHi,bank,worker,payload,capacityBytes\n";
    inspect<0>(1024);inspect<1>(1024);inspect<2>(89);inspect<4>(409);inspect<5>(682);
    inspect<14>(680);inspect<6>(1024);inspect<24>(1024);inspect<6>(11776);
}
