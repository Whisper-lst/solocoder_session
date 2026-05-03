import ctypes
import platform
from typing import Union, Optional, TypeVar, Generic


_T = TypeVar('_T', bound='SecureMemory')


class SecureMemory:
    __slots__ = ('_data', '_size')
    
    def __init__(self, data: Union[bytes, bytearray, str, int], encoding: str = 'utf-8'):
        if isinstance(data, int):
            if data < 0:
                raise ValueError("Size cannot be negative")
            self._size = data
            self._data = bytearray(data)
        elif isinstance(data, str):
            bytes_data = data.encode(encoding)
            self._size = len(bytes_data)
            self._data = bytearray(bytes_data)
        elif isinstance(data, (bytes, bytearray)):
            self._size = len(data)
            self._data = bytearray(data)
        else:
            raise TypeError(f"Unsupported data type: {type(data)}")
    
    def __len__(self) -> int:
        return self._size
    
    def __bytes__(self) -> bytes:
        return bytes(self._data)
    
    def __str__(self) -> str:
        try:
            return self._data.decode('utf-8')
        except UnicodeDecodeError:
            return f"<SecureMemory {self._size} bytes>"
    
    def __repr__(self) -> str:
        return f"SecureMemory(size={self._size})"
    
    def __bool__(self) -> bool:
        return self._size > 0
    
    def secure_erase(self) -> None:
        if self._data is None:
            return
        
        data_len = len(self._data)
        if data_len == 0:
            return
        
        if platform.system() == "Windows":
            kernel32 = ctypes.windll.kernel32
            buffer = (ctypes.c_uint8 * data_len).from_buffer(self._data)
            kernel32.RtlZeroMemory(buffer, data_len)
        else:
            for i in range(data_len):
                self._data[i] = 0
            
            for i in range(data_len):
                if self._data[i] != 0:
                    self._data[i] = 0
        
        self._size = 0
    
    def get_data(self) -> bytearray:
        return self._data
    
    def to_bytes(self) -> bytes:
        return bytes(self._data)
    
    def to_str(self, encoding: str = 'utf-8') -> str:
        return self._data.decode(encoding)
    
    def copy(self: _T) -> _T:
        return self.__class__(self._data)
    
    def __enter__(self: _T) -> _T:
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.secure_erase()
    
    def __del__(self):
        try:
            self.secure_erase()
        except Exception:
            pass


class SecureString(SecureMemory):
    __slots__ = ('_encoding',)
    
    def __init__(self, data: Union[str, bytes, bytearray, SecureMemory], encoding: str = 'utf-8'):
        self._encoding = encoding
        if isinstance(data, SecureMemory):
            super().__init__(data.get_data())
        else:
            super().__init__(data, encoding)
    
    def __str__(self) -> str:
        return self._data.decode(self._encoding)
    
    def to_str(self) -> str:
        return self._data.decode(self._encoding)


class SecureKey(SecureMemory):
    __slots__ = ()
    
    def __init__(self, data: Union[bytes, bytearray, int]):
        super().__init__(data)
    
    def __repr__(self) -> str:
        return f"SecureKey(size={self._size})"


def secure_erase_buffer(buffer: Union[bytearray, memoryview]) -> None:
    if isinstance(buffer, memoryview):
        buf = buffer.cast('B')
        for i in range(len(buf)):
            buf[i] = 0
    elif isinstance(buffer, bytearray):
        data_len = len(buffer)
        if data_len == 0:
            return
        
        if platform.system() == "Windows":
            kernel32 = ctypes.windll.kernel32
            ctypes_buffer = (ctypes.c_uint8 * data_len).from_buffer(buffer)
            kernel32.RtlZeroMemory(ctypes_buffer, data_len)
        else:
            for i in range(data_len):
                buffer[i] = 0
    else:
        raise TypeError(f"Cannot erase immutable type: {type(buffer)}")


def secure_create_temp_string(value: str) -> SecureString:
    with SecureString(value) as secure_str:
        result = secure_str.copy()
    return result


def secure_create_temp_bytes(value: bytes) -> SecureMemory:
    with SecureMemory(value) as secure_mem:
        result = secure_mem.copy()
    return result
