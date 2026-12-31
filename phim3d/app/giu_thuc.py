"""Giữ máy Windows không tự ngủ cho tới khi ống nhập đóng lại (app xong việc hoặc đã tắt)."""
import os, sys

if os.name == 'nt':
    import ctypes
    ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000001))   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED, hết hiệu lực khi tiến trình thoát
sys.stdin.buffer.read()
