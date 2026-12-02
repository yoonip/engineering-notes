#include "registry.h"

address_word addon_handler(void)
{
    return 22;
}

__attribute__((used, section(".service_registry.20")))
static const struct service_entry addon_entry = {22, addon_handler};
