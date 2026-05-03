import json
import struct
from pathlib import Path
from typing import Optional

from .crypto import CryptoManager, EncryptedData
from .models import PasswordDatabase
from .secure_mem import SecureString, SecureMemory, secure_erase_buffer


PM_FILE_MAGIC = b"PMDB"
PM_FILE_VERSION = 1
PM_HEADER_SIZE = 4 + 4 + 16 + 12 + 16 + 8


class StorageManager:
    def __init__(self, password: str, file_path: Optional[Path] = None):
        self._password = SecureString(password)
        self._file_path = file_path
        self._crypto_manager: Optional[CryptoManager] = None
        self._database: Optional[PasswordDatabase] = None
        self._closed = False

    @property
    def database(self) -> Optional[PasswordDatabase]:
        if self._closed:
            raise RuntimeError("StorageManager has been closed")
        return self._database

    @property
    def file_path(self) -> Optional[Path]:
        return self._file_path

    def create_new(self) -> PasswordDatabase:
        if self._closed:
            raise RuntimeError("StorageManager has been closed")
        
        self._database = PasswordDatabase()
        
        password_str = self._password.to_str()
        try:
            self._crypto_manager = CryptoManager(password_str)
        finally:
            pass
        
        return self._database

    def load(self, file_path: Optional[Path] = None) -> PasswordDatabase:
        if self._closed:
            raise RuntimeError("StorageManager has been closed")
        
        path = file_path or self._file_path
        if path is None:
            raise ValueError("No file path specified")
        
        if not path.exists():
            raise FileNotFoundError(f"Database file not found: {path}")
        
        encrypted_data = None
        decrypted_bytes = None
        plaintext_str = None
        
        try:
            with open(path, "rb") as f:
                header = f.read(PM_HEADER_SIZE)
                if len(header) < PM_HEADER_SIZE:
                    raise ValueError("Invalid database file - header too small")
                
                magic, version, salt, nonce, tag, encrypted_len = struct.unpack(
                    "<4sI16s12s16sQ", header
                )
                
                if magic != PM_FILE_MAGIC:
                    raise ValueError("Invalid database file - wrong magic number")
                
                if version > PM_FILE_VERSION:
                    raise ValueError(
                        f"Database file version {version} is newer than supported version {PM_FILE_VERSION}"
                    )
                
                encrypted_ciphertext = f.read(encrypted_len)
                if len(encrypted_ciphertext) != encrypted_len:
                    raise ValueError("Invalid database file - truncated data")
            
            encrypted_data = EncryptedData(
                ciphertext=encrypted_ciphertext,
                nonce=nonce,
                tag=tag,
                salt=salt,
            )
            
            password_str = self._password.to_str()
            try:
                self._crypto_manager = CryptoManager(password_str, salt)
            finally:
                pass
            
            decrypted_bytes = self._crypto_manager.decrypt(encrypted_data)
            
            plaintext_str = decrypted_bytes.decode("utf-8")
            database_dict = json.loads(plaintext_str)
            
            self._database = PasswordDatabase.from_dict(database_dict)
            self._file_path = path
            
            return self._database
            
        finally:
            if decrypted_bytes is not None:
                secure_erase_buffer(bytearray(decrypted_bytes))
            if plaintext_str is not None:
                plaintext_str = None

    def save(self, file_path: Optional[Path] = None) -> None:
        if self._closed:
            raise RuntimeError("StorageManager has been closed")
        
        if self._database is None:
            raise ValueError("No database to save")
        
        plaintext = None
        plaintext_bytes = None
        
        try:
            if self._crypto_manager is None:
                password_str = self._password.to_str()
                try:
                    self._crypto_manager = CryptoManager(password_str)
                finally:
                    pass
            
            path = file_path or self._file_path
            if path is None:
                raise ValueError("No file path specified")
            
            database_dict = self._database.to_dict()
            plaintext = json.dumps(database_dict, ensure_ascii=False)
            plaintext_bytes = plaintext.encode("utf-8")
            
            encrypted = self._crypto_manager.encrypt(plaintext_bytes)
            
            header = struct.pack(
                "<4sI16s12s16sQ",
                PM_FILE_MAGIC,
                PM_FILE_VERSION,
                encrypted.salt,
                encrypted.nonce,
                encrypted.tag,
                len(encrypted.ciphertext),
            )
            
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, "wb") as f:
                f.write(header)
                f.write(encrypted.ciphertext)
            
            self._file_path = path
            
        finally:
            if plaintext_bytes is not None:
                secure_erase_buffer(bytearray(plaintext_bytes))
            if plaintext is not None:
                plaintext = None

    def close(self) -> None:
        if self._closed:
            return
        
        try:
            if self._crypto_manager is not None:
                self._crypto_manager.close()
                self._crypto_manager = None
            
            if self._database is not None:
                for entry in self._database.entries.values():
                    if hasattr(entry, '_password_secured') and entry._password_secured:
                        entry._password_secured.secure_erase()
                    for att in entry.attachments.values():
                        if hasattr(att, '_data_secured') and att._data_secured:
                            att._data_secured.secure_erase()
                self._database = None
            
            if self._password is not None:
                self._password.secure_erase()
                self._password = None
                
        finally:
            self._closed = True

    def __enter__(self):
        if self._closed:
            raise RuntimeError("Cannot reuse closed StorageManager")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass


def create_database(
    password: str,
    file_path: Path,
) -> StorageManager:
    manager = StorageManager(password, file_path)
    manager.create_new()
    manager.save()
    return manager


def load_database(
    password: str,
    file_path: Path,
) -> StorageManager:
    manager = StorageManager(password, file_path)
    manager.load()
    return manager


def is_valid_database_file(file_path: Path) -> bool:
    if not file_path.exists():
        return False
    
    try:
        with open(file_path, "rb") as f:
            header = f.read(8)
            if len(header) < 8:
                return False
            
            magic, version = struct.unpack("<4sI", header[:8])
            return magic == PM_FILE_MAGIC and version <= PM_FILE_VERSION
    except Exception:
        return False
