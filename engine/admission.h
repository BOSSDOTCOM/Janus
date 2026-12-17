#pragma once
#include "tactical.h"

// Janus, E8. Only the order of already legal moves may depend on this test.
// A geometric defender might be unable to recapture, e.g. a pinned piece.
namespace janus::admission {
inline bool disputed(const Board& b, Move m) {
    if (!m.capture || m.promo || values[m.piece] <= values[m.victim] + 10)
        return false;
    const U afterDeparture = core::occ(b) & ~(U{1} << m.from);
    return core::geometry::attackers(b, b.side ^ 1, m.to, afterDeparture) != 0;
}
inline int capture_score(const Board& b, Move m) {
    const int gain = values[m.victim] + (m.promo ? values[m.promo] : 0);
    return (disputed(b, m) ? 500000 : 4000000) + 16 * gain - values[m.piece];
}
inline int quiet_score(int history) {
    return history > 0 ? 1000000 + history : 0;
}
} // namespace janus::admission
