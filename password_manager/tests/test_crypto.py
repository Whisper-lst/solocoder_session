#!/usr/bin/env python3
"""
Unit tests for the crypto module.
"""

import unittest
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from password_manager.python.crypto import (
    CryptoManager,
    EncryptedData,
    encrypt_data,
    decrypt_data,
    generate_secure_password,
    PM_KEY_SIZE,
    PM_SALT_SIZE,
    PM_NONCE_SIZE,
    PM_TAG_SIZE,
)


class TestCryptoManager(unittest.TestCase):
    """Test cases for CryptoManager class."""

    def test_generate_secure_password(self):
        """Test secure password generation."""
        password = generate_secure_password(32)
        self.assertEqual(len(password), 32)
        
        password2 = generate_secure_password(16)
        self.assertEqual(len(password2), 16)
        
        self.assertNotEqual(password, password2)

    def test_generate_secure_password_min_length(self):
        """Test password generation with minimum length."""
        with self.assertRaises(ValueError):
            generate_secure_password(7)

    def test_crypto_manager_creation(self):
        """Test CryptoManager creation."""
        with CryptoManager("test_password") as cm:
            self.assertIsNotNone(cm.salt)
            self.assertEqual(len(cm.salt), PM_SALT_SIZE)

    def test_crypto_manager_with_salt(self):
        """Test CryptoManager with predefined salt."""
        salt = b'\x00' * PM_SALT_SIZE
        with CryptoManager("test_password", salt) as cm:
            self.assertEqual(cm.salt, salt)

    def test_encryption_decryption(self):
        """Test encryption and decryption cycle."""
        test_data = b"Hello, World! This is a test message."
        
        with CryptoManager("my_secure_password") as cm:
            encrypted = cm.encrypt(test_data)
            
            self.assertIsInstance(encrypted, EncryptedData)
            self.assertEqual(len(encrypted.nonce), PM_NONCE_SIZE)
            self.assertEqual(len(encrypted.tag), PM_TAG_SIZE)
            self.assertEqual(len(encrypted.salt), PM_SALT_SIZE)
            
            decrypted = cm.decrypt(encrypted)
            self.assertEqual(decrypted, test_data)

    def test_encryption_decryption_different_manager(self):
        """Test decryption with a new CryptoManager instance."""
        test_data = b"Secret data that needs encryption."
        
        with CryptoManager("password123") as cm1:
            encrypted = cm1.encrypt(test_data)
        
        with CryptoManager("password123", encrypted.salt) as cm2:
            decrypted = cm2.decrypt(encrypted)
            self.assertEqual(decrypted, test_data)

    def test_wrong_password_decryption(self):
        """Test that wrong password fails decryption."""
        test_data = b"Top secret information."
        
        with CryptoManager("correct_password") as cm:
            encrypted = cm.encrypt(test_data)
        
        with CryptoManager("wrong_password", encrypted.salt) as cm2:
            with self.assertRaises(RuntimeError):
                cm2.decrypt(encrypted)

    def test_encrypt_data_function(self):
        """Test the encrypt_data helper function."""
        test_data = b"Test data for encrypt_data function."
        encrypted = encrypt_data(test_data, "test_password")
        
        self.assertIsInstance(encrypted, EncryptedData)
        self.assertEqual(len(encrypted.ciphertext), len(test_data))

    def test_decrypt_data_function(self):
        """Test the decrypt_data helper function."""
        test_data = b"Data to encrypt and decrypt."
        encrypted = encrypt_data(test_data, "my_password")
        decrypted = decrypt_data(encrypted, "my_password")
        
        self.assertEqual(decrypted, test_data)

    def test_large_data_encryption(self):
        """Test encryption of large data."""
        large_data = b"A" * 100000
        
        with CryptoManager("secure_password") as cm:
            encrypted = cm.encrypt(large_data)
            decrypted = cm.decrypt(encrypted)
            
            self.assertEqual(decrypted, large_data)

    def test_binary_data_encryption(self):
        """Test encryption of binary data."""
        binary_data = bytes(range(256)) * 100
        
        with CryptoManager("binary_test") as cm:
            encrypted = cm.encrypt(binary_data)
            decrypted = cm.decrypt(encrypted)
            
            self.assertEqual(decrypted, binary_data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
