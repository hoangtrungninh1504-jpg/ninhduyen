"""Tự thoát khi app (tiến trình có số NTV_CHA) đã tắt, để không còn Blender chạy ngầm.

Blender giữ khóa Python suốt lúc vẽ nên luồng Python không chạy được; phải nhờ thẳng hệ điều hành.
"""
import os, sys


def theo():
    try:
        cha = int(os.environ.get('NTV_CHA') or 0)
    except ValueError:
        return
    if cha <= 0:                                          # chạy tay, không có app
        return
    try:
        if os.name == 'nt':
            _windows(cha)
        elif sys.platform == 'linux':
            _linux(cha)
    except (OSError, AttributeError) as e:                # không canh được thì vẫn vẽ như thường
        print('Không theo dõi được app:', e, file=sys.stderr)


def _linux(cha):
    import ctypes, signal
    if os.getppid() == cha:
        ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGKILL, 0, 0, 0)    # PR_SET_PDEATHSIG
    try:
        os.kill(cha, 0)                                   # app tắt ngay trước dòng trên
    except ProcessLookupError:
        os._exit(1)


def _windows(cha):
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype = k.GetCurrentProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.RegisterWaitForSingleObject.argtypes = [ctypes.POINTER(w.HANDLE), w.HANDLE, ctypes.c_void_p, ctypes.c_void_p, w.ULONG, w.ULONG]
    app = k.OpenProcess(0x00100000, False, cha)           # SYNCHRONIZE
    if not app:
        if ctypes.get_last_error() == 87:                 # không còn tiến trình này
            os._exit(1)
        return
    # Khi app thoát, Windows gọi thẳng TerminateProcess(tiến trình này, 0) từ luồng riêng của nó.
    k.RegisterWaitForSingleObject(ctypes.byref(w.HANDLE()), app, ctypes.cast(k.TerminateProcess, ctypes.c_void_p), k.GetCurrentProcess(), 0xFFFFFFFF, 0x8)
