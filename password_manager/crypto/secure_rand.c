#include "secure_rand.h"
#include <openssl/rand.h>

int secure_random_bytes(uint8_t *buf, size_t len) {
    if (!buf || len == 0) {
        return -1;
    }

    if (RAND_bytes(buf, (int)len) != 1) {
        return -1;
    }

    return 0;
}

void generate_nonce(uint8_t *nonce, size_t nonce_len) {
    if (!nonce || nonce_len == 0) {
        return;
    }
    secure_random_bytes(nonce, nonce_len);
}
