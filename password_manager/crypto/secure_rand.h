#ifndef SECURE_RAND_H
#define SECURE_RAND_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

int secure_random_bytes(uint8_t *buf, size_t len);

void generate_nonce(uint8_t *nonce, size_t nonce_len);

#ifdef __cplusplus
}
#endif

#endif // SECURE_RAND_H
