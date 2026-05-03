#!/usr/bin/env python3
"""
Unit tests for the models module.
"""

import unittest
import sys
import json
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from password_manager.python.models import (
    Attachment,
    PasswordEntry,
    PasswordDatabase,
)


class TestAttachment(unittest.TestCase):
    """Test cases for Attachment class."""

    def test_attachment_creation(self):
        """Test basic attachment creation."""
        attachment = Attachment(
            id="test_id",
            name="Test Document",
            file_name="test.pdf",
            data=b"PDF file content here",
            mime_type="application/pdf",
        )
        
        self.assertEqual(attachment.id, "test_id")
        self.assertEqual(attachment.name, "Test Document")
        self.assertEqual(attachment.file_name, "test.pdf")
        self.assertEqual(attachment.data, b"PDF file content here")
        self.assertEqual(attachment.mime_type, "application/pdf")
        self.assertIsInstance(attachment.created_at, datetime)
        self.assertIsInstance(attachment.modified_at, datetime)

    def test_attachment_to_dict(self):
        """Test attachment serialization."""
        attachment = Attachment(
            id="att123",
            name="My File",
            file_name="file.txt",
            data=b"Hello, World!",
            mime_type="text/plain",
        )
        
        data_dict = attachment.to_dict()
        
        self.assertEqual(data_dict["id"], "att123")
        self.assertEqual(data_dict["name"], "My File")
        self.assertEqual(data_dict["file_name"], "file.txt")
        self.assertIn("data", data_dict)
        self.assertEqual(data_dict["mime_type"], "text/plain")

    def test_attachment_from_dict(self):
        """Test attachment deserialization."""
        import base64
        
        data_dict = {
            "id": "test_att",
            "name": "Test",
            "file_name": "test.bin",
            "data": base64.b64encode(b"binary data").decode("utf-8"),
            "mime_type": "application/octet-stream",
            "created_at": "2024-01-01T12:00:00",
            "modified_at": "2024-01-01T12:00:00",
            "metadata": {},
        }
        
        attachment = Attachment.from_dict(data_dict)
        
        self.assertEqual(attachment.id, "test_att")
        self.assertEqual(attachment.name, "Test")
        self.assertEqual(attachment.file_name, "test.bin")
        self.assertEqual(attachment.data, b"binary data")
        self.assertIsInstance(attachment.created_at, datetime)


class TestPasswordEntry(unittest.TestCase):
    """Test cases for PasswordEntry class."""

    def test_entry_creation(self):
        """Test basic entry creation."""
        entry = PasswordEntry(
            id="entry1",
            title="GitHub",
            username="john_doe",
            password="secret123",
            url="https://github.com",
            notes="My GitHub account",
            tags=["work", "code"],
        )
        
        self.assertEqual(entry.id, "entry1")
        self.assertEqual(entry.title, "GitHub")
        self.assertEqual(entry.username, "john_doe")
        self.assertEqual(entry.password, "secret123")
        self.assertEqual(entry.url, "https://github.com")
        self.assertEqual(entry.notes, "My GitHub account")
        self.assertEqual(entry.tags, ["work", "code"])

    def test_entry_auto_id(self):
        """Test that empty ID generates a UUID."""
        entry = PasswordEntry(
            id="",
            title="Test",
            username="user",
        )
        
        self.assertNotEqual(entry.id, "")
        self.assertGreater(len(entry.id), 0)

    def test_entry_to_dict(self):
        """Test entry serialization."""
        entry = PasswordEntry(
            id="test_entry",
            title="Test Service",
            username="test_user",
            password="test_pass",
            url="https://test.com",
            notes="Test notes",
            tags=["test"],
        )
        
        data_dict = entry.to_dict()
        
        self.assertEqual(data_dict["id"], "test_entry")
        self.assertEqual(data_dict["title"], "Test Service")
        self.assertEqual(data_dict["username"], "test_user")
        self.assertEqual(data_dict["password"], "test_pass")
        self.assertEqual(data_dict["url"], "https://test.com")
        self.assertEqual(data_dict["notes"], "Test notes")
        self.assertEqual(data_dict["tags"], ["test"])

    def test_entry_from_dict(self):
        """Test entry deserialization."""
        data_dict = {
            "id": "from_dict",
            "title": "From Dict",
            "username": "dict_user",
            "password": "dict_pass",
            "url": "https://dict.com",
            "notes": "Notes from dict",
            "tags": ["dict"],
            "attachments": [],
            "created_at": "2024-01-01T12:00:00",
            "modified_at": "2024-01-01T12:00:00",
            "metadata": {},
        }
        
        entry = PasswordEntry.from_dict(data_dict)
        
        self.assertEqual(entry.id, "from_dict")
        self.assertEqual(entry.title, "From Dict")
        self.assertEqual(entry.username, "dict_user")
        self.assertEqual(entry.tags, ["dict"])

    def test_entry_update(self):
        """Test entry update method."""
        entry = PasswordEntry(
            id="update_test",
            title="Old Title",
            username="old_user",
        )
        
        entry.update(title="New Title", notes="New notes")
        
        self.assertEqual(entry.title, "New Title")
        self.assertEqual(entry.notes, "New notes")
        self.assertEqual(entry.username, "old_user")

    def test_entry_add_attachment(self):
        """Test adding attachments to entry."""
        entry = PasswordEntry(id="", title="Test")
        
        attachment = Attachment(
            id="att1",
            name="Attachment 1",
            file_name="file1.txt",
            data=b"data1",
        )
        
        entry.add_attachment(attachment)
        
        self.assertEqual(len(entry.attachments), 1)
        self.assertIn("att1", entry.attachments)

    def test_entry_remove_attachment(self):
        """Test removing attachments from entry."""
        entry = PasswordEntry(id="", title="Test")
        
        attachment = Attachment(
            id="att_to_remove",
            name="Attachment",
            file_name="file.txt",
            data=b"data",
        )
        
        entry.add_attachment(attachment)
        self.assertEqual(len(entry.attachments), 1)
        
        result = entry.remove_attachment("att_to_remove")
        self.assertTrue(result)
        self.assertEqual(len(entry.attachments), 0)

    def test_entry_get_attachment(self):
        """Test getting attachment from entry."""
        entry = PasswordEntry(id="", title="Test")
        
        attachment = Attachment(
            id="get_att",
            name="Get Attachment",
            file_name="get.txt",
            data=b"get data",
        )
        
        entry.add_attachment(attachment)
        
        retrieved = entry.get_attachment("get_att")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Get Attachment")


class TestPasswordDatabase(unittest.TestCase):
    """Test cases for PasswordDatabase class."""

    def test_database_creation(self):
        """Test basic database creation."""
        db = PasswordDatabase()
        
        self.assertEqual(db.version, 1)
        self.assertEqual(db.entry_count, 0)
        self.assertIsInstance(db.entries, dict)

    def test_add_entry(self):
        """Test adding entries to database."""
        db = PasswordDatabase()
        
        entry = PasswordEntry(
            id="entry1",
            title="Test Entry",
            username="user",
        )
        
        db.add_entry(entry)
        
        self.assertEqual(db.entry_count, 1)
        self.assertIn("entry1", db.entries)

    def test_remove_entry(self):
        """Test removing entries from database."""
        db = PasswordDatabase()
        
        entry = PasswordEntry(id="remove_me", title="Test")
        db.add_entry(entry)
        self.assertEqual(db.entry_count, 1)
        
        result = db.remove_entry("remove_me")
        self.assertTrue(result)
        self.assertEqual(db.entry_count, 0)

    def test_get_entry(self):
        """Test getting entries from database."""
        db = PasswordDatabase()
        
        entry = PasswordEntry(id="get_me", title="Get Me")
        db.add_entry(entry)
        
        retrieved = db.get_entry("get_me")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.title, "Get Me")

    def test_search_entries(self):
        """Test searching entries."""
        db = PasswordDatabase()
        
        entry1 = PasswordEntry(
            id="1",
            title="GitHub Account",
            username="developer",
            tags=["work", "code"],
        )
        
        entry2 = PasswordEntry(
            id="2",
            title="Gmail Account",
            username="user",
            tags=["personal", "email"],
        )
        
        db.add_entry(entry1)
        db.add_entry(entry2)
        
        results = db.search_entries("github")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].title, "GitHub Account")
        
        results2 = db.search_entries("account")
        self.assertEqual(len(results2), 2)

    def test_get_entries_by_tag(self):
        """Test getting entries by tag."""
        db = PasswordDatabase()
        
        entry1 = PasswordEntry(id="1", title="Work 1", tags=["work"])
        entry2 = PasswordEntry(id="2", title="Work 2", tags=["work"])
        entry3 = PasswordEntry(id="3", title="Personal", tags=["personal"])
        
        db.add_entry(entry1)
        db.add_entry(entry2)
        db.add_entry(entry3)
        
        work_entries = db.get_entries_by_tag("work")
        self.assertEqual(len(work_entries), 2)
        
        personal_entries = db.get_entries_by_tag("personal")
        self.assertEqual(len(personal_entries), 1)

    def test_database_to_dict(self):
        """Test database serialization."""
        db = PasswordDatabase()
        
        entry = PasswordEntry(
            id="test_entry",
            title="Test Entry",
            username="test_user",
        )
        
        db.add_entry(entry)
        
        data_dict = db.to_dict()
        
        self.assertEqual(data_dict["version"], 1)
        self.assertEqual(len(data_dict["entries"]), 1)
        self.assertEqual(data_dict["entries"][0]["id"], "test_entry")

    def test_database_from_dict(self):
        """Test database deserialization."""
        data_dict = {
            "version": 1,
            "entries": [
                {
                    "id": "entry1",
                    "title": "From Dict Entry",
                    "username": "dict_user",
                    "password": "",
                    "url": "",
                    "notes": "",
                    "attachments": [],
                    "tags": [],
                    "created_at": "2024-01-01T12:00:00",
                    "modified_at": "2024-01-01T12:00:00",
                    "metadata": {},
                }
            ],
            "created_at": "2024-01-01T12:00:00",
            "modified_at": "2024-01-01T12:00:00",
            "metadata": {},
        }
        
        db = PasswordDatabase.from_dict(data_dict)
        
        self.assertEqual(db.version, 1)
        self.assertEqual(db.entry_count, 1)
        self.assertIn("entry1", db.entries)


if __name__ == "__main__":
    unittest.main(verbosity=2)
