"""
Files only their owner may read (data, databases, backups, signing keys, configuration), whole or not at
all, and files read with a size limit.

On POSIX the mode is 0600. On Windows the mode bits do nothing and a new file takes the rights of its
folder, which outside the user's profile (e.g. D:\\ or F:\\) usually lets every signed-in user read
and change it. There the file gets a protected access list instead: the current user and SYSTEM
(backup and the operating system), nothing inherited from the folder.
"""

import logging
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional, Union

from .errors import ValidationError

log = logging.getLogger(__name__)

_sid: Optional[str] = None


def make_private(path: str) -> bool:
    """Only the current user may read or change `path`. False (with a warning) if the file system cannot say."""
    try:
        if sys.platform == "win32":
            _windows(path)
        else:
            os.chmod(path, 0o600)
        return True
    except OSError as e:
        log.warning("Could not limit %s to its owner: %s. Keep it in a folder only you can open.", path, e)
        return False


def make_private_if_exists(*paths: str) -> None:
    for path in paths:
        if os.path.exists(path):
            make_private(path)


if sys.platform == "win32":  # the Windows calls exist there only
    def _user_sid() -> str:
        """The current user's SID, e.g. S-1-5-21-...; asked once."""
        global _sid
        if _sid is None:
            import ctypes
            from ctypes import wintypes
            advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
            advapi32.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                                     ctypes.POINTER(wintypes.DWORD)]
            advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR)]
            kernel32.LocalFree.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            token = wintypes.HANDLE()
            if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x0008, ctypes.byref(token)):  # TOKEN_QUERY
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                size = wintypes.DWORD()
                advapi32.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))  # TokenUser: asks for the size
                buffer = ctypes.create_string_buffer(size.value)
                if not advapi32.GetTokenInformation(token, 1, buffer, size, ctypes.byref(size)):
                    raise ctypes.WinError(ctypes.get_last_error())
                sid = ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]  # TOKEN_USER starts with the SID pointer
                text = wintypes.LPWSTR()
                if not advapi32.ConvertSidToStringSidW(ctypes.c_void_p(sid), ctypes.byref(text)):
                    raise ctypes.WinError(ctypes.get_last_error())
                _sid = text.value or ""
                kernel32.LocalFree(ctypes.cast(text, ctypes.c_void_p))
            finally:
                kernel32.CloseHandle(token)
        return _sid


    def _windows(path: str) -> None:
        import ctypes
        from ctypes import wintypes
        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        # P: protected, so nothing is inherited from the folder. FA: full access. SY: SYSTEM.
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        advapi32.SetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p]
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        sddl = f"D:P(A;;FA;;;{_user_sid()})(A;;FA;;;SY)"
        descriptor = ctypes.c_void_p()
        if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, ctypes.byref(descriptor), None):  # SDDL_REVISION_1
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            # DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION
            if not advapi32.SetFileSecurityW(os.path.abspath(path), wintypes.DWORD(0x00000004 | 0x80000000), descriptor):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel32.LocalFree(descriptor)


def read_at_most(path: str, limit: int, what: str = "The file") -> bytes:
    """The file's content; ValidationError if it is larger than `limit` bytes."""
    with open(path, "rb") as f:
        content = f.read(limit + 1)
    if len(content) > limit:
        raise ValidationError(f"{what} is larger than {limit / 1_000_000:g} MB.")
    return content


def write_private(path: Union[str, Path], content: bytes, overwrite: bool = False, what: str = "") -> Path:
    """Writes `content` whole or not at all, readable only by its owner.

    It goes to a new temporary file in the same folder (created 0o600 on POSIX) and then takes the
    name in one step, so no half-written file is ever under it and an old file's permissive mode is
    never kept. A symbolic link at the path is never followed or replaced. Without `overwrite` an
    existing file is kept: the name is taken with a hard link, which fails if it is there. On Windows
    the temporary file gets an access list for the current user and SYSTEM (make_private) before
    anything is written. `what` names the file in errors ("a key").
    """
    path = Path(path)
    through = f"{path} is a symbolic link; {what or 'a file'} is not written through it"
    exists = f"{path} already exists" + ("" if overwrite else " (use --force to overwrite)")
    if path.is_symlink():
        raise FileExistsError(through)
    if os.path.lexists(path) and not overwrite:
        raise FileExistsError(exists)
    if path.is_dir():
        raise IsADirectoryError(f"{path} is a folder")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            make_private(tmp)   # mkstemp already does on POSIX; Windows needs an access list
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        if overwrite:
            if path.is_symlink():   # checked again just before the name changes
                raise FileExistsError(through)
            os.replace(tmp, path)   # replaces a link itself, never the file it points to
        else:
            try:
                os.link(tmp, path)  # fails if anything, a link included, has the name meanwhile
            except FileExistsError:
                raise FileExistsError(exists) from None
            except OSError:         # no hard links here (e.g. FAT): checked once more, then renamed
                if os.path.lexists(path):
                    raise FileExistsError(exists) from None
                os.replace(tmp, path)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)
    return path

