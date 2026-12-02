#include <array>
#include <cstddef>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <type_traits>
#include <utility>

struct CloseLog {
    std::array<int, 4> entries{};
    std::size_t size = 0;

    void append(int id) noexcept {
        if (size < entries.size()) {
            entries[size++] = id;
        }
    }
};

struct Slot {
    int id;
    CloseLog& log;
    bool fail_on_close = false;
    bool open = false;
    int close_attempts = 0;
};

enum class CloseStatus { closed, empty, io_error };

Slot* acquire(Slot& slot) {
    if (slot.open) {
        throw std::logic_error("the fixture slot is already open");
    }
    slot.open = true;
    return &slot;
}

CloseStatus close_slot(Slot& slot) noexcept {
    ++slot.close_attempts;
    if (!slot.open) {
        return CloseStatus::empty;
    }
    slot.open = false;
    slot.log.append(slot.id);
    return slot.fail_on_close ? CloseStatus::io_error : CloseStatus::closed;
}

struct ReleaseSlot {
    void operator()(Slot* slot) const noexcept {
        // The fixture consumes the open lease even when it reports an I/O error.
        (void)close_slot(*slot);
    }
};

class Channel {
public:
    explicit Channel(Slot& slot) : slot_(acquire(slot)) {}

    const Slot* borrow() const noexcept {
        return slot_.get();
    }

    [[nodiscard]] CloseStatus finish() noexcept {
        Slot* current = slot_.release();
        return current ? close_slot(*current) : CloseStatus::empty;
    }

private:
    std::unique_ptr<Slot, ReleaseSlot> slot_;
};

static_assert(!std::is_copy_constructible<Channel>::value, "copy would duplicate ownership");
static_assert(!std::is_copy_assignable<Channel>::value, "copy assignment must remain disabled");
static_assert(std::is_nothrow_move_constructible<Channel>::value, "move must transfer ownership");
static_assert(std::is_nothrow_move_assignable<Channel>::value, "move assignment must transfer ownership");

struct WorkError {};

struct FailsAfterAcquisition {
    explicit FailsAfterAcquisition(Slot& slot) : member(slot) {
        throw WorkError{};
    }

    Channel member;
};

void require(bool condition, const char* description) {
    if (!condition) {
        throw std::runtime_error(description);
    }
}

void passed(const char* description) {
    std::cout << "PASS " << description << '\n';
}

bool process(Slot& slot, bool valid_input) {
    Channel channel(slot);
    if (!valid_input) {
        return false;
    }
    return channel.borrow()->id == slot.id;
}

int main() {
    try {
        {
            CloseLog trace;
            Slot slot{1, trace};
            {
                Channel owner(slot);
                require(slot.open, "resource failed to open");
            }
            require(!slot.open && slot.close_attempts == 1, "scope destruction did not release exactly once");
            passed("normal scope");
        }
        {
            CloseLog trace;
            Slot slot{2, trace};
            require(!process(slot, false), "early return did not report rejection");
            require(!slot.open && slot.close_attempts == 1, "early return did not release exactly once");
            passed("early return");
        }
        {
            CloseLog trace;
            Slot first{3, trace};
            Slot second{4, trace, true};
            bool caught = false;
            try {
                Channel one(first);
                Channel two(second);
                throw WorkError{};
            } catch (const WorkError&) {
                caught = true;
                require(!first.open && !second.open, "exception left an open resource");
                require(first.close_attempts == 1 && second.close_attempts == 1, "exception released more than once");
                require(trace.size == 2 && trace.entries[0] == 4 && trace.entries[1] == 3, "incorrect unwind order");
            }
            require(caught, "primary work exception was not observed");
            passed("exception unwind preserves primary error and reverse release order");
        }
        {
            CloseLog trace;
            Slot slot{5, trace};
            bool caught = false;
            try {
                FailsAfterAcquisition partial(slot);
            } catch (const WorkError&) {
                caught = true;
            }
            require(caught && !slot.open && slot.close_attempts == 1, "initialized member was not released");
            passed("constructor failure releases the initialized member");
        }
        {
            CloseLog trace;
            Slot slot{6, trace};
            {
                Channel source(slot);
                const Slot* view = source.borrow();
                Channel destination(std::move(source));
                require(!source.borrow() && destination.borrow() == view, "ownership was not transferred");
                require(view->id == 6 && view->open && slot.close_attempts == 0, "borrow unexpectedly closed");
            }
            require(slot.close_attempts == 1 && !slot.open, "move led to an incorrect release count");
            passed("move construction and borrow while the destination owns the lease");
        }
        {
            CloseLog trace;
            Slot first{7, trace};
            Slot second{8, trace};
            {
                Channel destination(first);
                Channel source(second);
                destination = std::move(source);
                require(!first.open && first.close_attempts == 1, "move assignment left the old lease open");
                require(!source.borrow() && destination.borrow() == &second && second.open, "new lease not transferred");
            }
            require(second.close_attempts == 1 && !second.open, "transferred resource was not released once");
            require(trace.size == 2 && trace.entries[0] == 7 && trace.entries[1] == 8, "unexpected move assignment order");
            passed("move assignment releases destination's old lease");
        }
        {
            CloseLog trace;
            Slot slot{9, trace};
            {
                Channel channel(slot);
                require(channel.finish() == CloseStatus::closed, "explicit close failed");
                require(channel.finish() == CloseStatus::empty, "second finish must report an empty lease");
            }
            require(slot.close_attempts == 1 && !slot.open, "explicit close was retried");
            passed("explicit successful finish closes once");
        }
        {
            CloseLog trace;
            Slot slot{10, trace, true};
            {
                Channel channel(slot);
                require(channel.finish() == CloseStatus::io_error, "explicit close did not report the fixture error");
                require(channel.finish() == CloseStatus::empty, "failed close consumed the fixture lease");
            }
            require(slot.close_attempts == 1 && !slot.open, "failed explicit close was retried");
            passed("explicit failed finish reports error without a second close");
        }
        std::cout << "PASS 8/8 ownership cases\n";
        return 0;
    } catch (const std::exception& failure) {
        std::cerr << "FAIL: " << failure.what() << '\n';
        return 1;
    }
}
