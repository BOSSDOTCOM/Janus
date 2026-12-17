return 5*std::popcount(x&0xa55aa55a5aa55a5aULL)+10*std::popcount(x&0x66c3993c3c99c33cULL)+13*std::popcount(x&0xffffffffffffff00ULL)+20*std::popcount(x&0x183c7effff7e3c00ULL);
