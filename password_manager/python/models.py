import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from .secure_mem import SecureMemory, SecureString, secure_erase_buffer


@dataclass
class Attachment:
    id: str
    name: str
    file_name: str
    _data: SecureMemory
    mime_type: str = "application/octet-stream"
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __init__(
        self,
        id: str,
        name: str,
        file_name: str,
        data: Any,
        mime_type: str = "application/octet-stream",
        created_at: Any = None,
        modified_at: Any = None,
        metadata: Dict[str, Any] = None,
    ):
        self.id = id
        self.name = name
        self.file_name = file_name
        self.mime_type = mime_type
        self.metadata = metadata if metadata is not None else {}
        
        if isinstance(created_at, str):
            self.created_at = datetime.fromisoformat(created_at)
        else:
            self.created_at = created_at if created_at is not None else datetime.now()
        
        if isinstance(modified_at, str):
            self.modified_at = datetime.fromisoformat(modified_at)
        else:
            self.modified_at = modified_at if modified_at is not None else datetime.now()
        
        if isinstance(data, SecureMemory):
            self._data = data
        elif isinstance(data, (bytes, bytearray)):
            self._data = SecureMemory(data)
        elif isinstance(data, str):
            import base64
            decoded = base64.b64decode(data)
            self._data = SecureMemory(decoded)
        else:
            raise TypeError(f"Unsupported data type: {type(data)}")

    @property
    def data(self) -> bytes:
        return self._data.to_bytes()

    @property
    def data_secured(self) -> SecureMemory:
        return self._data

    def to_dict(self) -> Dict[str, Any]:
        import base64
        data_bytes = self._data.to_bytes()
        try:
            return {
                "id": self.id,
                "name": self.name,
                "file_name": self.file_name,
                "data": base64.b64encode(data_bytes).decode("utf-8"),
                "mime_type": self.mime_type,
                "created_at": self.created_at.isoformat(),
                "modified_at": self.modified_at.isoformat(),
                "metadata": self.metadata,
            }
        finally:
            secure_erase_buffer(bytearray(data_bytes))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Attachment":
        return cls(**data)

    @classmethod
    def from_file(
        cls, file_path: Path, name: Optional[str] = None
    ) -> "Attachment":
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        with open(file_path, "rb") as f:
            raw_data = f.read()
        
        data = SecureMemory(raw_data)
        secure_erase_buffer(bytearray(raw_data))
        
        import mimetypes
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type is None:
            mime_type = "application/octet-stream"
        
        return cls(
            id=str(uuid.uuid4()),
            name=name or file_path.stem,
            file_name=file_path.name,
            data=data,
            mime_type=mime_type,
        )

    def save_to_file(self, output_path: Path) -> None:
        data_bytes = self._data.to_bytes()
        try:
            with open(output_path, "wb") as f:
                f.write(data_bytes)
        finally:
            secure_erase_buffer(bytearray(data_bytes))

    def secure_erase(self) -> None:
        if self._data is not None:
            self._data.secure_erase()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.secure_erase()

    def __del__(self):
        try:
            self.secure_erase()
        except Exception:
            pass


@dataclass
class PasswordEntry:
    id: str
    title: str
    username: str = ""
    _password: Optional[SecureString] = None
    url: str = ""
    notes: str = ""
    attachments: Dict[str, Attachment] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __init__(
        self,
        id: str,
        title: str,
        username: str = "",
        password: str = "",
        _password: Optional[SecureString] = None,
        url: str = "",
        notes: str = "",
        attachments: Any = None,
        tags: List[str] = None,
        created_at: Any = None,
        modified_at: Any = None,
        metadata: Dict[str, Any] = None,
    ):
        if isinstance(id, str) and not id:
            self.id = str(uuid.uuid4())
        else:
            self.id = id
        
        self.title = title
        self.username = username
        self.url = url
        self.notes = notes
        self.tags = tags if tags is not None else []
        self.metadata = metadata if metadata is not None else {}
        
        if isinstance(created_at, str):
            self.created_at = datetime.fromisoformat(created_at)
        else:
            self.created_at = created_at if created_at is not None else datetime.now()
        
        if isinstance(modified_at, str):
            self.modified_at = datetime.fromisoformat(modified_at)
        else:
            self.modified_at = modified_at if modified_at is not None else datetime.now()
        
        if _password is not None:
            self._password = _password
        elif password:
            self._password = SecureString(password)
        else:
            self._password = SecureString("")
        
        if attachments is None:
            self.attachments = {}
        elif isinstance(attachments, list):
            self.attachments = {}
            for att_data in attachments:
                att = Attachment.from_dict(att_data)
                self.attachments[att.id] = att
        elif isinstance(attachments, dict):
            self.attachments = {}
            for k, v in attachments.items():
                if isinstance(v, dict):
                    att = Attachment.from_dict(v)
                    self.attachments[k] = att
                else:
                    self.attachments[k] = v
        else:
            self.attachments = {}

    @property
    def password(self) -> str:
        if self._password is None:
            return ""
        return self._password.to_str()

    @password.setter
    def password(self, value: str):
        if self._password is not None:
            self._password.secure_erase()
        self._password = SecureString(value)

    @property
    def password_secured(self) -> Optional[SecureString]:
        return self._password

    def to_dict(self) -> Dict[str, Any]:
        password_str = self.password
        try:
            attachments_list = []
            for att in self.attachments.values():
                attachments_list.append(att.to_dict())
            
            return {
                "id": self.id,
                "title": self.title,
                "username": self.username,
                "password": password_str,
                "url": self.url,
                "notes": self.notes,
                "attachments": attachments_list,
                "tags": self.tags,
                "created_at": self.created_at.isoformat(),
                "modified_at": self.modified_at.isoformat(),
                "metadata": self.metadata,
            }
        finally:
            password_str = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PasswordEntry":
        return cls(**data)

    def add_attachment(self, attachment: Attachment) -> None:
        self.attachments[attachment.id] = attachment
        self.modified_at = datetime.now()

    def remove_attachment(self, attachment_id: str) -> bool:
        if attachment_id in self.attachments:
            attachment = self.attachments[attachment_id]
            attachment.secure_erase()
            del self.attachments[attachment_id]
            self.modified_at = datetime.now()
            return True
        return False

    def get_attachment(self, attachment_id: str) -> Optional[Attachment]:
        return self.attachments.get(attachment_id)

    _ALLOWED_UPDATE_FIELDS = frozenset({
        'title',
        'username',
        'password',
        'url',
        'notes',
        'tags',
        'metadata',
    })

    def update(self, **kwargs) -> None:
        illegal_fields = set(kwargs.keys()) - self._ALLOWED_UPDATE_FIELDS
        if illegal_fields:
            raise ValueError(
                f"Cannot modify restricted fields: {', '.join(sorted(illegal_fields))}. "
                f"Allowed fields are: {', '.join(sorted(self._ALLOWED_UPDATE_FIELDS))}"
            )
        
        for key, value in kwargs.items():
            if key == 'password':
                self.password = value
            else:
                setattr(self, key, value)
        
        self.modified_at = datetime.now()

    def secure_erase(self) -> None:
        if self._password is not None:
            self._password.secure_erase()
            self._password = None
        
        for attachment in self.attachments.values():
            attachment.secure_erase()
        
        self.attachments.clear()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.secure_erase()

    def __del__(self):
        try:
            self.secure_erase()
        except Exception:
            pass


@dataclass
class PasswordDatabase:
    version: int = 1
    entries: Dict[str, PasswordEntry] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __init__(
        self,
        version: int = 1,
        entries: Any = None,
        created_at: Any = None,
        modified_at: Any = None,
        metadata: Dict[str, Any] = None,
    ):
        self.version = version
        self.metadata = metadata if metadata is not None else {}
        
        if isinstance(created_at, str):
            self.created_at = datetime.fromisoformat(created_at)
        else:
            self.created_at = created_at if created_at is not None else datetime.now()
        
        if isinstance(modified_at, str):
            self.modified_at = datetime.fromisoformat(modified_at)
        else:
            self.modified_at = modified_at if modified_at is not None else datetime.now()
        
        if entries is None:
            self.entries = {}
        elif isinstance(entries, list):
            self.entries = {}
            for entry_data in entries:
                entry = PasswordEntry.from_dict(entry_data)
                self.entries[entry.id] = entry
        elif isinstance(entries, dict):
            self.entries = {}
            for k, v in entries.items():
                if isinstance(v, dict):
                    entry = PasswordEntry.from_dict(v)
                    self.entries[k] = entry
                else:
                    self.entries[k] = v
        else:
            self.entries = {}

    def to_dict(self) -> Dict[str, Any]:
        entries_list = []
        for entry in self.entries.values():
            entries_list.append(entry.to_dict())
        
        return {
            "version": self.version,
            "entries": entries_list,
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PasswordDatabase":
        return cls(**data)

    def add_entry(self, entry: PasswordEntry) -> None:
        self.entries[entry.id] = entry
        self.modified_at = datetime.now()

    def remove_entry(self, entry_id: str) -> bool:
        if entry_id in self.entries:
            entry = self.entries[entry_id]
            entry.secure_erase()
            del self.entries[entry_id]
            self.modified_at = datetime.now()
            return True
        return False

    def get_entry(self, entry_id: str) -> Optional[PasswordEntry]:
        return self.entries.get(entry_id)

    def search_entries(
        self, query: str, case_sensitive: bool = False
    ) -> List[PasswordEntry]:
        results = []
        if not case_sensitive:
            query = query.lower()

        for entry in self.entries.values():
            search_fields = [
                entry.title,
                entry.username,
                entry.url,
                entry.notes,
                " ".join(entry.tags),
            ]
            search_text = " ".join(search_fields)
            if not case_sensitive:
                search_text = search_text.lower()
            
            if query in search_text:
                results.append(entry)
        
        return results

    def get_entries_by_tag(self, tag: str) -> List[PasswordEntry]:
        return [
            entry for entry in self.entries.values()
            if tag in entry.tags
        ]

    @property
    def entry_count(self) -> int:
        return len(self.entries)

    def secure_erase(self) -> None:
        for entry in self.entries.values():
            entry.secure_erase()
        self.entries.clear()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.secure_erase()

    def __del__(self):
        try:
            self.secure_erase()
        except Exception:
            pass
