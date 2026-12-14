#include <stddef.h>
#include <stdint.h>

void *memcpy(void *destination, const void *source, size_t length) {
    volatile unsigned char *out = destination;
    const unsigned char *in = source;
    while (length--) *out++ = *in++;
    return destination;
}

void *memset(void *destination, int value, size_t length) {
    volatile unsigned char *out = destination;
    while (length--) *out++ = (unsigned char)value;
    return destination;
}

void *memmove(void *destination, const void *source, size_t length) {
    volatile unsigned char *out = destination;
    const unsigned char *in = source;
    if ((uintptr_t)out <= (uintptr_t)in) {
        while (length--) *out++ = *in++;
    } else {
        while (length) {
            --length;
            out[length] = in[length];
        }
    }
    return destination;
}

int memcmp(const void *left, const void *right, size_t length) {
    const unsigned char *a = left;
    const unsigned char *b = right;
    while (length-- && *a == *b) {
        ++a;
        ++b;
    }
    return length == (size_t)-1 ? 0 : (int)*a - (int)*b;
}
