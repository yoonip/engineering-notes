#include <chrono>
#include <condition_variable>
#include <cstddef>
#include <cstdlib>
#include <deque>
#include <future>
#include <iostream>
#include <mutex>
#include <optional>
#include <stdexcept>

// The test supplies each probe to one worker. Queue operations do not need a probe.
struct WaitProbe {
    std::promise<void> first_false;
    std::promise<void> second_false;
    unsigned checks = 0;

    void record_false() {
        if (checks == 0) {
            first_false.set_value();
        } else if (checks == 1) {
            second_false.set_value();
        }
        if (checks < 2) {
            ++checks;
        }
    }
};

class WorkQueue {
public:
    explicit WorkQueue(std::size_t capacity) : capacity_(capacity) {
        if (capacity_ == 0) {
            throw std::invalid_argument("capacity must be positive");
        }
    }

    bool push(int value, WaitProbe* probe = nullptr) {
        std::unique_lock<std::mutex> lock(mutex_);
        can_push_.wait(lock, [this, probe] {
            const bool ready = closed_ || items_.size() < capacity_;
            if (!ready && probe) {
                probe->record_false();
            }
            return ready;
        });
        if (closed_) {
            return false;
        }
        try {
            items_.push_back(value);
        } catch (...) {
            lock.unlock();
            can_push_.notify_one();
            throw;
        }
        lock.unlock();
        can_pop_.notify_one();
        return true;
    }

    std::optional<int> pop(WaitProbe* probe = nullptr) {
        std::unique_lock<std::mutex> lock(mutex_);
        can_pop_.wait(lock, [this, probe] {
            const bool ready = closed_ || !items_.empty();
            if (!ready && probe) {
                probe->record_false();
            }
            return ready;
        });
        if (items_.empty()) {
            return std::nullopt;
        }
        const int value = items_.front();
        items_.pop_front();
        lock.unlock();
        can_push_.notify_one();
        return value;
    }

    void close() {
        {
            std::lock_guard<std::mutex> lock(mutex_);
            closed_ = true;
        }
        can_pop_.notify_all();
        can_push_.notify_all();
    }

    // A test can wake a reader without changing the queue state.
    void notify_consumers_for_test() {
        std::lock_guard<std::mutex> lock(mutex_);
        can_pop_.notify_all();
    }

private:
    const std::size_t capacity_;
    std::mutex mutex_;
    std::condition_variable can_pop_;
    std::condition_variable can_push_;
    std::deque<int> items_;
    bool closed_ = false;
};

[[noreturn]] void fail(const char* message) {
    std::cerr << "FAIL: " << message << '\n';
    std::exit(EXIT_FAILURE);
}

void require(bool condition, const char* message) {
    if (!condition) {
        fail(message);
    }
}

template<class T>
T get_ready(std::future<T>& result, const char* message) {
    // The bound diagnoses a stuck test. Worker ordering comes from shared state and promises.
    require(result.wait_for(std::chrono::seconds(3)) == std::future_status::ready, message);
    return result.get();
}

int main() {
    {
        WorkQueue queue(1);
        require(queue.push(7), "early push was rejected");
        auto read = std::async(std::launch::async, [&] { return queue.pop(); });
        require(get_ready(read, "reader missed a preexisting item") == 7, "wrong early item");
        queue.close();
        std::cout << "PASS item pushed before consumer starts\n";
    }
    {
        WorkQueue queue(1);
        WaitProbe first_probe, second_probe;
        auto first_waiting = first_probe.first_false.get_future();
        auto second_waiting = second_probe.first_false.get_future();
        auto first_read = std::async(std::launch::async, [&] { return queue.pop(&first_probe); });
        auto second_read = std::async(std::launch::async, [&] { return queue.pop(&second_probe); });
        get_ready(first_waiting, "first consumer did not reach the empty queue");
        get_ready(second_waiting, "second consumer did not reach the empty queue");
        queue.close();
        require(!get_ready(first_read, "first consumer did not wake on close"), "first reader should see EOF");
        require(!get_ready(second_read, "second consumer did not wake on close"), "second reader should see EOF");
        std::cout << "PASS close empty queue wakes both waiting consumers\n";
    }
    {
        WorkQueue queue(2);
        require(queue.push(10) && queue.push(20), "initial pushes failed");
        queue.close();
        queue.close();
        require(!queue.push(30), "closed queue accepted new input");
        require(queue.pop() == 10, "first buffered job was lost");
        require(queue.pop() == 20, "second buffered job was lost");
        require(!queue.pop(), "drained queue should return EOF");
        std::cout << "PASS close preserves FIFO jobs, then returns EOF\n";
    }
    {
        WorkQueue queue(1);
        WaitProbe probe;
        auto waiting = probe.first_false.get_future();
        require(queue.push(31), "initial push failed");
        auto producer = std::async(std::launch::async, [&] { return queue.push(32, &probe); });
        get_ready(waiting, "producer did not reach the full queue");
        require(queue.pop() == 31, "first job was lost");
        require(get_ready(producer, "producer did not wake when space opened"), "open queue rejected a producer");
        require(queue.pop() == 32, "producer job was lost");
        queue.close();
        std::cout << "PASS pop frees space for a blocked producer\n";
    }
    {
        WorkQueue queue(1);
        WaitProbe probe;
        auto waiting = probe.first_false.get_future();
        require(queue.push(41), "initial push failed");
        auto producer = std::async(std::launch::async, [&] { return queue.push(42, &probe); });
        get_ready(waiting, "producer did not reach the full queue");
        queue.close();
        require(!get_ready(producer, "producer did not wake on close"), "closing accepted a waiting producer");
        require(queue.pop() == 41 && !queue.pop(), "close did not retain the previous job");
        std::cout << "PASS close full queue rejects waiting producer and drains old job\n";
    }
    {
        WorkQueue queue(1);
        WaitProbe probe;
        auto waiting = probe.first_false.get_future();
        auto checked_again = probe.second_false.get_future();
        auto read = std::async(std::launch::async, [&] { return queue.pop(&probe); });
        get_ready(waiting, "consumer did not reach first false predicate");
        queue.notify_consumers_for_test();
        get_ready(checked_again, "consumer did not recheck an unchanged predicate");
        queue.close();
        require(!get_ready(read, "consumer did not wake after state changed"), "reader should end only on close");
        std::cout << "PASS notification alone does not satisfy the predicate\n";
    }
    std::cout << "PASS 6/6 queue cases\n";
}
