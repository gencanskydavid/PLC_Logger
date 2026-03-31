"""
Utility module for the PLC Logger project.
Provides helper functions for date handling and binary data conversion.
"""
import datetime
import os
import ctypes
import sys
from typing import Literal, Optional, List, Tuple

# Global flag for application lifecycle management
running = True

def get_date(mode: str) -> str:
    """
    Return a formatted date string based on the selected mode.

    Args:
        mode (str): The context of the date request ('file' or 'folder').

    Returns:
        str: Current date formatted for file names (YYMMDD) or folder names (YYMM).

    Raises:
        ValueError: If an invalid mode is provided.
    """
    today = datetime.date.today()
    if mode == "file":
        return today.strftime("%y%m%d")
    elif mode == "folder":
        return today.strftime("%y%m")
    else:
        raise ValueError(f"Invalid mode selected in utils get_date function: {mode}")


def binary_bytes_to_tuple(raw: bytes, length: int, byteorder: Literal['little', 'big'] = 'little', signed: bool = False) -> Tuple[int, ...]:
    """
    Converts a raw bytes object into a tuple of integers by splitting into words.

    Args:
        raw (bytes): The raw binary data.
        length (int): The expected length of the resulting tuple.
        byteorder (str, optional): Byte order for conversion ('little' or 'big'). Defaults to 'little'.
        signed (bool, optional): Whether the data represents signed integers. Defaults to False.

    Returns:
        tuple: A tuple containing the converted integers, zero-padded if necessary.
    """
    # Create a mutable copy and pad data with zeros if shorter than required length
    raw_data = bytearray(raw)
    padding = b'\x00' * (length * 2 - len(raw_data))
    raw_data.extend(padding)
    
    # Extract pairs and convert to integers
    result = []
    for i in range(0, length * 2, 2):
        pair = bytes(raw_data[i:i+2])
        result.append(int.from_bytes(pair, byteorder=byteorder, signed=signed))
    
    return tuple(result)


def binary_string_to_tuple(raw: bytes, length: int, delimiter: Optional[str] = None, encoding: str = 'ascii') -> Tuple:
    """
    Decodes a byte string and splits it into a tuple of values.

    Args:
        raw (bytes): The byte string containing delimited values.
        length (int): The expected length of the resulting tuple.
        delimiter (str, optional): The delimiter character in the string.
        encoding (str, optional): Text encoding to use. Defaults to 'ascii'.

    Returns:
        tuple: A tuple of decoded strings or integers (0 for empty chunks).
    """
    if delimiter:
        delimiter_bytes = delimiter.encode(encoding=encoding)
        raw = raw.rstrip(delimiter_bytes)
    
    # Split by comma (assuming comma-separated values in the binary string)
    chunks = raw.split(b',')
    decoded_chunks = [chunk.decode(encoding=encoding) for chunk in chunks]
    
    # Pad with zeros to fit specified length
    decoded_chunks += [0] * (length - len(decoded_chunks))
    return tuple(decoded_chunks)


def sanitize_sys_path():
    """
    Ensures that a frozen application (via cx_Freeze) is isolated from the 
    system's Python environment and the original source tree.
    """
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        
        # Keep only paths inside the exe directory or cx_Freeze internals
        # Explicitly reject any system Python or site-packages paths
        new_path = []
        for p in sys.path:
            abs_p = os.path.abspath(p)
            is_in_exe_dir = abs_p.lower().startswith(exe_dir.lower())
            is_relative = not os.path.isabs(p)
            is_system_python = ('site-packages' in abs_p or
                                'Python312' in abs_p or
                                'Python311' in abs_p or
                                'Python310' in abs_p)
            if (is_in_exe_dir or is_relative) and not is_system_python:
                new_path.append(p)
        
        seen = set()
        sys.path[:] = [x for x in new_path if not (x in seen or seen.add(x))]
        
        if exe_dir not in sys.path:
            sys.path.insert(0, exe_dir)
        
        print(f"Environment Sanitized. Path count: {len(sys.path)}")
        for p in sys.path:
            print(f"  [path] {p}")
