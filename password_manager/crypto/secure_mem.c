#include "secure_mem.h"
#include <string.h>
#include <stdlib.h>

#if defined(_WIN32)
#include <windows.h>
#else
#include <strings.h>
#endif

void secure_memzero(void *buf, size_t len) {
    if (!buf || len == 0) {
        return;
    }

#if defined(_WIN32)
    SecureZeroMemory(buf, len);
#elif defined(__STDC_LIB_EXT1__)
    memset_s(buf, len, 0, len);
#else
    volatile unsigned char *p = (volatile unsigned char *)buf;
    while (len--) {
        *p++ = 0;
    }
#endif
}

void *secure_malloc(size_t len) {
    if (len == 0) {
        return NULL;
    }
    return malloc(len);
}

void secure_free(void *buf, size_t len) {
    if (!buf) {
        return;
    }
    secure_memzero(buf, len);
    free(buf);
}
