#ifndef CRYPTO_MODULE_H
#define CRYPTO_MODULE_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define PM_KEY_SIZE 32
#define PM_SALT_SIZE 16
#define PM_NONCE_SIZE 12
#define PM_TAG_SIZE 16
#define PM_ITERATIONS 600000

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint8_t key[PM_KEY_SIZE];
    uint8_t salt[PM_SALT_SIZE];
    uint32_t iterations;
} CryptoContext;

bool crypto_init(void);

void crypto_cleanup(void);

bool crypto_context_create(
    CryptoContext *ctx,
    const char *password,
    const uint8_t *salt
);

bool crypto_context_create_with_new_salt(
    CryptoContext *ctx,
    const char *password
);

void crypto_context_destroy(CryptoContext *ctx);

int crypto_encrypt(
    const CryptoContext *ctx,
    const uint8_t *plaintext,
    size_t plaintext_len,
    uint8_t *ciphertext,
    uint8_t *nonce,
    uint8_t *tag
);

int crypto_decrypt(
    const CryptoContext *ctx,
    const uint8_t *ciphertext,
    size_t ciphertext_len,
    const uint8_t *nonce,
    const uint8_t *tag,
    uint8_t *plaintext
);

size_t crypto_get_encrypted_size(size_t plaintext_len);

#ifdef __cplusplus
}
#endif

#endif // CRYPTO_MODULE_H
