"""Windows' own file window, in a process of its own: pick.py open|many|save TITLE PATTERNS [NAME]

Prints a "PATH <file>" line for each file, "NONE" when the person closes it, or "ERROR <number>". It belongs
to an invisible window that stays above the others, and not to the browser's: that would stop the browser.
"""
import ctypes
import sys
from ctypes import wintypes as w


class OpenFileName(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("owner", w.HWND), ("instance", w.HINSTANCE), ("filter", w.LPCWSTR),
                ("custom", w.LPWSTR), ("custom_max", w.DWORD), ("filter_index", w.DWORD), ("file", w.LPWSTR),
                ("file_max", w.DWORD), ("name", w.LPWSTR), ("name_max", w.DWORD), ("folder", w.LPCWSTR),
                ("title", w.LPCWSTR), ("flags", w.DWORD), ("name_at", w.WORD), ("ext_at", w.WORD),
                ("ext", w.LPCWSTR), ("data", w.LPARAM), ("hook", ctypes.c_void_p), ("template", w.LPCWSTR),
                ("reserved", ctypes.c_void_p), ("reserved2", w.DWORD), ("flags2", w.DWORD)]


def main():
    do, title, patterns = sys.argv[1:4]
    name = sys.argv[4] if len(sys.argv) > 4 else ""
    sys.stdout.reconfigure(encoding="utf-8")
    user, dialogs = ctypes.WinDLL("user32"), ctypes.WinDLL("comdlg32")
    user.SetProcessDPIAware()
    user.CreateWindowExW.restype = w.HWND
    user.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
    user.SetForegroundWindow.argtypes = [w.HWND]
    middle = user.GetSystemMetrics(0) // 2, user.GetSystemMetrics(1) // 2
    # topmost, not in the taskbar; a popup without a size in the middle of the screen
    owner = user.CreateWindowExW(0x8 | 0x80, "STATIC", title, 0x80000000 | 0x10000000, *middle, 0, 0, None, None, None, None)
    user.SetForegroundWindow(owner)
    ctypes.WinDLL("ole32").CoInitializeEx(None, 2)
    text = f"{title}\0{patterns.replace(' ', ';')}\0" + ("" if do == "save" else "*.*\0*.*\0") + "\0"
    kinds = ctypes.create_unicode_buffer(text, len(text) + 1)
    path = ctypes.create_unicode_buffer(name, 65536)
    o = OpenFileName(size=ctypes.sizeof(OpenFileName), filter=ctypes.cast(kinds, w.LPCWSTR), filter_index=1,
                     file=ctypes.cast(path, w.LPWSTR), file_max=65536, title=title, owner=owner)
    # explorer style, no change of folder, no "read only" box, the path must exist
    o.flags = 0x80000 | 0x8 | 0x4 | 0x800 | (0x2 if do == "save" else 0x1000) | (0x200 if do == "many" else 0)
    call = dialogs.GetSaveFileNameW if do == "save" else dialogs.GetOpenFileNameW
    call.argtypes = [ctypes.POINTER(OpenFileName)]
    if call(ctypes.byref(o)):
        # several files: the folder, then their names, each ended by a zero
        first, *names = path[:].split("\0\0")[0].split("\0")
        for one in [f"{first.rstrip(chr(92))}\\{x}" for x in names] or [first]:
            print("PATH " + one)
    else:
        code = dialogs.CommDlgExtendedError()
        print(f"ERROR {code:#x}" if code else "NONE")


main()
