"""Read native PE version resources in the disposable Windows build tree."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import socket


def inspect(path):
    if os.name != "nt" or socket.gethostname().upper() != "MERTEGE-LAB":
        raise RuntimeError("Disposable Windows build guest only")
    path = Path(path).resolve(strict=True)
    if not path.is_relative_to(Path(r"C:\MertegeLab")):
        raise ValueError("Artifact must be inside the lab build tree")
    version = ctypes.WinDLL("version", use_last_error=True)
    version.GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    version.GetFileVersionInfoSizeW.restype = wintypes.DWORD
    version.GetFileVersionInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    version.GetFileVersionInfoW.restype = wintypes.BOOL
    version.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]
    version.VerQueryValueW.restype = wintypes.BOOL
    ignored = wintypes.DWORD()
    size = version.GetFileVersionInfoSizeW(str(path), ctypes.byref(ignored))
    result = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "versionResourcePresent": bool(size), "strings": {}}
    if not size:
        return result
    buf = ctypes.create_string_buffer(size)
    if not version.GetFileVersionInfoW(str(path), 0, size, buf):
        raise ctypes.WinError(ctypes.get_last_error())
    pointer = ctypes.c_void_p()
    length = wintypes.UINT()
    if not version.VerQueryValueW(buf, "\\", ctypes.byref(pointer), ctypes.byref(length)) or length.value < 52:
        raise RuntimeError("Missing fixed version information")
    fixed = (wintypes.DWORD * 13).from_address(pointer.value)
    if fixed[0] != 0xFEEF04BD:
        raise RuntimeError("Invalid fixed version signature")
    def quad(ms, ls):
        return f"{ms >> 16}.{ms & 65535}.{ls >> 16}.{ls & 65535}"
    result["fixed"] = {"fileVersion": quad(fixed[2], fixed[3]), "productVersion": quad(fixed[4], fixed[5]), "fileType": fixed[9]}
    if not version.VerQueryValueW(buf, r"\VarFileInfo\Translation", ctypes.byref(pointer), ctypes.byref(length)) or length.value < 4:
        raise RuntimeError("Missing version resource translation")
    translations = (ctypes.c_ushort * (length.value // 2)).from_address(pointer.value)
    for i in range(0, len(translations), 2):
        locale = f"{translations[i]:04x}{translations[i + 1]:04x}"
        fields = {}
        for key in ("CompanyName", "FileDescription", "FileVersion", "InternalName", "LegalCopyright", "OriginalFilename", "ProductName", "ProductVersion"):
            if version.VerQueryValueW(buf, f"\\StringFileInfo\\{locale}\\{key}", ctypes.byref(pointer), ctypes.byref(length)):
                fields[key] = ctypes.wstring_at(pointer.value).rstrip("\0")
        result["strings"][locale] = fields
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    print(json.dumps([inspect(path) for path in args.paths], ensure_ascii=False, indent=2))
