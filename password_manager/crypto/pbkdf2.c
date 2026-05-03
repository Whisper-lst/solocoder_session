#include "pbkdf2.h"
#include "secure_rand.h"
#include <openssl/evp.h>
#include <string.h>

int pbkdf2_derive_key(
    const char *password,
    const uint8_t *salt,
    uint32_t iterations,
    uint8_t *key,
    size_t key_len
) {
    if (!password || !salt || !key) {
        return -1;
    }

    if (!PKCS5_PBKDF2_HMAC(
        password,
        (int)strlen(password),
        salt,
        PBKDF2_SALT_SIZE,
        (int)iterations,
        EVP_sha512(),
        (int)key_len,
        key
    )) {
        return -1;
    }

    return 0;
}

void pbkdf2_generate_salt(uint8_t *salt, size_t salt_len) {
    if (!salt || salt_len == 0) {
        return;
    }
    secure_random_bytes(salt, salt_len);
}
