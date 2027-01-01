"""Liệt kê card đồ họa của máy, in một dòng JSON: [{ten, hang, thiet_bi, con, bo_nho, luid, phan_mem}]. Chỉ dùng thư viện có sẵn của Python.

Windows hỏi thẳng DXGI, cùng nơi trình duyệt hỏi, nên số LUID và tên khớp với cái trình duyệt thấy. Linux đọc /sys.
"""
import ctypes, glob, json, os, re, subprocess, sys


def windows():
    from ctypes import wintypes as w
    class GUID(ctypes.Structure): _fields_ = [('a', w.DWORD), ('b', w.WORD), ('c', w.WORD), ('d', ctypes.c_ubyte * 8)]
    class DESC1(ctypes.Structure):
        _fields_ = [('ten', w.WCHAR * 128), ('hang', w.UINT), ('thiet_bi', w.UINT), ('con', w.UINT), ('ban', w.UINT), ('nho', ctypes.c_size_t), ('nho_he', ctypes.c_size_t), ('nho_chung', ctypes.c_size_t), ('thap', w.DWORD), ('cao', w.LONG), ('co', w.UINT)]
    iid = GUID(0x770aae78, 0xf26f, 0x4dba, (ctypes.c_ubyte * 8)(0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87))      # IDXGIFactory1
    def goi(o, so, *kieu):                                  # hàm thứ `so` trong bảng của đối tượng COM
        bang = ctypes.cast(o, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *kieu)(bang[so])
    f = ctypes.c_void_p(); tao = ctypes.WinDLL('dxgi').CreateDXGIFactory1; tao.restype = ctypes.c_long; tao.argtypes = [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    if tao(ctypes.byref(iid), ctypes.byref(f)) < 0: return []
    ra = []
    for i in range(16):
        a = ctypes.c_void_p()
        if goi(f, 12, w.UINT, ctypes.POINTER(ctypes.c_void_p))(f, i, ctypes.byref(a)) < 0: break                     # EnumAdapters1
        d = DESC1()
        if goi(a, 10, ctypes.POINTER(DESC1))(a, ctypes.byref(d)) >= 0:                                               # GetDesc1
            ra.append(dict(ten=d.ten.strip(), hang=d.hang, thiet_bi=d.thiet_bi, con=d.con, bo_nho=d.nho, luid=[d.cao, d.thap], phan_mem=bool(d.co & 2) or d.hang == 0x1414))
        goi(a, 2)(a)
    goi(f, 2)(f)
    return ra


def linux():
    doc = lambda f: open(f, encoding='ascii', errors='ignore').read().strip()
    try: ten = {m[1]: m[2] for m in re.finditer(r'^(\S+) "[^"]*" "([^"]*" "[^"]*)"', subprocess.run(['lspci', '-Dmm'], capture_output=True, text=True, timeout=10).stdout, re.M)}
    except (OSError, subprocess.SubprocessError): ten = {}
    ra = []
    for d in sorted(glob.glob('/sys/bus/pci/devices/*')):
        try:
            if not doc(d + '/class').startswith('0x03'): continue
            h, t = int(doc(d + '/vendor'), 16), int(doc(d + '/device'), 16)
        except (OSError, ValueError): continue
        if h not in (0x10de, 0x1002, 0x8086): continue      # card ảo của máy chủ không vẽ được
        try: nho = int(doc(d + '/mem_info_vram_total'))
        except (OSError, ValueError): nho = 0
        k = os.path.basename(d); s = ten.get(k, '').split('" "')[-1]; m = re.search(r'\[([^\]]+)\]', s)
        ra.append(dict(ten=(m[1] if m else s) or 'Card ' + {0x10de: 'NVIDIA', 0x1002: 'AMD', 0x8086: 'Intel'}[h], hang=h, thiet_bi=t, con=0, bo_nho=nho, pci=k, phan_mem=False))
    return ra


if __name__ == '__main__':
    print('@@CARD ' + json.dumps(windows() if sys.platform == 'win32' else linux() if sys.platform == 'linux' else []))
