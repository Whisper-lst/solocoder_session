import os
import secrets
from typing import Optional, Tuple
from dataclasses import dataclass

from .secure_mem import (
    SecureMemory,
    SecureString,
    SecureKey,
    secure_erase_buffer,
)

try:
    from ._crypto_wrapper import (
        CryptoWrapper,
        CryptoContext,
        PM_KEY_SIZE,
        PM_SALT_SIZE,
        PM_NONCE_SIZE,
        PM_TAG_SIZE,
        PM_ITERATIONS,
    )
    _USE_C_CRYPTO = True
except (ImportError, FileNotFoundError):
    _USE_C_CRYPTO = False
    import hashlib
    import hmac
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.backends import default_backend
    from cryptography.hazmat.primitives import hashes

PM_KEY_SIZE = 32
PM_SALT_SIZE = 16
PM_NONCE_SIZE = 12
PM_TAG_SIZE = 16
PM_ITERATIONS = 600000


@dataclass
class EncryptedData:
    ciphertext: bytes
    nonce: bytes
    tag: bytes
    salt: bytes


class CryptoManager:
    def __init__(self, password: str, salt: Optional[bytes] = None):
        self._password = SecureString(password)
        self._salt = salt if salt is not None else self._generate_salt()
        self._context: Optional[CryptoContext] = None
        self._python_key: Optional[SecureKey] = None
        self._closed = False
        
        if _USE_C_CRYPTO:
            self._init_c_context()
        else:
            self._init_python_key()

    def _generate_salt(self) -> bytes:
        return secrets.token_bytes(PM_SALT_SIZE)

    def _init_c_context(self):
        password_str = self._password.to_str()
        try:
            self._context = CryptoWrapper.create_context(password_str, self._salt)
        finally:
            pass

    def _init_python_key(self):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA512(),
            length=PM_KEY_SIZE,
            salt=self._salt,
            iterations=PM_ITERATIONS,
            backend=default_backend(),
        )
        
        password_bytes = self._password.to_bytes()
        try:
            derived_key = kdf.derive(password_bytes)
            self._python_key = SecureKey(derived_key)
        finally:
            secure_erase_buffer(bytearray(password_bytes))

    @property
    def salt(self) -> bytes:
        return self._salt

    def encrypt(self, plaintext: bytes) -> EncryptedData:
        if self._closed:
            raise RuntimeError("CryptoManager has been closed")
        
        if _USE_C_CRYPTO and self._context is not None:
            ciphertext, nonce, tag = CryptoWrapper.encrypt(self._context, plaintext)
            return EncryptedData(
                ciphertext=ciphertext,
                nonce=nonce,
                tag=tag,
                salt=self._salt,
            )
        else:
            return self._encrypt_python(plaintext)

    def _encrypt_python(self, plaintext: bytes) -> EncryptedData:
        if self._python_key is None:
            raise RuntimeError("Python crypto not initialized")
        
        key_bytes = self._python_key.to_bytes()
        try:
            aesgcm = AESGCM(key_bytes)
            nonce = secrets.token_bytes(PM_NONCE_SIZE)
            ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, None)
            
            ciphertext = ciphertext_with_tag[:-PM_TAG_SIZE]
            tag = ciphertext_with_tag[-PM_TAG_SIZE:]
            
            return EncryptedData(
                ciphertext=ciphertext,
                nonce=nonce,
                tag=tag,
                salt=self._salt,
            )
        finally:
            secure_erase_buffer(bytearray(key_bytes))

    def decrypt(self, encrypted_data: EncryptedData) -> bytes:
        if self._closed:
            raise RuntimeError("CryptoManager has been closed")
        
        if encrypted_data.salt != self._salt:
            raise ValueError("Salt mismatch - cannot decrypt with this CryptoManager")
        
        if _USE_C_CRYPTO and self._context is not None:
            return CryptoWrapper.decrypt(
                self._context,
                encrypted_data.ciphertext,
                encrypted_data.nonce,
                encrypted_data.tag,
            )
        else:
            return self._decrypt_python(encrypted_data)

    def _decrypt_python(self, encrypted_data: EncryptedData) -> bytes:
        if self._python_key is None:
            raise RuntimeError("Python crypto not initialized")
        
        key_bytes = self._python_key.to_bytes()
        try:
            aesgcm = AESGCM(key_bytes)
            ciphertext_with_tag = encrypted_data.ciphertext + encrypted_data.tag
            
            try:
                result = aesgcm.decrypt(
                    encrypted_data.nonce,
                    ciphertext_with_tag,
                    None,
                )
                return result
            except Exception as e:
                raise RuntimeError("Decryption failed - invalid password or corrupted data") from e
        finally:
            secure_erase_buffer(bytearray(key_bytes))

    def __enter__(self):
        if self._closed:
            raise RuntimeError("Cannot reuse closed CryptoManager")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        if self._closed:
            return
        
        try:
            if _USE_C_CRYPTO and self._context is not None:
                CryptoWrapper.destroy_context(self._context)
                self._context = None
            
            if self._python_key is not None:
                self._python_key.secure_erase()
                self._python_key = None
            
            if self._password is not None:
                self._password.secure_erase()
                self._password = None
            
            self._salt = b'\x00' * len(self._salt) if self._salt else b''
        finally:
            self._closed = True


def encrypt_data(data: bytes, password: str) -> EncryptedData:
    with CryptoManager(password) as cm:
        result = cm.encrypt(data)
        return result


def decrypt_data(encrypted_data: EncryptedData, password: str) -> bytes:
    with CryptoManager(password, encrypted_data.salt) as cm:
        result = cm.decrypt(encrypted_data)
        return result


def generate_secure_password(length: int = 32) -> str:
    if length < 8:
        raise ValueError("Password length must be at least 8 characters")
    
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()_+-=[]{}|;:,.<>?"
    password_chars = []
    
    try:
        while len(password_chars) < length:
            char = secrets.choice(chars)
            password_chars.append(char)
        
        return "".join(password_chars)
    finally:
        password_chars.clear()
