ENTRY(_start)

PHDRS
{
    code PT_LOAD FLAGS(5);
    constants PT_LOAD FLAGS(4);
}

SECTIONS
{
    . = 0x400000 + SIZEOF_HEADERS;
    .text : { *(.text .text.*) } :code
    . = ALIGN(0x1000);
    .service_registry :
    {
        __registry_begin = .;
        KEEP(*(SORT_BY_NAME(.service_registry.*)))
        __registry_end = .;
    } :constants
}
