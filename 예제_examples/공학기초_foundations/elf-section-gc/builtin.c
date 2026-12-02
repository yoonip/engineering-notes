#include "registry.h"

static address_word builtin_handler(void)
{
    return 11;
}

__attribute__((used, section(".service_registry.10")))
static const struct service_entry builtin_entry = {11, builtin_handler};

__attribute__((unused, section(".service_registry.99")))
static const struct service_entry unreferenced_entry = {99, builtin_handler};

__attribute__((used))
static address_word unused_probe(void)
{
    return 999;
}

extern const unsigned char __registry_begin[];
extern const unsigned char __registry_end[];

void _start(void)
{
    const address_word begin = (address_word)__registry_begin;
    const address_word end = (address_word)__registry_end;
    const address_word count = (end - begin) / sizeof(struct service_entry);

    /* Linux x86-64 exit syscall, with the table length as the status. */
    __asm__ volatile ("syscall" : : "a"(60UL), "D"(count) : "rcx", "r11", "memory");
    __builtin_unreachable();
}
