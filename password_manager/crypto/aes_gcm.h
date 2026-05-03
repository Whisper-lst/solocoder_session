#ifndef AES_GCM_H
#define AES_GCM_H

#include <stdint.h>
#include <stddef.h>

#define AES_256_KEY_SIZE 32
#define AES_GCM_NONCE_SIZE 12
#define AES_GCM_TAG_SIZE 16

#ifdef __cplusplus
extern "C" {
#endif

int aes_gcm_encrypt(
    const uint8_t *plaintext,
    size_t plaintext_len,
    const uint8_t *key,
    const uint8_t *nonce,
    uint8_t *ciphertext,
    uint8_t *tag
);

int aes_gcm_decrypt(
    const uint8_t *ciphertext,
    size_t ciphertext_len,
    const uint8_t *key,
    const uint8_t *nonce,
    const uint8_t *tag,
    uint8_t *plaintext
);

#ifdef __cplusplus
}
#endif

#endif // AES_GCM_H
