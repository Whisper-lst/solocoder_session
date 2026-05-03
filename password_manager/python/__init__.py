from .crypto import (
    CryptoManager,
    EncryptedData,
    encrypt_data,
    decrypt_data,
    generate_secure_password,
)
from .models import (
    Attachment,
    PasswordEntry,
    PasswordDatabase,
)
from .storage import (
    StorageManager,
    create_database,
    load_database,
    is_valid_database_file,
)
from .secure_mem import (
    SecureMemory,
    SecureString,
    SecureKey,
    secure_erase_buffer,
)

__version__ = "1.0.0"
__author__ = "Password Manager Team"
__all__ = [
    "CryptoManager",
    "EncryptedData",
    "encrypt_data",
    "decrypt_data",
    "generate_secure_password",
    "Attachment",
    "PasswordEntry",
    "PasswordDatabase",
    "StorageManager",
    "create_database",
    "load_database",
    "is_valid_database_file",
    "SecureMemory",
    "SecureString",
    "SecureKey",
    "secure_erase_buffer",
]
