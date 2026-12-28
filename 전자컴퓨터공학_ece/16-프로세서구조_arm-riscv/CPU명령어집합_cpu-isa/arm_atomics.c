#include <stdint.h>
#include <stdatomic.h>
uint32_t fetch_add_acqrel(_Atomic uint32_t *p, uint32_t v) {
    return atomic_fetch_add_explicit(p, v, memory_order_acq_rel);
}
uint32_t exchange_relaxed(_Atomic uint32_t *p, uint32_t v) {
    return atomic_exchange_explicit(p, v, memory_order_relaxed);
}
uint32_t load_acquire(const _Atomic uint32_t *p) {
    return atomic_load_explicit(p, memory_order_acquire);
}
void store_release(_Atomic uint32_t *p, uint32_t v) {
    atomic_store_explicit(p, v, memory_order_release);
}
