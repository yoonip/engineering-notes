#ifndef SERVICE_REGISTRY_H
#define SERVICE_REGISTRY_H

typedef __UINTPTR_TYPE__ address_word;

struct service_entry {
    address_word id;
    address_word (*handler)(void);
};

_Static_assert(sizeof(struct service_entry) == 16, "this lab uses an x86-64 ELF layout");

#endif
