#include "crypto_module.h"
#include "aes_gcm.h"
#include "pbkdf2.h"
#include "secure_rand.h"
#include "secure_mem.h"
#include <string.h>
#include <openssl/evp.h>

bool crypto_init(void) {
    return true;
}

void crypto_cleanup(void) {
}

bool crypto_context_create(
    CryptoContext *ctx,
    const char *password,
    const uint8_t *salt
) {
    if (!ctx || !password || !salt) {
        return false;
    }

    secure_memzero(ctx, sizeof(CryptoContext));

    memcpy(ctx->salt, salt, PM_SALT_SIZE);
    ctx->iterations = PM_ITERATIONS;

    if (pbkdf2_derive_key(
        password,
        salt,
        ctx->iterations,
        ctx->key,
        PM_KEY_SIZE
    ) != 0) {
        crypto_context_destroy(ctx);
        return false;
    }

    return true;
}

bool crypto_context_create_with_new_salt(
    CryptoContext *ctx,
    const char *password
) {
    uint8_t salt[PM_SALT_SIZE];
    
    if (!ctx || !password) {
        return false;
    }

    if (secure_random_bytes(salt, PM_SALT_SIZE) != 0) {
        return false;
    }

    return crypto_context_create(ctx, password, salt);
}

void crypto_context_destroy(CryptoContext *ctx) {
    if (!ctx) {
        return;
    }
    secure_memzero(ctx, sizeof(CryptoContext));
}

int crypto_encrypt(
    const CryptoContext *ctx,
    const uint8_t *plaintext,
    size_t plaintext_len,
    uint8_t *ciphertext,
    uint8_t *nonce,
    uint8_t *tag
) {
    if (!ctx || !plaintext || !ciphertext || !nonce || !tag) {
        return -1;
    }

    if (secure_random_bytes(nonce, PM_NONCE_SIZE) != 0) {
        return -1;
    }

    return aes_gcm_encrypt(
        plaintext,
        plaintext_len,
        ctx->key,
        nonce,
        ciphertext,
        tag
    );
}

int crypto_decrypt(
    const CryptoContext *ctx,
    const uint8_t *ciphertext,
    size_t ciphertext_len,
    const uint8_t *nonce,
    const uint8_t *tag,
    uint8_t *plaintext
) {
    if (!ctx || !ciphertext || !nonce || !tag || !plaintext) {
        return -1;
    }

    return aes_gcm_decrypt(
        ciphertext,
        ciphertext_len,
        ctx->key,
        nonce,
        tag,
        plaintext
    );
}

size_t crypto_get_encrypted_size(size_t plaintext_len) {
    return plaintext_len;
}
