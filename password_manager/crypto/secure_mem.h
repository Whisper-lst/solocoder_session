#ifndef SECURE_MEM_H
#define SECURE_MEM_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

void secure_memzero(void *buf, size_t len);

void *secure_malloc(size_t len);

void secure_free(void *buf, size_t len);

#ifdef __cplusplus
}
#endif

#endif // SECURE_MEM_H
