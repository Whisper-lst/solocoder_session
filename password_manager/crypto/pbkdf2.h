#ifndef PBKDF2_H
#define PBKDF2_H

#include <stdint.h>
#include <stddef.h>

#define PBKDF2_SALT_SIZE 16
#define PBKDF2_ITERATIONS 600000
#define PBKDF2_KEY_SIZE 32

#ifdef __cplusplus
extern "C" {
#endif

int pbkdf2_derive_key(
    const char *password,
    const uint8_t *salt,
    uint32_t iterations,
    uint8_t *key,
    size_t key_len
);

void pbkdf2_generate_salt(uint8_t *salt, size_t salt_len);

#ifdef __cplusplus
}
#endif

#endif // PBKDF2_H
