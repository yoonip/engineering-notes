#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <thread>

namespace {

using Counter = std::atomic<std::uint64_t>;
using Clock = std::chrono::steady_clock;
constexpr std::size_t line_bytes = 64;

struct alignas(line_bytes) Packed {
    Counter first{0};
    Counter second{0};
};

struct alignas(line_bytes) Slot {
    Counter value{0};
};

std::uintptr_t block_of(const Counter& counter) {
    return reinterpret_cast<std::uintptr_t>(&counter) / line_bytes;
}

double measure(Counter& first, Counter& second, unsigned iterations) {
    first.store(0, std::memory_order_relaxed);
    second.store(0, std::memory_order_relaxed);

    alignas(line_bytes) std::atomic<unsigned> ready{0};
    alignas(line_bytes) std::atomic<bool> go{false};

    const auto worker = [&](Counter* counter) {
        ready.fetch_add(1, std::memory_order_release);
        while (!go.load(std::memory_order_acquire)) {
            std::this_thread::yield();
        }
        for (unsigned n = 0; n < iterations; ++n) {
            counter->fetch_add(1, std::memory_order_relaxed);
        }
    };
    std::thread a(worker, &first);
    std::thread b(worker, &second);
    while (ready.load(std::memory_order_acquire) != 2) {
        std::this_thread::yield();
    }
    const auto start = Clock::now();
    go.store(true, std::memory_order_release);
    a.join();
    b.join();
    const auto stop = Clock::now();

    if (first.load(std::memory_order_relaxed) != iterations ||
        second.load(std::memory_order_relaxed) != iterations) {
        throw std::runtime_error("unexpected counter total");
    }
    return std::chrono::duration<double, std::milli>(stop - start).count();
}

double median(std::array<double, 7> values) {
    std::sort(values.begin(), values.end());
    return values[values.size() / 2];
}

}  // namespace

int main() {
    Packed packed;
    std::array<Slot, 2> spaced{};
    if (!packed.first.is_lock_free() || !packed.second.is_lock_free() ||
        !spaced[0].value.is_lock_free() || !spaced[1].value.is_lock_free()) {
        std::cerr << "This example requires lock-free 64-bit counters.\n";
        return 1;
    }
    if (block_of(packed.first) != block_of(packed.second) ||
        block_of(spaced[0].value) == block_of(spaced[1].value)) {
        std::cerr << "Layout did not match the assumed 64-byte blocks.\n";
        return 1;
    }

    constexpr unsigned iterations = 2'000'000;
    measure(packed.first, packed.second, 10'000);
    measure(spaced[0].value, spaced[1].value, 10'000);
    std::array<double, 7> packed_ms{};
    std::array<double, 7> spaced_ms{};
    std::cout << "64-byte grouping verified; " << iterations << " increments per counter\n";
    std::cout << "Round  Packed (ms)  Spaced (ms)\n" << std::fixed << std::setprecision(3);
    for (std::size_t i = 0; i < packed_ms.size(); ++i) {
        if (i % 2 == 0) {
            packed_ms[i] = measure(packed.first, packed.second, iterations);
            spaced_ms[i] = measure(spaced[0].value, spaced[1].value, iterations);
        } else {
            spaced_ms[i] = measure(spaced[0].value, spaced[1].value, iterations);
            packed_ms[i] = measure(packed.first, packed.second, iterations);
        }
        std::cout << i + 1 << "      " << packed_ms[i] << "       " << spaced_ms[i] << '\n';
    }
    std::cout << "Median " << median(packed_ms) << "       " << median(spaced_ms) << '\n';
    std::cout << "PASS: exact totals for both layouts; runtime is descriptive only.\n";
}
