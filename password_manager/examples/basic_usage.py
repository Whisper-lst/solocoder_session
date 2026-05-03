#!/usr/bin/env python3
"""
Basic usage example for the Password Manager.
"""

import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root / "python"))

from password_manager.python import (
    StorageManager,
    PasswordEntry,
    Attachment,
    generate_secure_password,
    create_database,
)


def create_new_database():
    """Example: Create a new password database"""
    print("=" * 60)
    print("Example 1: Create a new password database")
    print("=" * 60)
    
    db_path = Path(__file__).parent / "test_database.pmdb"
    
    master_password = "MySecureMasterPassword123!"
    
    with create_database(master_password, db_path) as manager:
        print(f"Database created: {db_path}")
        print(f"Version: {manager.database.version}")
        print(f"Entries: {manager.database.entry_count}")
    
    return db_path


def add_password_entries(db_path: Path):
    """Example: Add password entries to the database"""
    print("\n" + "=" * 60)
    print("Example 2: Add password entries")
    print("=" * 60)
    
    master_password = "MySecureMasterPassword123!"
    
    with StorageManager(master_password, db_path) as manager:
        manager.load()
        
        entry1 = PasswordEntry(
            id="",
            title="GitHub",
            username="john_doe",
            password=generate_secure_password(32),
            url="https://github.com",
            notes="My main GitHub account",
            tags=["work", "code"],
        )
        manager.database.add_entry(entry1)
        print(f"Added entry: {entry1.title} (ID: {entry1.id})")
        
        entry2 = PasswordEntry(
            id="",
            title="Gmail",
            username="john.doe@gmail.com",
            password="MyGmailPassword123!",
            url="https://mail.google.com",
            tags=["personal", "email"],
        )
        manager.database.add_entry(entry2)
        print(f"Added entry: {entry2.title} (ID: {entry2.id})")
        
        manager.save()
        print(f"Total entries: {manager.database.entry_count}")
        
        return entry1.id


def search_entries(db_path: Path, entry_id: str):
    """Example: Search and retrieve entries"""
    print("\n" + "=" * 60)
    print("Example 3: Search and retrieve entries")
    print("=" * 60)
    
    master_password = "MySecureMasterPassword123!"
    
    with StorageManager(master_password, db_path) as manager:
        manager.load()
        
        print("\nAll entries:")
        for entry in manager.database.entries.values():
            print(f"  - {entry.title}: {entry.username}")
        
        print("\nSearch for 'git':")
        results = manager.database.search_entries("git")
        for entry in results:
            print(f"  Found: {entry.title}")
        
        print("\nEntries with tag 'work':")
        work_entries = manager.database.get_entries_by_tag("work")
        for entry in work_entries:
            print(f"  {entry.title}")
        
        print(f"\nGet entry by ID ({entry_id}):")
        entry = manager.database.get_entry(entry_id)
        if entry:
            print(f"  Title: {entry.title}")
            print(f"  Username: {entry.username}")
            print(f"  Password: {entry.password}")
            print(f"  URL: {entry.url}")


def update_entry(db_path: Path, entry_id: str):
    """Example: Update an existing entry"""
    print("\n" + "=" * 60)
    print("Example 4: Update an existing entry")
    print("=" * 60)
    
    master_password = "MySecureMasterPassword123!"
    
    with StorageManager(master_password, db_path) as manager:
        manager.load()
        
        entry = manager.database.get_entry(entry_id)
        if entry:
            print(f"Before update: {entry.title} - {entry.username}")
            
            entry.update(
                username="john.new@example.com",
                notes="Updated username",
            )
            
            print(f"After update: {entry.title} - {entry.username}")
            print(f"Modified at: {entry.modified_at}")
            
            manager.save()


def cleanup(db_path: Path):
    """Clean up test database"""
    print("\n" + "=" * 60)
    print("Cleanup")
    print("=" * 60)
    
    if db_path.exists():
        db_path.unlink()
        print(f"Removed test database: {db_path}")
    else:
        print("Test database already removed")


def main():
    print("Password Manager - Basic Usage Examples")
    print("=" * 60)
    
    try:
        db_path = create_new_database()
        entry_id = add_password_entries(db_path)
        search_entries(db_path, entry_id)
        update_entry(db_path, entry_id)
    finally:
        cleanup(db_path)
    
    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
