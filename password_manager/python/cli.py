import argparse
import getpass
import sys
from pathlib import Path
from typing import Optional

from .crypto import generate_secure_password
from .models import PasswordEntry, Attachment
from .storage import StorageManager, is_valid_database_file, create_database


class PasswordManagerCLI:
    def __init__(self):
        self.parser = self._create_parser()
        self._current_manager: Optional[StorageManager] = None
        self._current_db_path: Optional[Path] = None

    def _create_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            description="Secure Password Manager - Store and manage your sensitive information",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Create a new password database
  pm create --db my_passwords.pmdb

  # Add a new password entry
  pm add --db my_passwords.pmdb --title "GitHub" --username "john" --url "https://github.com"

  # List all entries
  pm list --db my_passwords.pmdb

  # Search for entries
  pm search --db my_passwords.pmdb --query "github"

  # Generate a secure password
  pm generate --length 32
            """,
        )

        subparsers = parser.add_subparsers(dest="command", help="Available commands")

        create_parser = subparsers.add_parser("create", help="Create a new password database")
        create_parser.add_argument("--db", required=True, help="Path to the database file")

        add_parser = subparsers.add_parser("add", help="Add a new password entry")
        add_parser.add_argument("--db", required=True, help="Path to the database file")
        add_parser.add_argument("--title", required=True, help="Title for the entry")
        add_parser.add_argument("--username", default="", help="Username")
        add_parser.add_argument("--password", help="Password (will prompt if not provided)")
        add_parser.add_argument("--url", default="", help="URL")
        add_parser.add_argument("--notes", default="", help="Notes")
        add_parser.add_argument("--tags", nargs="*", default=[], help="Tags")
        add_parser.add_argument("--generate-password", action="store_true", help="Generate a secure password")
        add_parser.add_argument("--password-length", type=int, default=32, help="Length for generated password")

        edit_parser = subparsers.add_parser("edit", help="Edit an existing password entry")
        edit_parser.add_argument("--db", required=True, help="Path to the database file")
        edit_parser.add_argument("--id", required=True, help="ID of the entry to edit")
        edit_parser.add_argument("--title", help="New title")
        edit_parser.add_argument("--username", help="New username")
        edit_parser.add_argument("--password", help="New password")
        edit_parser.add_argument("--url", help="New URL")
        edit_parser.add_argument("--notes", help="New notes")
        edit_parser.add_argument("--tags", nargs="*", help="New tags (replaces existing)")

        delete_parser = subparsers.add_parser("delete", help="Delete a password entry")
        delete_parser.add_argument("--db", required=True, help="Path to the database file")
        delete_parser.add_argument("--id", required=True, help="ID of the entry to delete")
        delete_parser.add_argument("--force", action="store_true", help="Skip confirmation prompt")

        list_parser = subparsers.add_parser("list", help="List all password entries")
        list_parser.add_argument("--db", required=True, help="Path to the database file")
        list_parser.add_argument("--show-passwords", action="store_true", help="Show passwords in output")

        search_parser = subparsers.add_parser("search", help="Search password entries")
        search_parser.add_argument("--db", required=True, help="Path to the database file")
        search_parser.add_argument("--query", required=True, help="Search query")
        search_parser.add_argument("--case-sensitive", action="store_true", help="Case-sensitive search")
        search_parser.add_argument("--show-passwords", action="store_true", help="Show passwords in output")

        show_parser = subparsers.add_parser("show", help="Show details of a specific entry")
        show_parser.add_argument("--db", required=True, help="Path to the database file")
        show_parser.add_argument("--id", required=True, help="ID of the entry to show")
        show_parser.add_argument("--show-passwords", action="store_true", help="Show password in output")

        add_attachment_parser = subparsers.add_parser("add-attachment", help="Add attachment to an entry")
        add_attachment_parser.add_argument("--db", required=True, help="Path to the database file")
        add_attachment_parser.add_argument("--id", required=True, help="ID of the entry")
        add_attachment_parser.add_argument("--file", required=True, help="Path to the file to attach")
        add_attachment_parser.add_argument("--name", help="Name for the attachment (defaults to filename)")

        extract_attachment_parser = subparsers.add_parser("extract-attachment", help="Extract attachment from an entry")
        extract_attachment_parser.add_argument("--db", required=True, help="Path to the database file")
        extract_attachment_parser.add_argument("--id", required=True, help="ID of the entry")
        extract_attachment_parser.add_argument("--attachment-id", required=True, help="ID of the attachment")
        extract_attachment_parser.add_argument("--output", required=True, help="Output file path")

        generate_parser = subparsers.add_parser("generate", help="Generate a secure password")
        generate_parser.add_argument("--length", type=int, default=32, help="Password length (default: 32)")
        generate_parser.add_argument("--copy", action="store_true", help="Copy to clipboard (if pyperclip is available)")

        return parser

    def _get_password(self, prompt: str = "Enter master password: ") -> str:
        return getpass.getpass(prompt)

    def _open_database(self, db_path: str) -> StorageManager:
        path = Path(db_path).expanduser().resolve()
        
        if not path.exists():
            raise FileNotFoundError(f"Database file not found: {path}")
        
        if not is_valid_database_file(path):
            raise ValueError(f"Not a valid password database file: {path}")
        
        password = self._get_password()
        manager = StorageManager(password, path)
        manager.load()
        
        return manager

    def _create_database(self, db_path: str) -> StorageManager:
        path = Path(db_path).expanduser().resolve()
        
        if path.exists():
            confirm = input(f"Database file already exists. Overwrite? (y/N): ")
            if confirm.lower() != "y":
                print("Operation cancelled.")
                sys.exit(0)
        
        password = self._get_password("Create master password: ")
        password_confirm = self._get_password("Confirm master password: ")
        
        if password != password_confirm:
            print("Passwords do not match!")
            sys.exit(1)
        
        return create_database(password, path)

    def _print_entry(self, entry: PasswordEntry, show_password: bool = False, detailed: bool = False):
        print("=" * 60)
        print(f"Title:    {entry.title}")
        print(f"ID:       {entry.id}")
        print(f"Username: {entry.username}")
        if show_password:
            print(f"Password: {entry.password}")
        else:
            print(f"Password: {'*' * len(entry.password) if entry.password else '(not set)'}")
        if entry.url:
            print(f"URL:      {entry.url}")
        if entry.tags:
            print(f"Tags:     {', '.join(entry.tags)}")
        if entry.notes:
            print(f"Notes:    {entry.notes}")
        if detailed and entry.attachments:
            print("\nAttachments:")
            for att in entry.attachments.values():
                print(f"  - {att.name} ({att.file_name}, ID: {att.id})")
        print(f"\nCreated:  {entry.created_at}")
        print(f"Modified: {entry.modified_at}")
        print("=" * 60)

    def run(self, args=None):
        parsed_args = self.parser.parse_args(args)
        
        if not parsed_args.command:
            self.parser.print_help()
            return

        try:
            if parsed_args.command == "create":
                self._cmd_create(parsed_args)
            elif parsed_args.command == "add":
                self._cmd_add(parsed_args)
            elif parsed_args.command == "edit":
                self._cmd_edit(parsed_args)
            elif parsed_args.command == "delete":
                self._cmd_delete(parsed_args)
            elif parsed_args.command == "list":
                self._cmd_list(parsed_args)
            elif parsed_args.command == "search":
                self._cmd_search(parsed_args)
            elif parsed_args.command == "show":
                self._cmd_show(parsed_args)
            elif parsed_args.command == "add-attachment":
                self._cmd_add_attachment(parsed_args)
            elif parsed_args.command == "extract-attachment":
                self._cmd_extract_attachment(parsed_args)
            elif parsed_args.command == "generate":
                self._cmd_generate(parsed_args)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    def _cmd_create(self, args):
        manager = self._create_database(args.db)
        print(f"Database created successfully: {args.db}")
        manager.close()

    def _cmd_add(self, args):
        manager = self._open_database(args.db)
        
        if args.generate_password:
            password = generate_secure_password(args.password_length)
            print(f"Generated password: {password}")
        elif args.password:
            password = args.password
        else:
            password = getpass.getpass("Enter password for entry: ")
        
        entry = PasswordEntry(
            id="",
            title=args.title,
            username=args.username,
            password=password,
            url=args.url,
            notes=args.notes,
            tags=args.tags,
        )
        
        manager.database.add_entry(entry)
        manager.save()
        
        print(f"Entry added successfully. ID: {entry.id}")
        self._print_entry(entry, show_password=True)
        manager.close()

    def _cmd_edit(self, args):
        manager = self._open_database(args.db)
        
        entry = manager.database.get_entry(args.id)
        if not entry:
            print(f"Entry not found: {args.id}")
            manager.close()
            sys.exit(1)
        
        updates = {}
        if args.title is not None:
            updates["title"] = args.title
        if args.username is not None:
            updates["username"] = args.username
        if args.password is not None:
            updates["password"] = args.password
        if args.url is not None:
            updates["url"] = args.url
        if args.notes is not None:
            updates["notes"] = args.notes
        if args.tags is not None:
            updates["tags"] = args.tags
        
        if updates:
            entry.update(**updates)
            manager.save()
            print("Entry updated successfully.")
        else:
            print("No changes specified.")
        
        self._print_entry(entry, show_password=True)
        manager.close()

    def _cmd_delete(self, args):
        manager = self._open_database(args.db)
        
        entry = manager.database.get_entry(args.id)
        if not entry:
            print(f"Entry not found: {args.id}")
            manager.close()
            sys.exit(1)
        
        if not args.force:
            confirm = input(f"Delete entry '{entry.title}'? (y/N): ")
            if confirm.lower() != "y":
                print("Operation cancelled.")
                manager.close()
                return
        
        manager.database.remove_entry(args.id)
        manager.save()
        print(f"Entry deleted: {args.id}")
        manager.close()

    def _cmd_list(self, args):
        manager = self._open_database(args.db)
        
        if manager.database.entry_count == 0:
            print("No entries in database.")
            manager.close()
            return
        
        print(f"Total entries: {manager.database.entry_count}\n")
        for entry in manager.database.entries.values():
            self._print_entry(entry, show_password=args.show_passwords)
            print()
        
        manager.close()

    def _cmd_search(self, args):
        manager = self._open_database(args.db)
        
        results = manager.database.search_entries(
            args.query,
            case_sensitive=args.case_sensitive,
        )
        
        if not results:
            print(f"No entries found for query: {args.query}")
            manager.close()
            return
        
        print(f"Found {len(results)} entries:\n")
        for entry in results:
            self._print_entry(entry, show_password=args.show_passwords)
            print()
        
        manager.close()

    def _cmd_show(self, args):
        manager = self._open_database(args.db)
        
        entry = manager.database.get_entry(args.id)
        if not entry:
            print(f"Entry not found: {args.id}")
            manager.close()
            sys.exit(1)
        
        self._print_entry(entry, show_password=args.show_passwords, detailed=True)
        manager.close()

    def _cmd_add_attachment(self, args):
        manager = self._open_database(args.db)
        
        entry = manager.database.get_entry(args.id)
        if not entry:
            print(f"Entry not found: {args.id}")
            manager.close()
            sys.exit(1)
        
        file_path = Path(args.file).expanduser().resolve()
        attachment = Attachment.from_file(file_path, name=args.name)
        
        entry.add_attachment(attachment)
        manager.save()
        
        print(f"Attachment added successfully. ID: {attachment.id}")
        print(f"Name: {attachment.name}")
        print(f"File: {attachment.file_name}")
        print(f"Size: {len(attachment.data)} bytes")
        
        manager.close()

    def _cmd_extract_attachment(self, args):
        manager = self._open_database(args.db)
        
        entry = manager.database.get_entry(args.id)
        if not entry:
            print(f"Entry not found: {args.id}")
            manager.close()
            sys.exit(1)
        
        attachment = entry.get_attachment(args.attachment_id)
        if not attachment:
            print(f"Attachment not found: {args.attachment_id}")
            manager.close()
            sys.exit(1)
        
        output_path = Path(args.output).expanduser().resolve()
        attachment.save_to_file(output_path)
        
        print(f"Attachment extracted to: {output_path}")
        print(f"Name: {attachment.name}")
        print(f"Size: {len(attachment.data)} bytes")
        
        manager.close()

    def _cmd_generate(self, args):
        password = generate_secure_password(args.length)
        print(password)
        
        if args.copy:
            try:
                import pyperclip
                pyperclip.copy(password)
                print("(Copied to clipboard)")
            except ImportError:
                print("(pyperclip not installed - cannot copy to clipboard)")


def main():
    cli = PasswordManagerCLI()
    cli.run()


if __name__ == "__main__":
    main()
