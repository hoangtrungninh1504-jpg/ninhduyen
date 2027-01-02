"""Giữ máy Windows không tự ngủ cho tới khi ống nhập đóng lại (app xong việc hoặc đã tắt)."""
import os, sys


def co(ngu_theo_man):
    """Điều xin Windows: đừng ngủ (ES_CONTINUOUS | ES_SYSTEM_REQUIRED). Laptop đời mới (Modern Standby) cứ tắt màn hình là ngủ luôn, nên xin giữ cả màn hình sáng (ES_DISPLAY_REQUIRED)."""
    return 0x80000001 | (0x2 if ngu_theo_man else 0)


def ngu_theo_man():
    """Máy này có kiểu ngủ Modern Standby không: byte AoAc trong SYSTEM_POWER_CAPABILITIES."""
    import ctypes
    b = ctypes.create_string_buffer(256)
    try: return bool(ctypes.windll.powrprof.GetPwrCapabilities(b)) and b.raw[20] != 0
    except (OSError, AttributeError): return False


if __name__ == '__main__':
    if os.name == 'nt':
        import ctypes
        m = ngu_theo_man(); k = ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(co(m)))      # hết hiệu lực khi tiến trình thoát
        if '--noi' in sys.argv: print('GIU', int(k != 0), 'MAN', int(m), flush=True)
    sys.stdin.buffer.read()
