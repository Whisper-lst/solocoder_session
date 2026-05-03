import os
import platform
import ctypes
from ctypes import (
    c_bool,
    c_int,
    c_size_t,
    c_uint32,
    c_uint8,
    POINTER,
    Structure,
    byref,
)
from pathlib import Path
from typing import Optional, Tuple

PM_KEY_SIZE = 32
PM_SALT_SIZE = 16
PM_NONCE_SIZE = 12
PM_TAG_SIZE = 16
PM_ITERATIONS = 600000


class CryptoContext(Structure):
    _fields_ = [
        ("key", c_uint8 * PM_KEY_SIZE),
        ("salt", c_uint8 * PM_SALT_SIZE),
        ("iterations", c_uint32),
    ]


class CryptoWrapper:
    _lib = None
    _initialized = False

    @classmethod
    def _get_library_path(cls) -> Path:
        system = platform.system()
        arch = platform.machine()

        script_dir = Path(__file__).resolve().parent.parent
        crypto_dir = script_dir / "crypto"
        build_dirs = [
            crypto_dir / "build",
            crypto_dir / "build" / "Release",
            crypto_dir / "build" / "Debug",
            script_dir.parent / "lib",
        ]

        if system == "Windows":
            lib_names = ["pm_crypto.dll", "libpm_crypto.dll"]
        elif system == "Darwin":
            lib_names = ["libpm_crypto.dylib"]
        else:
            lib_names = ["libpm_crypto.so"]

        for build_dir in build_dirs:
            for lib_name in lib_names:
                lib_path = build_dir / lib_name
                if lib_path.exists():
                    return lib_path

        for lib_name in lib_names:
            try:
                return ctypes.util.find_library(lib_name.replace("lib", "").replace(".so", "").replace(".dylib", "").replace(".dll", ""))
            except Exception:
                pass

        raise FileNotFoundError(
            f"Could not find crypto library. Looked in: {[str(d) for d in build_dirs]}"
        )

    @classmethod
    def _load_library(cls):
        if cls._lib is not None:
            return

        lib_path = cls._get_library_path()
        cls._lib = ctypes.CDLL(str(lib_path))

        cls._lib.crypto_init.argtypes = []
        cls._lib.crypto_init.restype = c_bool

        cls._lib.crypto_cleanup.argtypes = []
        cls._lib.crypto_cleanup.restype = None

        cls._lib.crypto_context_create.argtypes = [
            POINTER(CryptoContext),
            ctypes.c_char_p,
            POINTER(c_uint8),
        ]
        cls._lib.crypto_context_create.restype = c_bool

        cls._lib.crypto_context_create_with_new_salt.argtypes = [
            POINTER(CryptoContext),
            ctypes.c_char_p,
        ]
        cls._lib.crypto_context_create_with_new_salt.restype = c_bool

        cls._lib.crypto_context_destroy.argtypes = [POINTER(CryptoContext)]
        cls._lib.crypto_context_destroy.restype = None

        cls._lib.crypto_encrypt.argtypes = [
            POINTER(CryptoContext),
            POINTER(c_uint8),
            c_size_t,
            POINTER(c_uint8),
            POINTER(c_uint8),
            POINTER(c_uint8),
        ]
        cls._lib.crypto_encrypt.restype = c_int

        cls._lib.crypto_decrypt.argtypes = [
            POINTER(CryptoContext),
            POINTER(c_uint8),
            c_size_t,
            POINTER(c_uint8),
            POINTER(c_uint8),
            POINTER(c_uint8),
        ]
        cls._lib.crypto_decrypt.restype = c_int

        cls._lib.crypto_get_encrypted_size.argtypes = [c_size_t]
        cls._lib.crypto_get_encrypted_size.restype = c_size_t

        if not cls._lib.crypto_init():
            raise RuntimeError("Failed to initialize crypto library")
        cls._initialized = True

    @classmethod
    def create_context(cls, password: str, salt: Optional[bytes] = None) -> CryptoContext:
        cls._load_library()
        
        ctx = CryptoContext()
        password_bytes = password.encode("utf-8")
        
        if salt is not None:
            if len(salt) != PM_SALT_SIZE:
                raise ValueError(f"Salt must be {PM_SALT_SIZE} bytes")
            salt_arr = (c_uint8 * PM_SALT_SIZE)(*salt)
            if not cls._lib.crypto_context_create(byref(ctx), password_bytes, salt_arr):
                raise RuntimeError("Failed to create crypto context")
        else:
            if not cls._lib.crypto_context_create_with_new_salt(byref(ctx), password_bytes):
                raise RuntimeError("Failed to create crypto context with new salt")
        
        return ctx

    @classmethod
    def destroy_context(cls, ctx: CryptoContext):
        if cls._lib is not None:
            cls._lib.crypto_context_destroy(byref(ctx))

    @classmethod
    def encrypt(
        cls, ctx: CryptoContext, plaintext: bytes
    ) -> Tuple[bytes, bytes, bytes]:
        cls._load_library()
        
        plaintext_len = len(plaintext)
        encrypted_len = cls._lib.crypto_get_encrypted_size(plaintext_len)
        
        ciphertext = (c_uint8 * encrypted_len)()
        nonce = (c_uint8 * PM_NONCE_SIZE)()
        tag = (c_uint8 * PM_TAG_SIZE)()
        plaintext_arr = (c_uint8 * plaintext_len)(*plaintext)
        
        result = cls._lib.crypto_encrypt(
            byref(ctx),
            plaintext_arr,
            plaintext_len,
            ciphertext,
            nonce,
            tag,
        )
        
        if result < 0:
            raise RuntimeError("Encryption failed")
        
        return (
            bytes(ciphertext),
            bytes(nonce),
            bytes(tag),
        )

    @classmethod
    def decrypt(
        cls, ctx: CryptoContext, ciphertext: bytes, nonce: bytes, tag: bytes
    ) -> bytes:
        cls._load_library()
        
        if len(nonce) != PM_NONCE_SIZE:
            raise ValueError(f"Nonce must be {PM_NONCE_SIZE} bytes")
        if len(tag) != PM_TAG_SIZE:
            raise ValueError(f"Tag must be {PM_TAG_SIZE} bytes")
        
        ciphertext_len = len(ciphertext)
        plaintext = (c_uint8 * ciphertext_len)()
        ciphertext_arr = (c_uint8 * ciphertext_len)(*ciphertext)
        nonce_arr = (c_uint8 * PM_NONCE_SIZE)(*nonce)
        tag_arr = (c_uint8 * PM_TAG_SIZE)(*tag)
        
        result = cls._lib.crypto_decrypt(
            byref(ctx),
            ciphertext_arr,
            ciphertext_len,
            nonce_arr,
            tag_arr,
            plaintext,
        )
        
        if result < 0:
            raise RuntimeError("Decryption failed - invalid password or corrupted data")
        
        return bytes(plaintext)

    @classmethod
    def cleanup(cls):
        if cls._lib is not None and cls._initialized:
            cls._lib.crypto_cleanup()
            cls._initialized = False
