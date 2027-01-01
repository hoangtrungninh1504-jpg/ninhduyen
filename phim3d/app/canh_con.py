"""Windows: gom tiến trình con của app vào một nhóm (job). Nhóm đóng khi tiến trình này thoát, và Windows dừng hết cả nhóm, kể cả cháu chắt.

App gửi số tiến trình qua ống nhập, mỗi dòng một số. App tắt kiểu gì thì ống cũng đóng, tiến trình này thoát theo.
"""
import ctypes, sys
from ctypes import wintypes as w

k, n = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('ntdll')
k.CreateJobObjectW.restype = k.OpenProcess.restype = w.HANDLE
k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
k.CloseHandle.argtypes = [w.HANDLE]
n.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p]


class CoBan(ctypes.Structure):
    _fields_ = [('gio', ctypes.c_int64*2), ('co', w.DWORD), ('nho', ctypes.c_size_t), ('lon', ctypes.c_size_t), ('so', w.DWORD),
                ('nhan', ctypes.c_size_t), ('uu_tien', w.DWORD), ('lich', w.DWORD)]


class MoRong(ctypes.Structure):
    _fields_ = [('co_ban', CoBan), ('io', ctypes.c_uint64*6), ('bo_nho', ctypes.c_size_t*4)]


class TienTrinh(ctypes.Structure):
    _fields_ = [('ma', ctypes.c_ssize_t), ('peb', ctypes.c_void_p), ('nhan', ctypes.c_size_t), ('uu_tien', ctypes.c_ssize_t),
                ('so', ctypes.c_size_t), ('cha', ctypes.c_size_t)]


def main(app):
    nhom, gh = k.CreateJobObjectW(None, None), MoRong()
    gh.co_ban.co = 0x2000 | 0x800                         # KILL_ON_JOB_CLOSE | BREAKAWAY_OK: chương trình nào chủ động xin tách thì không bị lỗi
    if not nhom or not k.SetInformationJobObject(nhom, 9, ctypes.byref(gh), ctypes.sizeof(gh)):
        raise ctypes.WinError(ctypes.get_last_error())
    print('SAN_SANG', flush=True)
    for d in sys.stdin:
        if not d.strip().isdigit(): continue
        h = k.OpenProcess(0x1000 | 0x0100 | 0x0001, False, int(d))      # xem thông tin, đặt vào nhóm, dừng
        if not h: continue                                # đã thoát
        t = TienTrinh()
        # Số tiến trình được dùng lại: chỉ nhận đúng con của app, kẻo gom nhầm chương trình của người dùng.
        if n.NtQueryInformationProcess(h, 0, ctypes.byref(t), ctypes.sizeof(t), None) == 0 and t.cha == app and not k.AssignProcessToJobObject(nhom, h):
            print('KHONG_GOM', d.strip(), ctypes.get_last_error(), flush=True)
        k.CloseHandle(h)


if __name__ == '__main__':
    main(int(sys.argv[1]))
