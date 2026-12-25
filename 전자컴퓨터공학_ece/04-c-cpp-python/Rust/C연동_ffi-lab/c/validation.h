#ifndef VALIDATION_H
#define VALIDATION_H
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t opcode;
    uint32_t address;
    uint16_t length;
} Header;

typedef struct {
    uint32_t status;
    uint32_t end;
} RangeResult;

typedef struct {
    uint32_t status;
    uint32_t reserved;
    uint64_t errors;
} BitResult;

enum { VALID = 0, INVALID = 1, TOO_LONG = 2 };

size_t c_header_size(void);
size_t c_header_alignment(void);
size_t c_address_offset(void);
size_t c_length_offset(void);
uint32_t c_bitcount(uint32_t value);
uint32_t c_apply_twice(uint32_t (*operation)(uint32_t), uint32_t value);

RangeResult rust_bound_end(uint32_t offset, uint32_t size, uint32_t capacity);
/* For len > 0 and an accepted size, both buffers must be valid for len reads.
 * A non-null pointer is not proof of buffer validity. No pointer is retained. */
BitResult rust_bit_errors(const uint8_t *a, const uint8_t *b, size_t len);
#endif
