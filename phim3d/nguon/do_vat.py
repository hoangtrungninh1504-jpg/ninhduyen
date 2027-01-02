"""Đồ vật và hình ảnh người dùng đem vào kho tài nguyên.

LỆNH CHO APP (in các dòng @@NTV {json}: {"buoc": "..."} khi tiến triển, {"loi": "..."} khi hỏng, mã thoát 3):
  python do_vat.py nhap <tệp glb|gltf|obj|fbx|stl|ply> <thư mục ra>   -> luoi.npz, anh.png, thong_tin.json
  python do_vat.py anh  <thư mục món>                                 -> chụp lại anh.png theo "chinh" trong tn.json
  python do_vat.py kiem <thư mục món>                                 -> kiểm luoi.npz lấy từ tệp chia sẻ
thong_tin.json: {"goc": [ngang, dài, cao] mét, "tam_giac": n, "tam_giac_goc": n, "nhac": "câu cho người dùng"}
Tệp đi kèm (ảnh, .mtl, .bin) chỉ được đọc khi nằm trong chính thư mục của tệp 3D; app để mỗi lần nhập một thư mục riêng.

CHỈNH ("chinh" trong tn.json): {"co": 1.0, "xoay": độ quanh trục đứng, "lat": [x, y] mỗi số 0, 90, 180, 270, "mau": "#rrggbb" hoặc null}.
Lật quanh trục X, rồi trục Y, rồi xoay trục đứng; xong vật tự đứng lại trên mặt đất. luoi.npz không bao giờ bị sửa.

TRONG PHIM: tai_nguyen.json cạnh canh.py: {"dv_xxxxxx": {"nhom": "do_vat", "ten": "Ghế", "tep": "dv_xxxxxx.npz", "chinh": {...}},
"ha_xxxxxx": {"nhom": "hinh_anh", "ten": "Biển", "tep": "ha_xxxxxx.png"}}. "tep" nằm ngay trong thư mục phim.

luoi.npz: dinh (n,3) f4 mét, Z lên, mặt trước nhìn về -Y, đáy ở z=0; mat (m,3) i4; mau (3m,3) u1 màu sRGB theo góc;
vl_mat (m) u1 và vl (k,4) f4: nhám, kim loại, phát sáng, kính.
"""
import json, math, os, re, struct, sys, zlib
import numpy as np

GOC_NGUON = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC_NGUON)
NGAN_SACH = 24000          # tam giác nhiều nhất của một món sau khi nhập
TEP_NANG = 300 << 20       # byte
TG_NHIEU = 6_000_000       # tam giác nhiều nhất của tệp gốc
DIEM_ANH = 80_000_000      # điểm ảnh nhiều nhất của một ảnh
DIEM_TONG = 400_000_000    # của mọi ảnh trong một tệp
MA = re.compile(r'(dv|ha)_[a-z0-9]{6}')
DUOI_3D = ('glb', 'gltf', 'obj', 'fbx', 'stl', 'ply')


class LoiNhap(Exception):
    """Lỗi có lời giải thích sẵn cho người dùng."""


def bao(**k): print('@@NTV ' + json.dumps(k, ensure_ascii=False), flush=True)


# ───────────────────────── kiểm và làm sạch tệp trước khi Blender đọc ─────────────────────────
# Mọi lối trỏ ra tệp khác hay ra mạng bị gỡ ở đây; phần còn lại nằm trọn trong một thư mục tạm riêng.
TRANG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR42mP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC'
HONG = 'Tệp bị hỏng hoặc bị cụt. Hãy tải lại tệp gốc rồi thử lại.'


def co_anh(b):
    """(rộng, cao) đọc từ phần đầu ảnh, không giải nén; None nếu không nhận ra."""
    try:
        if b[:8] == b'\x89PNG\r\n\x1a\n': return struct.unpack('>II', b[16:24])
        if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
            if b[12:16] == b'VP8X': return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
            if b[12:16] == b'VP8L': v = int.from_bytes(b[21:25], 'little'); return (v & 16383) + 1, (v >> 14 & 16383) + 1
            return struct.unpack('<HH', b[26:30])
        if b[:2] == b'\xff\xd8':
            i = 2
            while i + 9 < len(b):
                if b[i] != 255: i += 1; continue
                m = b[i + 1]
                if m == 255 or m == 1 or 0xd0 <= m <= 0xd8: i += 1 if m == 255 else 2; continue
                if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc): h, w = struct.unpack('>HH', b[i + 5:i + 9]); return w, h
                i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
        if b[:2] == b'BM': w, h = struct.unpack('<ii', b[18:26]); return abs(w), abs(h)
        if b[12:16] and b[2:3] in (b'\2', b'\n') and b[1:2] == b'\0': return struct.unpack('<HH', b[12:16])      # TGA
    except struct.error: pass


def bo_dem_anh():
    """Hàm kiểm ảnh cho một lần nhập: từng ảnh không quá lớn, và cả tệp cộng lại cũng không quá lớn."""
    con = [DIEM_TONG]
    def lanh(b):
        c = co_anh(b)
        if c is None or not 0 < c[0] * c[1] <= min(DIEM_ANH, con[0]): return False
        con[0] -= c[0] * c[1]; return True
    return lanh


def _uri(u):
    """Dữ liệu nằm ngay trong tệp (data:...;base64,) -> bytes; trỏ ra ngoài -> None."""
    import base64, binascii
    if not isinstance(u, str) or not u.startswith('data:'): return None
    d, _, x = u.partition(',')
    if not d.endswith(';base64'): return None
    try: return base64.b64decode(x)
    except (binascii.Error, ValueError): return None


def _kem(goc, ten):
    """Đọc tệp đi kèm nằm trong thư mục goc; đường dẫn tuyệt đối, có .., liên kết hay địa chỉ mạng thì coi như không có."""
    from urllib.parse import unquote
    if not goc or not isinstance(ten, str) or not ten or len(ten) > 400: return None
    for t in (ten, unquote(ten)):
        t = t.replace('\\', '/')
        if re.match(r'[A-Za-z][\w+.-]*:|/', t) or '..' in t.split('/') or '\0' in t: continue
        f = os.path.join(goc, *t.split('/')); g = os.path.realpath(goc)
        try:
            if os.path.isfile(f) and os.path.realpath(f).startswith(g + os.sep) and os.path.getsize(f) <= TEP_NANG:
                with open(f, 'rb') as q: return q.read()
        except OSError: pass
    return None


def _sach_gltf(d, nhac, goc):
    """.glb hoặc .gltf -> (đuôi, bytes) chỉ còn hình, vật liệu, ảnh nằm trong tệp."""
    import base64
    nhi = b''
    if d[:4] == b'glTF':
        if len(d) < 20: raise LoiNhap(HONG)
        _, ban, dai = struct.unpack('<4sII', d[:12])
        if ban != 2: raise LoiNhap('Tệp glb này thuộc đời quá cũ. Hãy xuất lại dạng glTF 2.0.')
        if dai > len(d): raise LoiNhap(HONG)
        i, js = 12, None
        while i + 8 <= dai:
            n, k = struct.unpack('<I4s', d[i:i + 8]); x = d[i + 8:i + 8 + n]
            if len(x) < n: raise LoiNhap(HONG)
            if k == b'JSON' and js is None: js = x
            elif k == b'BIN\0' and not nhi: nhi = x
            i += 8 + n + (-n % 4)
    else: js = d
    try: J = json.loads(js.decode('utf-8-sig'), parse_constant=lambda _: 0)
    except (AttributeError, ValueError, RecursionError): raise LoiNhap(HONG) from None
    ds = lambda k: [x for x in J.get(k) or () if isinstance(x, dict)] if isinstance(J.get(k) or [], list) else []
    if not isinstance(J, dict) or not str((J.get('asset') or {}).get('version', '')).startswith('2'): raise LoiNhap('Tệp glTF này không đúng chuẩn 2.0. Hãy xuất lại dạng .glb.')
    if set(J.get('extensionsRequired') or ()) & {'KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_meshopt_compression'}: raise LoiNhap('Tệp này dùng kiểu nén app chưa đọc được. Hãy xuất lại .glb và tắt mục nén (Draco, Meshopt).')
    # Mỗi tệp đi kèm chỉ đọc một lần, mọi khối dữ liệu gom thành một: khai lặp lại bao nhiêu lần cũng không tốn thêm bộ nhớ.
    khoi, dau, B, dem, anh_lanh = bytearray(), {}, [], {}, bo_dem_anh()
    def kem(u):
        if u not in dem:
            dem[u] = _kem(goc, u)
            if sum(len(x) for x in dem.values() if x) > TEP_NANG: raise LoiNhap(NANG_KEM)
        return dem[u]
    for i, b in enumerate(ds('buffers')):
        u = b.get('uri'); k = u if isinstance(u, str) else None
        if k not in dau or k is None:
            x = nhi if 'uri' not in b and i == 0 else _uri(u)
            if x is None and k: x = kem(k)
            if x is None: raise LoiNhap('Tệp .gltf này để phần hình ở một tệp khác. Hãy nén cả thư mục của nó thành .zip rồi thêm tệp đó, hoặc xuất lại dạng .glb.')
            if len(khoi) + len(x) > TEP_NANG: raise LoiNhap(NANG_KEM)
            dau[k] = len(khoi), len(x); khoi += x; khoi += bytes(-len(khoi) % 4)
        if dau[k][1] < int(b.get('byteLength') or 0): raise LoiNhap(HONG)
        B.append(dau[k])
    dem.clear(); V = ds('bufferViews')
    for v in V:
        q, a, n = (v.get(k) or 0 for k in ('buffer', 'byteOffset', 'byteLength'))
        if not all(isinstance(x, int) and x >= 0 for x in (q, a, n)) or q >= len(B) or a + n > B[q][1] + 3: raise LoiNhap(HONG)
        v.update(buffer=0, byteOffset=B[q][0] + a); v.pop('extensions', None)
    CO = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}; SO = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT2=4, MAT3=9, MAT4=16); A = ds('accessors')
    for a in A:
        n, v = a.get('count'), a.get('bufferView')
        if not isinstance(n, int) or not 0 <= n <= 3 * TG_NHIEU or a.get('componentType') not in CO or a.get('type') not in SO: raise LoiNhap(HONG)
        if v is not None:
            if not isinstance(v, int) or not 0 <= v < len(V): raise LoiNhap(HONG)
            e = CO[a['componentType']] * SO[a['type']]
            if n and (a.get('byteOffset') or 0) + (n - 1) * (V[v].get('byteStride') or e) + e > V[v].get('byteLength', 0) + 3: raise LoiNhap(HONG)
    # đếm tam giác kể cả một lưới đặt nhiều lần, và chặn cây nút vòng tròn
    def tg(m):
        t = 0
        for p in m.get('primitives') or ():
            k = p.get('indices', (p.get('attributes') or {}).get('POSITION')); t += A[k]['count'] // 3 if isinstance(k, int) and 0 <= k < len(A) else 0
        return t
    N, M = ds('nodes'), [tg(m) for m in ds('meshes')]; cha = {}
    for i, n in enumerate(N):
        for c in n.get('children') or ():
            if not isinstance(c, int) or not 0 <= c < len(N) or c in cha or c == i: raise LoiNhap(HONG)
            cha[c] = i
    sau = {}
    for i in range(len(N)):
        q, j = [], i
        while j in cha and j not in sau and len(q) <= 400: q.append(j); j = cha[j]
        k = sau.get(j, 0)
        if k + len(q) > 400: raise LoiNhap(HONG)
        sau[j] = k
        for x in reversed(q): k += 1; sau[x] = k
    tong = sum(M[n['mesh']] for n in N if isinstance(n.get('mesh'), int) and 0 <= n['mesh'] < len(M))
    if tong > TG_NHIEU or len(N) > 60000: raise LoiNhap(QUA_NANG)
    mat, da_co, thay, A = 0, {}, [], ds('images')
    for i, a in enumerate(A):       # ảnh trùng nhau thì dùng chung một bản
        v, u = a.get('bufferView'), a.get('uri'); trong = isinstance(v, int) and 0 <= v < len(V); k = (V[v]['byteOffset'], V[v].get('byteLength', 0)) if trong else u if isinstance(u, str) else None
        if k in da_co: thay.append(da_co[k]); a.clear(); a.update(uri=TRANG, name='anh'); continue
        da_co[k] = i; thay.append(i); x = bytes(khoi[k[0]:k[0] + k[1]]) if trong else _uri(u); ngoai = x is None and k is not None
        if ngoai: x = kem(u)
        if x is None or not anh_lanh(x): a.clear(); a['uri'] = TRANG; mat += 1
        elif not trong:             # ảnh ở tệp khác hoặc ghi dạng chữ: chuyển vào khối chung
            a.clear(); a.update(bufferView=len(V), mimeType=f"image/{'jpeg' if x[:2] == b'\xff\xd8' else 'webp' if x[8:12] == b'WEBP' else 'png'}"); V.append(dict(buffer=0, byteOffset=len(khoi), byteLength=len(x))); khoi += x; khoi += bytes(-len(khoi) % 4)
        a['name'] = 'anh'
    if A: J['bufferViews'] = V
    for x in ds('textures'):
        for o in (x, *(e for e in (x.get('extensions') or {}).values() if isinstance(e, dict))) if isinstance(x.get('extensions') or {}, dict) else (x,):
            if isinstance(o.get('source'), int) and 0 <= o['source'] < len(thay): o['source'] = thay[o['source']]
    if mat: nhac.append('Vài ảnh bề mặt nằm ngoài tệp hoặc quá lớn nên không lấy được. Muốn đủ màu, hãy xuất lại dạng .glb có kèm ảnh.')
    for k in ('animations', 'cameras'): J.pop(k, None)
    for n in N: n.pop('camera', None)
    xet = [J]
    while xet:
        x = xet.pop()
        if isinstance(x, dict): x.pop('extras', None); xet += [v for v in x.values() if isinstance(v, (dict, list))]
        else: xet += [v for v in x if isinstance(v, (dict, list))]
    if not khoi: J.pop('buffers', None); return 'gltf', json.dumps(J).encode()
    J['buffers'] = [dict(byteLength=len(khoi))]; js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
    return 'glb', b''.join((struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(khoi), len(js), 0x4E4F534A), js, struct.pack('<II', len(khoi), 0x004E4942), khoi))


NANG_KEM = f'Các tệp đi kèm cộng lại nặng hơn {TEP_NANG >> 20} MB. Hãy dùng bản nhẹ hơn.'
QUA_NANG = f'Mô hình có quá nhiều chi tiết (hơn {TG_NHIEU // 1_000_000} triệu mặt). Hãy dùng bản nhẹ hơn.'


def _khong_duong_dan(b):
    """Chuỗi trong tệp FBX: bỏ dấu của đường dẫn, giữ nguyên độ dài, nên không còn trỏ được tới đâu."""
    b = b.replace(b'/', b'_').replace(b'\\', b'_'); return b[:1] + b'_' + b[2:] if re.match(rb'[A-Za-z]:(?!:)', b) else b


def _sach_fbx(d, nhac, goc):
    kem, co_ten, anh_lanh = {}, [], bo_dem_anh()
    def ten_anh(x):      # ảnh nằm trong thư mục đi kèm: chép sang thư mục tạm dưới đúng tên đã gỡ đường dẫn
        co_ten.append(1); t, m = x.decode('utf-8', 'replace'), _khong_duong_dan(x).decode('utf-8', 'replace')
        if not goc or len(m) > 180 or not re.fullmatch(r'[\w .()+-]+\.\w{2,5}', m): return
        cuoi = re.split(r'[\\/]', t)[-1]; b = next((b for b in (_kem(goc, q) for q in (t, cuoi, 'textures/' + cuoi, 'Textures/' + cuoi, '../textures/' + cuoi)) if b is not None), None)
        if b is not None and m not in kem and anh_lanh(b): kem[m] = b
    if not d.startswith(b'Kaydara FBX Binary'):
        if b'FBXHeaderExtension' not in d[:20000] and b'; FBX' not in d[:200]: raise LoiNhap(HONG)
        for x in re.findall(rb'(?m)^\s*(?:Relative)?File[nN]ame:\s*"([^"\r\n]+)"', d): ten_anh(x)
        if co_ten and not kem and not re.search(rb'Content: ,?\s*"[A-Za-z0-9+/]{40}', d): nhac.append(ANH_NGOAI)
        return re.sub(rb'(?m)^(?!\s*(?:Content:|"[A-Za-z0-9+/=]{60,}"|,)).*$', lambda m: re.sub(rb'"[^"\r\n]*"', lambda q: _khong_duong_dan(q[0]), m[0]) if b'"' in m[0] else m[0], d), kem
    ban, = struct.unpack('<I', d[23:27]) if len(d) > 27 else (0,)
    if ban < 7000: raise LoiNhap('Tệp FBX này thuộc đời quá cũ. Hãy xuất lại dạng .glb hoặc FBX mới hơn.')
    dai = 25 if ban >= 7500 else 13; ra = bytearray(d); tong = [0, False]; CO = dict(Y=2, C=1, B=1, I=4, F=4, D=8, L=8)
    def nut(i, het, sau):
        while i < het:
            if i + dai > len(d): raise LoiNhap(HONG)
            cuoi, so, _, nt = struct.unpack('<QQQB' if dai == 25 else '<IIIB', d[i:i + dai])
            if cuoi == 0: return
            ten = d[i + dai:i + dai + nt]; j = i + dai + nt
            if not j <= cuoi <= het or sau > 60: raise LoiNhap(HONG)
            for _ in range(so):
                k = chr(d[j]) if j < cuoi else ''; j += 1
                if k in CO: j += CO[k]
                elif k in 'SR' and k:
                    n, = struct.unpack('<I', d[j:j + 4]); x = d[j + 4:j + 4 + n]
                    if len(x) < n: raise LoiNhap(HONG)
                    if k == 'S':
                        ra[j + 4:j + 4 + n] = _khong_duong_dan(x)
                        if n and ten in (b'RelativeFilename', b'Filename', b'FileName'): ten_anh(x)
                    elif ten == b'Content' and n:
                        tong[1] = True
                        if not anh_lanh(x): ra[j + 4:j + 4 + min(n, 64)] = bytes(min(n, 64))
                    j += 4 + n
                elif k in 'fdlibc' and k:
                    n, ma, nen = struct.unpack('<III', d[j:j + 12]); e = dict(f=4, d=8, l=8, i=4, b=1, c=1)[k]; tong[0] += n * e
                    if tong[0] > 1 << 30 or n > 20 * TG_NHIEU: raise LoiNhap(QUA_NANG)
                    if (n * e if ma == 0 else nen) + j + 12 > cuoi: raise LoiNhap(HONG)
                    if ma:                    # nén phồng quá cỡ đã khai là tệp xấu
                        try: q = zlib.decompressobj(); x = q.decompress(d[j + 12:j + 12 + nen], n * e + 1)
                        except zlib.error: raise LoiNhap(HONG) from None
                        if len(x) != n * e: raise LoiNhap(HONG)
                    j += 12 + (n * e if ma == 0 else nen)
                else: raise LoiNhap(HONG)
            if j > cuoi: raise LoiNhap(HONG)
            if j < cuoi: nut(j, cuoi, sau + 1)
            i = cuoi
    try: nut(27, len(d), 0)
    except (struct.error, IndexError): raise LoiNhap(HONG) from None
    if co_ten and not tong[1] and not kem: nhac.append(ANH_NGOAI)
    return bytes(ra), kem


ANH_NGOAI = 'Ảnh bề mặt không nằm trong tệp nên không lấy được màu. Muốn đủ màu, hãy xuất lại dạng .glb có kèm ảnh, hoặc tự chọn màu.'


def _sach_obj(d, nhac, goc):
    if b'\0' in d[:4096]: raise LoiNhap(HONG)
    tho = d
    d = re.sub(rb'\\[ \t]*\r?\n', b' ', d)
    d = re.sub(rb'(?m)^(?![ \t]*(?:v|vn|vt|f|o|g|s|usemtl)[ \t])[^\n]*\n?', b'', d)      # chỉ giữ hình; mtllib, call, csh... bỏ hết
    n = len(re.findall(rb'(?m)^[ \t]*f[ \t]', d))
    if not n: raise LoiNhap('Tệp không có mặt nào để vẽ.')
    if n > TG_NHIEU: raise LoiNhap(QUA_NANG)
    kem, ml = _mtl(tho, goc); return ((b'mtllib vat.mtl\n' if ml else b'') + d), dict(kem, **({'vat.mtl': ml} if ml else {}))


def _mtl(tho, goc):
    """Gom các .mtl đi kèm thành một, chỉ giữ màu và ảnh màu gốc; ảnh đổi tên trung tính."""
    ra, kem, anh_lanh = [], {}, bo_dem_anh()
    for t in dict.fromkeys(re.findall(rb'(?m)^[ \t]*mtllib[ \t]+(.+?)[ \t\r]*$', tho)):
        b = _kem(goc, t.decode('utf-8', 'replace'))
        for l in (b or b'')[:4 << 20].splitlines():
            l = l.strip()
            if re.match(rb'(?i)(newmtl|Kd|Ks|Ke|Ns|d|Tr|illum|Pr|Pm)[ \t]', l): ra.append(l)
            elif m := re.match(rb'(?i)(map_Kd|map_d)[ \t]+(.*)$', l):
                o = b''; q = m[2]
                while k := re.match(rb'-(?:s|o|t)(?:[ \t]+-?[\d.eE+-]+){1,3}[ \t]+|-\w+[ \t]+\S+[ \t]+', q): o += k[0] if k[0][1:2] in b'so' else b''; q = q[k.end():]
                x = _kem(goc, q.decode('utf-8', 'replace').strip())
                if x is None: continue
                f = f"anh_{zlib.crc32(x):08x}.{_duoi_anh(x)}"
                if f in kem or anh_lanh(x): kem[f] = x; ra.append(m[1] + b' ' + o + f.encode())
    return kem, b'\n'.join(ra) + b'\n' if ra else None


def _duoi_anh(x): return 'jpg' if x[:2] == b'\xff\xd8' else 'webp' if x[8:12] == b'WEBP' else 'bmp' if x[:2] == b'BM' else 'png' if x[:4] == b'\x89PNG' else 'tga'


def _sach_stl(d, nhac):
    n = struct.unpack('<I', d[80:84])[0] if len(d) >= 84 else 0
    if len(d) >= 84 and 84 + 50 * n == len(d): pass
    elif re.match(rb'\s*solid', d) and b'facet' in d[:4000]:
        n = d.count(b'endfacet')
        if b'endsolid' not in d[-400:]: raise LoiNhap(HONG)
    elif len(d) >= 84 and 0 < n < 1 << 28 and 84 + 50 * n < len(d): d = d[:84 + 50 * n]      # thừa đuôi: vài phần mềm ghi thêm ghi chú
    else: raise LoiNhap(HONG)
    if not n: raise LoiNhap('Tệp không có mặt nào để vẽ.')
    if n > TG_NHIEU: raise LoiNhap(QUA_NANG)
    return d


def _sach_ply(d, nhac):
    i = d.find(b'end_header'); dau = d[:max(i, 0)]
    if not d.startswith(b'ply') or i < 0 or i > 65536: raise LoiNhap(HONG)
    CO = dict(char=1, uchar=1, int8=1, uint8=1, short=2, ushort=2, int16=2, uint16=2, int=4, uint=4, int32=4, uint32=4, float=4, float32=4, double=8, float64=8)
    chu = b'format ascii' in dau; it, so = 0, {}; ten = None
    for l in dau.decode('latin1').splitlines():
        t = l.split()
        if t[:1] == ['element'] and len(t) == 3 and t[2].isdigit(): ten = t[1]; so[ten] = [int(t[2]), 0]
        elif t[:1] == ['property'] and ten:
            if t[1] not in CO and t[1] != 'list' or t[1] == 'list' and (len(t) < 5 or t[2] not in CO or t[3] not in CO): raise LoiNhap(HONG)
            so[ten][1] += 2 if chu else CO[t[2]] + 3 * CO[t[3]] * (ten == 'face') if t[1] == 'list' else CO[t[1]]
    if sum(n * k for n, k in so.values()) > len(d): raise LoiNhap(HONG)
    if not so.get('face', [0])[0]: raise LoiNhap('Tệp chỉ có các điểm rời, không có mặt nào để vẽ.')
    if so['face'][0] > TG_NHIEU: raise LoiNhap(QUA_NANG)
    return d


def lam_sach(tep):
    """Đọc tệp của người dùng -> (đuôi, bytes an toàn, {tên tệp kèm: bytes}, lời nhắc). Nhận loại theo nội dung, không tin đuôi tệp."""
    if not os.path.isfile(tep): raise LoiNhap('Không tìm thấy tệp.')
    n = os.path.getsize(tep)
    if n > TEP_NANG: raise LoiNhap(f'Tệp nặng hơn {TEP_NANG >> 20} MB. Hãy dùng bản nhẹ hơn.')
    if n < 20: raise LoiNhap(HONG)
    with open(tep, 'rb') as f: d = f.read()
    nhac, duoi, goc = [], tep.rsplit('.', 1)[-1].lower(), os.path.dirname(os.path.abspath(tep))
    if d[:4] == b'glTF' or duoi == 'glb' or d[:400].lstrip(b'\xef\xbb\xbf \r\n\t')[:1] == b'{':
        if d[:4] != b'glTF' and duoi == 'glb': raise LoiNhap(HONG)
        return *_sach_gltf(d, nhac, goc), {}, nhac
    if d.startswith(b'Kaydara FBX Binary') or duoi == 'fbx': return 'fbx', *_sach_fbx(d, nhac, goc), nhac
    if d.startswith(b'ply'): return 'ply', _sach_ply(d, nhac), {}, nhac
    if duoi == 'obj': return 'obj', *_sach_obj(d, nhac, goc), nhac
    if duoi == 'stl': return 'stl', _sach_stl(d, nhac), {}, nhac
    if duoi in DUOI_3D: raise LoiNhap(HONG)
    raise LoiNhap('App đọc được các tệp 3D: glb, gltf, obj, fbx, stl, ply.')


# ───────────────────────── Blender đọc, rút thành tam giác rời kèm màu ─────────────────────────
def _khoa_lai():
    """Tiến trình đọc tệp lạ: Python không được mở mạng hay chạy chương trình khác."""
    cam = {'socket.connect', 'socket.getaddrinfo', 'socket.bind', 'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.startfile', 'webbrowser.open', 'winreg.SetValue'}
    def nghe(ten, _):
        if ten in cam: raise PermissionError(f'bị chặn: {ten}')
    sys.addaudithook(nghe)


def _tuyen_tinh(c): c = np.clip(np.asarray(c, np.float32), 0, 1); return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055)**2.4)
def _srgb(c): c = np.clip(np.asarray(c, np.float32), 0, 1); return np.where(c < .0031308, c * 12.92, 1.055 * c**(1 / 2.4) - .055)


class Anh:
    """Ảnh bề mặt với các bậc nhỏ dần; lấy màu theo cỡ tam giác nên không lấm tấm."""
    nhieu = 1       # số ảnh trong tệp: càng nhiều ảnh thì mỗi ảnh giữ càng nhỏ
    def __init__(s, a, thang=False):
        s.bac = []
        try: w, h = a.size
        except Exception: w = h = 0
        if not w or not h or w * h > DIEM_ANH: return
        canh = 2048 if s.nhieu <= 8 else 1024 if s.nhieu <= 32 else 512; tuyen = a.is_float or a.colorspace_settings.name != 'sRGB'
        if max(w, h) > 4096 and not a.is_float: k = 4096 / max(w, h); w, h = max(1, round(w * k)), max(1, round(h * k)); a.scale(w, h)      # thu nhỏ ngay trong Blender, khỏi bung cả ảnh ra số thực
        x = np.empty(w * h * a.channels, np.float32); a.pixels.foreach_get(x); x = x.reshape(h, w, -1); a.buffers_free()
        if x.shape[2] == 1: x = np.repeat(x, 3, 2)
        if x.shape[2] == 2: x = np.concatenate([np.repeat(x[..., :1], 3, 2), x[..., 1:]], 2)
        if x.shape[2] == 3: x = np.concatenate([x, np.ones((h, w, 1), 'f4')], 2)
        k = max(1, math.ceil(max(w, h) / canh)); x = s._nho(x, k) if k > 1 else x
        if not thang and not tuyen: x[..., :3] = _tuyen_tinh(x[..., :3])
        while True:
            s.bac.append(x.astype('f2'))
            if max(x.shape[:2]) <= 1: break
            x = s._nho(x, 2)

    @staticmethod
    def _nho(x, k):
        h, w = x.shape[:2]; kh, kw = min(k, h), min(k, w); x = x[:h // kh * kh, :w // kw * kw]; return x.reshape(h // kh, kh, w // kw, kw, -1).mean((1, 3))

    def lay(s, uv, co, kieu='REPEAT'):
        """uv (n,2), co (n): cỡ vùng lấy tính theo bề rộng ảnh."""
        ra = np.ones((len(uv), 4), 'f4')
        if not s.bac: return ra
        W = max(s.bac[0].shape[:2]); b = np.clip(np.floor(np.log2(np.maximum(co * W, 1))), 0, len(s.bac) - 1).astype(int); uv = np.nan_to_num(uv, posinf=0, neginf=0)
        uv = np.clip(uv, 0, 1) if kieu in ('EXTEND', 'CLIP') else uv - np.floor(uv)
        for i in np.unique(b):
            g = np.nonzero(b == i)[0]; x = s.bac[i]; h, w = x.shape[:2]; u, v = uv[g, 0] * w - .5, uv[g, 1] * h - .5; u0, v0 = np.floor(u), np.floor(v); fu, fv = (u - u0)[:, None], (v - v0)[:, None]
            a = lambda p, q: x[q.astype(int) % h, p.astype(int) % w] if kieu == 'REPEAT' else x[np.clip(q.astype(int), 0, h - 1), np.clip(p.astype(int), 0, w - 1)]
            ra[g] = (a(u0, v0) * (1 - fu) + a(u0 + 1, v0) * fu) * (1 - fv) + (a(u0, v0 + 1) * (1 - fu) + a(u0 + 1, v0 + 1) * fu) * fv
        return ra


class VatLieu:
    """Tính màu gốc, phát sáng, độ trong của một vật liệu Blender tại các góc tam giác. Nút lạ thì lấy giá trị gần đúng."""
    kho_anh = {}
    def __init__(s, m, co_mau):
        s.m, s.noi, s.b, s.sau = m, {}, None, 0; cay = m.node_tree if m else None; s.dung_mau = False; s.goc = s.sang = s.mo = None; s.manh = 0.; s.nham, s.kim = .6, 0.; s.co_anh = False
        if cay:
            s.noi = {l.to_socket.as_pointer(): l.from_socket for l in cay.links if l.is_valid}
            b = next((n for n in cay.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None) or next((n for n in cay.nodes if n.bl_idname in ('ShaderNodeBsdfDiffuse', 'ShaderNodeEmission', 'ShaderNodeBackground', 'ShaderNodeBsdfGlossy')), None)
            if b is not None:
                I = b.inputs; s.goc = I.get('Base Color') or I.get('Color')
                if b.bl_idname == 'ShaderNodeBsdfPrincipled':
                    s.mo, s.sang = I['Alpha'], I['Emission Color']; s.manh = s._tb(I['Emission Strength']); s.nham, s.kim = s._tb(I['Roughness']), s._tb(I['Metallic'])
                    if I['Transmission Weight'].default_value > .5 and not I['Transmission Weight'].is_linked: s.kinh = True
            dung = [n for n in cay.nodes]; s.co_anh = any(n.bl_idname == 'ShaderNodeTexImage' and n.image for n in dung); s.dung_mau = any(n.bl_idname in ('ShaderNodeVertexColor', 'ShaderNodeAttribute') for n in dung)
        s.nhan_mau = co_mau and not s.dung_mau
    kinh = False

    def _tb(s, o):
        x = s._vao(o, dict(uv={}, uv0=None, mau=None, n=64, co=np.full(64, 2.), tb=True)); return float(np.nan_to_num(np.mean(x[:, :3])))

    def _vao(s, o, d):
        k = s.noi.get(o.as_pointer())
        if k is not None and s.sau < 40:
            s.sau += 1
            try: return s._ra(k, d)
            finally: s.sau -= 1
        v = getattr(o, 'default_value', 1.); v = [*v, 1.][:4] if hasattr(v, '__len__') else [v, v, v, 1.]
        return np.broadcast_to(np.asarray(v, 'f4'), (d['n'], 4))

    def _uv(s, o, d):
        k = s.noi.get(o.as_pointer()) if o is not None else None; mac = d['uv0'] if d['uv0'] is not None else np.random.default_rng(1).random((d['n'], 2)) if d.get('tb') else np.zeros((d['n'], 2))
        if k is None: return mac
        n = k.node
        if n.bl_idname == 'ShaderNodeMapping':
            x = s._uv(n.inputs['Vector'], d); l, r, c = (n.inputs[q].default_value for q in ('Location', 'Rotation', 'Scale')); x = x * [c[0], c[1]]; a = r[2]
            return np.stack([x[:, 0] * math.cos(a) - x[:, 1] * math.sin(a) + l[0], x[:, 0] * math.sin(a) + x[:, 1] * math.cos(a) + l[1]], 1)
        if n.bl_idname == 'ShaderNodeUVMap': return d['uv'].get(n.uv_map, mac)
        if n.bl_idname == 'ShaderNodeVectorMath' and n.inputs: return s._uv(n.inputs[0], d)
        return mac

    def _ra(s, o, d):
        n = o.node; t = n.bl_idname; v = lambda i: s._vao(n.inputs[i], d); xam = lambda x: np.concatenate([np.repeat(np.asarray(x, 'f4').reshape(-1, 1), 3, 1), np.ones((d['n'], 1), 'f4')], 1); so = lambda i: v(i)[:, :3].mean(1)
        if t == 'ShaderNodeTexImage':
            if n.image is None: return np.ones((d['n'], 4), 'f4')
            k = n.image.name
            if k not in s.kho_anh: s.kho_anh[k] = Anh(n.image)
            x = s.kho_anh[k].lay(s._uv(n.inputs[0], d), d['co'], n.extension); return xam(x[:, 3]) if o.name == 'Alpha' else x
        if t in ('ShaderNodeVertexColor', 'ShaderNodeAttribute'):
            x = d['mau'] if d['mau'] is not None else np.ones((d['n'], 4), 'f4'); return xam(x[:, 3]) if o.name == 'Alpha' else x
        if t == 'ShaderNodeMix' and n.data_type == 'RGBA' or t == 'ShaderNodeMixRGB':
            f, a, b = (v(0), v(6), v(7)) if t == 'ShaderNodeMix' else (v(0), v(1), v(2)); f = np.clip(f[:, :1], 0, 1); k = n.blend_type; b = a * b if k == 'MULTIPLY' else a + b if k == 'ADD' else b; return a + (b - a) * f
        if t == 'ShaderNodeMath':
            a, b = so(0), so(1) if len(n.inputs) > 1 else 0; k = n.operation
            return xam({'ADD': a + b, 'SUBTRACT': a - b, 'MULTIPLY': a * b, 'LESS_THAN': a < b, 'GREATER_THAN': a > b, 'ROUND': np.round(a), 'MINIMUM': np.minimum(a, b), 'MAXIMUM': np.maximum(a, b)}.get(k, a))
        if t in ('ShaderNodeSeparateColor', 'ShaderNodeSeparateRGB', 'ShaderNodeSeparateXYZ'): return xam(v(0)[:, {'Green': 1, 'Blue': 2, 'G': 1, 'B': 2, 'Y': 1, 'Z': 2}.get(o.name, 0)])
        if t in ('ShaderNodeRGB', 'ShaderNodeValue'): x = o.default_value; return np.broadcast_to(np.asarray([*x][:4] if hasattr(x, '__len__') else [x, x, x, 1], 'f4'), (d['n'], 4))
        i = next((i for i in n.inputs if i.type == 'RGBA' and i.is_linked), None) or next((i for i in n.inputs if i.type == 'RGBA'), None)
        return s._vao(i, d) if i is not None else np.ones((d['n'], 4), 'f4')

    def tinh(s, uv, mau, co):
        """uv {tên: (n,2)}, mau (n,4) tuyến tính hoặc None, co (n). Trả về (n,4) màu tuyến tính + độ đục, và độ phát sáng (n)."""
        n = len(co); d = dict(uv=uv, uv0=next(iter(uv.values()), None), mau=mau, n=n, co=co); c = (s._vao(s.goc, d) if s.goc is not None else np.broadcast_to(np.asarray([*(s.m.diffuse_color[:3] if s.m else (.8, .8, .8)), 1.], 'f4'), (n, 4)))[:, :3].astype('f4').copy(); a = np.ones(n, 'f4'); e = np.zeros(n, 'f4')
        if s.mo is not None: a = s._vao(s.mo, d)[:, 0].astype('f4').copy()
        if s.nhan_mau and mau is not None: c = mau[:, :3].copy() if s.goc is None or s.m is None else c * mau[:, :3]
        if s.sang is not None and s.manh > .01:
            g = s._vao(s.sang, d)[:, :3] * min(s.manh, 2.); e = np.clip(g.max(1), 0, 1); c = c * (1 - e[:, None]) + np.clip(np.maximum(g, c * .3), 0, 1) * e[:, None]
        return np.concatenate([np.clip(np.nan_to_num(c), 0, 1), np.clip(a, 0, 1)[:, None]], 1), e


BO_TEN = re.compile(r'^(UCX|UBX|USP|UCP)_|(^|[_.\- ])LOD[1-9]|collision|collider', re.I)      # hình phụ của game: khối va chạm, bản thưa


def doc_bpy(duoi, tep):
    """Đọc tệp đã sạch bằng Blender -> danh sách mảnh: dict(P (T,3,3), vl VatLieu, uv {tên: (T,3,2)}, mau (T,3,4) | None)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    except AttributeError: pass
    try:
        if duoi in ('glb', 'gltf'):
            import addon_utils; addon_utils.enable('io_scene_gltf2'); _khoa_lai(); bpy.ops.import_scene.gltf(filepath=tep, disable_bone_shape=True, import_pack_images=False, import_scene_extras=False, merge_vertices=False)
        else:
            _khoa_lai()
            if duoi == 'fbx': bpy.ops.wm.fbx_import(filepath=tep, use_anim=False, use_custom_props=False, import_colors='LINEAR', ignore_leaf_bones=True)
            elif duoi == 'obj': bpy.ops.wm.obj_import(filepath=tep, use_split_objects=False)
            elif duoi == 'stl': bpy.ops.wm.stl_import(filepath=tep, use_mesh_validate=True)
            else: bpy.ops.wm.ply_import(filepath=tep)
    except RuntimeError as e:
        print('Blender không đọc được:', e, file=sys.stderr); raise LoiNhap(HONG if 'xtension' not in str(e) else 'Tệp dùng kiểu nén mà app chưa đọc được. Hãy xuất lại dạng .glb thường.') from None
    for a in bpy.data.armatures: a.pose_position = 'POSE'
    dg = bpy.context.evaluated_depsgraph_get(); tho = [(i.object.name, i.object, np.array(i.matrix_world, 'f8')) for i in dg.object_instances if i.object.type == 'MESH' and (i.is_instance or not i.object.original.hide_render)]
    if any(not BO_TEN.search(t) for t, *_ in tho): tho = [x for x in tho if not BO_TEN.search(x[0])]
    manh, kho_vl, tong = [], {}, 0; Anh.nhieu = len(bpy.data.images)
    for _, o, W in tho:
        me = o.data; me.calc_loop_triangles(); nT = len(me.loop_triangles); tong += nT
        if not nT: continue
        if tong > TG_NHIEU: raise LoiNhap(QUA_NANG)
        def lay(tap, ten, k, kieu): x = np.empty(len(tap) * k, kieu); tap.foreach_get(ten, x); return x.reshape(-1, k) if k > 1 else x
        V = lay(me.vertices, 'co', 3, 'f4').astype('f8') @ W[:3, :3].T + W[:3, 3]; L = lay(me.loop_triangles, 'loops', 3, 'i4'); I = lay(me.loop_triangles, 'vertices', 3, 'i4'); mi = lay(me.loop_triangles, 'material_index', 1, 'i4')
        if np.linalg.det(W[:3, :3]) < 0: L, I = L[:, ::-1], I[:, ::-1]
        uv = {u.name: lay(u.uv, 'vector', 2, 'f4') for u in me.uv_layers[:3]}; ca = me.color_attributes.active_color or (me.color_attributes[0] if len(me.color_attributes) else None); mau = None
        if ca is not None and len(ca.data): mau = lay(ca.data, 'color', 4, 'f4'); mau = mau[lay(me.loops, 'vertex_index', 1, 'i4')] if ca.domain == 'POINT' else mau
        if mau is not None and (mau[:, :3] > .995).all(): mau = None
        so_vl = max(len(me.materials), 1); mi = np.clip(mi, 0, so_vl - 1)
        for i in np.unique(mi):
            m = me.materials[i] if len(me.materials) else None; m = m.original if m else None; k = (m.name if m else None, mau is not None)
            if k not in kho_vl: kho_vl[k] = VatLieu(m, mau is not None)
            g = mi == i; vl = kho_vl[k]; mg = mau[L[g]] if mau is not None and not (duoi == 'fbx' and vl.co_anh) else None
            manh.append(dict(P=V[I[g]], vl=vl, uv={q: x[L[g]] for q, x in uv.items()} if vl.co_anh else {}, mau=mg))
    if not manh: raise LoiNhap('Tệp không có hình 3D nào để lấy.')
    if duoi == 'obj' and len({id(x['vl']) for x in manh}) > 1 and not os.path.isfile(os.path.join(os.path.dirname(tep), 'vat.mtl')):       # màu ở tệp .mtl không lấy: mỗi vật liệu một màu nhạt khác nhau cho dễ nhìn
        for i, v in enumerate({id(x['vl']): x['vl'] for x in manh}.values()): v.goc = None; h = i * .618 % 1; v.m = type('M', (), dict(diffuse_color=[.45 + .3 * math.cos(6.283 * (h + q)) for q in (0, .33, .67)]))
    return manh, tong


# ───────────────────────── ảnh bề mặt -> màu theo góc, chia nhỏ đúng chỗ có hoa văn ─────────────────────────
_BARY = np.array([[.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6], [.75, .25, 0], [.25, .75, 0], [0, .75, .25], [0, .25, .75], [.25, 0, .75], [.75, 0, .25]], 'f4')


def _uv_co(uv, T):
    """Cỡ mỗi tam giác trên ảnh (cạnh hình vuông cùng diện tích)."""
    if not uv: return np.zeros(T)
    u = next(iter(uv.values())); a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; return np.sqrt(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2 + 1e-14)


def _mau_goc(D, B=None):
    """Màu của mảnh D ở ba góc, hoặc ở các điểm trọng tâm B: (T, k, 4), phát sáng (T, k)."""
    T = len(D['P']); B = np.eye(3, dtype='f4') if B is None else B; k = len(B); lay = lambda X: np.einsum('kj,tjc->tkc', B, X).reshape(T * k, -1)
    co = np.repeat(_uv_co(D['uv'], T) * .5, k); c, e = D['vl'].tinh({q: lay(x) for q, x in D['uv'].items()}, lay(D['mau']) if D['mau'] is not None else None, co); return c.reshape(T, k, 4), e.reshape(T, k)


def _tach(D, dau, P0):
    """Chia các cạnh được đánh dấu (T,3) (cạnh i nối góc i với i+1). Tam giác kề đánh dấu giống nhau nên không hở."""
    ra = []; so = dau.sum(1)
    def them(g, bo):      # bo: danh sách tam giác con, mỗi góc là chỉ số 0..5 (3 = giữa 01, 4 = giữa 12, 5 = giữa 20)
        def f(X): Y = np.concatenate([X[g], (X[g] + X[g][:, [1, 2, 0]]) / 2], 1); return np.concatenate([Y[:, b] for b in bo])
        ra.append({k: f(X) for k, X in P0.items()})
    them(so == 0, [[0, 1, 2]]); them(so == 3, [[0, 3, 5], [3, 1, 4], [5, 4, 2], [3, 4, 5]])
    for i in range(3):
        j, k, m = (i + 1) % 3, (i + 2) % 3, 3 + i; them((so == 1) & dau[:, i], [[i, m, k], [m, j, k]])
        q = 3 + j; hai = (so == 2) & dau[:, i] & dau[:, j]; P = P0['P']; gan = np.linalg.norm(P[:, i] - (P[:, j] + P[:, k]) / 2, axis=1) <= np.linalg.norm((P[:, i] + P[:, j]) / 2 - P[:, k], axis=1)
        them(hai & gan, [[i, m, q], [i, q, k], [m, j, q]]); them(hai & ~gan, [[i, m, k], [m, q, k], [m, j, q]])      # hai cạnh i, i+1: cắt theo đường chéo ngắn, khỏi sinh tam giác dẹt làm nhòe hoa văn
    return {k: np.concatenate([x[k] for x in ra]) for k in P0}


def chia_theo_mau(manh, ngan_sach):
    """Lưới thưa có ảnh bề mặt: chia nhỏ dần chỗ hoa văn đổi màu nhanh, cho tới khi đủ nét hoặc hết ngân sách."""
    R = np.concatenate([d['P'].reshape(-1, 3) for d in manh]); lo, co = R.min(0), max(np.ptp(R, 0).max(), 1e-9); nho = co / 150
    for vong in range(36):
        T = sum(len(d['P']) for d in manh); con = ngan_sach - T
        if con < 30: break
        loi = []
        for d in manh:
            if not d['uv']: loi.append(np.zeros(len(d['P']))); continue
            if 'loi' in d: loi.append(d['loi']); continue
            c, _ = _mau_goc(d); q, _ = _mau_goc(d, _BARY); s = lambda x: np.concatenate([_srgb(x[..., :3]), x[..., 3:]], -1); c, q = s(c), s(q)
            e = np.abs(q - np.einsum('kj,tjc->tkc', _BARY, c)).max(2); e = np.sort(e, 1)[:, -3:].mean(1); P = d['P']; L = np.linalg.norm(P - P[:, [1, 2, 0]], axis=2).max(1); S = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
            d['loi'] = np.where((L > nho) & (e > .045), e * np.sqrt(S) / co, 0); loi.append(d['loi'])
        E = np.concatenate(loi); n = min(int((E > 0).sum()), max(con // 5, 1))
        if not n: break
        nguong = max(np.partition(E, len(E) - n)[len(E) - n], 1e-12); P = np.concatenate([d['P'] for d in manh]); K = np.round((P - lo) / co * 2e5).astype(np.int64); h = K @ np.array([1, 1 << 20, 1 << 40], np.int64); a, b = h, h[:, [1, 2, 0]]
        canh = np.stack([np.minimum(a, b), np.maximum(a, b)], -1).reshape(-1, 2); _, ma = np.unique(canh, axis=0, return_inverse=True); ma = ma.reshape(-1, 3); dai = np.linalg.norm(P - P[:, [1, 2, 0]], axis=2); dai_nhat = np.argmax(np.round(dai / co, 7) + ma * 1e-13, 1)
        chon = E >= nguong; dau = np.zeros(ma.max() + 1, bool); hang = np.arange(len(P)); dau[ma[hang, dai_nhat][chon]] = True
        for _ in range(30):      # cạnh dài nhất phải được chia trước, khỏi sinh tam giác dẹt
            g = dau[ma].any(1) & ~dau[ma[hang, dai_nhat]]
            if not g.any(): break
            dau[ma[g, dai_nhat[g]]] = True
        i = 0
        for d in manh:
            t = len(d['P']); q = dau[ma[i:i + t]]; i += t; g = q.any(1)
            if not g.any(): continue
            X = {'P': d['P'], **{('uv', k): x for k, x in d['uv'].items()}, **({'mau': d['mau']} if d['mau'] is not None else {}), **({'loi': np.repeat(d['loi'][:, None, None], 3, 1)} if 'loi' in d else {})}
            Y = _tach(d, q[g], {k: x[g] for k, x in X.items()}); Z = {k: np.concatenate([X[k][~g], Y[k]]) for k in X}
            d['P'] = Z['P']; d['uv'] = {k: Z['uv', k] for k in d['uv']}; d['mau'] = Z.get('mau'); d.pop('loi', None)
    return manh


# ───────────────────────── lưới gọn ─────────────────────────
def _han(P, sai=1e-5):
    """Hàn các góc trùng chỗ: P (T,3,3) -> V, I, mặt nạ tam giác còn giữ (bỏ tam giác suy biến và trùng nhau)."""
    co = max(float(np.ptp(P.reshape(-1, 3), 0).max()), 1e-12); q = np.round((P.reshape(-1, 3) - P.reshape(-1, 3).min(0)) / (co * sai)).astype(np.int64); h = q @ np.array([1, 1 << 20, 1 << 40], np.int64)
    _, d, I = np.unique(h, return_index=True, return_inverse=True); I = I.reshape(-1, 3); V = P.reshape(-1, 3)[d]; g = (I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])
    S = np.linalg.norm(np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]), axis=1); g &= S > co * co * 1e-12; k = np.nonzero(g)[0]; _, u = np.unique(np.sort(I[k], 1), axis=0, return_index=True); m = np.zeros(len(I), bool); m[k[u]] = True
    return V, I, m


def _gop_o(V, I, C, M, dich):
    """Lưới hàng triệu mặt: gộp đỉnh theo ô trước để bước giảm chính chạy nhanh."""
    co = float(np.ptp(V, 0).max()); n = 700
    while True:
        q = np.floor((V - V.min(0)) / co * n).astype(np.int64) @ np.array([1, 1 << 20, 1 << 40], np.int64); _, k = np.unique(q, return_inverse=True); k = k.ravel(); J = k[I]; g = (J[:, 0] != J[:, 1]) & (J[:, 1] != J[:, 2]) & (J[:, 0] != J[:, 2])
        if g.sum() <= dich or n < 60: break
        n = int(n * max(.5, min(.9, math.sqrt(dich / g.sum()))))
    w = np.bincount(k); X = np.stack([np.bincount(k, V[:, i]) for i in range(3)], 1) / w[:, None]; J, C, M = J[g], C[g], M[g]; _, u = np.unique(np.sort(J, 1), axis=0, return_index=True); u.sort(); return X, J[u], C[u], M[u]


def _bpy_luoi(V, I, C=None, M=None, ten='tam'):
    import bpy
    me = bpy.data.meshes.new(ten); n = len(I); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.loops.add(3 * n); me.loops.foreach_set('vertex_index', np.asarray(I, 'i4').ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, 3 * n, 3, 'i4'))
    if M is not None: me.polygons.foreach_set('material_index', np.asarray(M, 'i4'))
    if C is not None: a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.asarray(C, 'f4').reshape(-1, C.shape[-1]).ravel() if C.shape[-1] == 4 else np.concatenate([C, np.ones((*C.shape[:-1], 1))], -1).astype('f4').ravel())
    me.update(calc_edges=True); return me


def giam(V, I, C, M, dich):
    """Giảm số tam giác, giữ dáng và màu (Decimate của Blender)."""
    import bpy
    if len(I) > 2_200_000: V, I, C, M = _gop_o(V, I, C, M, 1_800_000)      # gộp ô mạnh tay thì hở, nên chỉ dùng khi quá nặng
    for _ in range(3):
        if len(I) <= dich: break
        me = _bpy_luoi(V, I, _srgb(C), M); me.validate()
        for i in range(int(M.max()) + 1): me.materials.append(None)
        o = bpy.data.objects.new('tam', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('g', 'DECIMATE'); d.ratio = dich / len(I) * .985; d.use_collapse_triangulate = True
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; e.calc_loop_triangles(); T = len(e.loop_triangles)
        def lay(tap, ten, k, kieu): x = np.empty(len(tap) * k, kieu); tap.foreach_get(ten, x); return x.reshape(-1, k) if k > 1 else x
        V2 = lay(e.vertices, 'co', 3, 'f4').astype('f8'); I2 = lay(e.loop_triangles, 'vertices', 3, 'i4'); L = lay(e.loop_triangles, 'loops', 3, 'i4'); M2 = lay(e.loop_triangles, 'material_index', 1, 'i4'); C2 = _tuyen_tinh(lay(e.color_attributes['Mau'].data, 'color', 4, 'f4')[:, :3])[L]
        bpy.data.objects.remove(o); bpy.data.meshes.remove(me); cu = len(I); V, I, C, M = V2, I2, np.clip(C2, 0, 1), M2
        if T > .97 * cu: break      # nhiều mảnh rời tí hon: không giảm thêm được bằng cách này
    if len(I) > dich * 1.15:
        for k in (.8, .6, .45, .3): X = _gop_o(V, I, C, M, int(dich * k)); V, I, C, M = X; break
    if len(I) > dich * 1.6:       # cùng đường: giữ các mặt to nhất
        S = np.linalg.norm(np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]]), axis=1); g = np.sort(np.argsort(-S)[:dich]); I, C, M = I[g], C[g], M[g]
    return V, I, C, M


def sua_mat(V, I, C):
    """Các mặt quay lung tung hoặc lộn trong ra ngoài thì xoay lại cho đúng."""
    import bpy, bmesh
    a = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]).astype(np.int64); h = a[:, 0] << 32 | a[:, 1]; _, so = np.unique(h, return_counts=True)
    if (so > 1).sum() > .002 * len(h):
        me = _bpy_luoi(V, I); b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); cu = np.array([f.normal[:] for f in b.faces]); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); b.faces.ensure_lookup_table(); moi = np.array([f.normal[:] for f in b.faces]); b.free(); bpy.data.meshes.remove(me)
        lat = (cu * moi).sum(1) < 0
        if len(lat) == len(I): I, C = I.copy(), C.copy(); I[lat] = I[lat][:, ::-1]; C[lat] = C[lat][:, ::-1]
    X = V - V.mean(0); tt = np.einsum('ij,ij->i', X[I[:, 0]], np.cross(X[I[:, 1]], X[I[:, 2]])).sum() / 6
    if tt < -1e-3 * np.prod(np.maximum(np.ptp(V, 0), 1e-9)): I, C = I[:, ::-1], C[:, ::-1]
    return I, C


# ───────────────────────── đứng thẳng, quay mặt, cỡ ─────────────────────────
_HUONG = {'z': np.eye(3), 'y': np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), '-y': np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])}      # trục nào của tệp là hướng lên


def _mau_mat(V, I, n=4000):
    """Điểm rải đều trên mặt, kèm pháp tuyến."""
    a, b, c = V[I[:, 0]], V[I[:, 1]], V[I[:, 2]]; N = np.cross(b - a, c - a); S = np.linalg.norm(N, axis=1); r = np.random.default_rng(7); k = r.choice(len(I), n, p=S / S.sum()); u, v = r.random((2, n, 1)); g = u + v > 1; u, v = np.where(g, 1 - u, u), np.where(g, 1 - v, v)
    return a[k] + (b - a)[k] * u + (c - a)[k] * v, N[k] / S[k][:, None]


def _cham_dung(P, N, V):
    """Điểm 'đứng vững': đáy phẳng tựa đất, trọng tâm nằm trong chân, phần dưới không nhỏ hơn phần trên."""
    lo, hi = V.min(0), V.max(0); co = np.maximum(hi - lo, 1e-9); z = (P[:, 2] - lo[2]) / co[2]; day = (V[:, 2] - lo[2]) < .03 * co[2]; D = V[day][:, :2]; chan = np.prod(np.maximum(np.ptp(D, 0), 1e-9) / co[:2]) if len(D) > 2 else 0
    phang = ((z < .03) & (N[:, 2] < -.9)).mean() / max((np.abs(N[:, 2]) > .9).mean(), .05); t = P[:, :2].mean(0); trong = float((t > D.min(0)).all() and (t < D.max(0)).all()) if len(D) > 2 else 0.
    return 1.2 * min(chan, 1) + .8 * min(phang, 1) + .7 * trong * min(8 * chan, 1) + .6 * float(z.mean() < .52)      # chạm đất ở một chấm thì không tính là đứng vững


def _doi_xung(P, truc):
    """Độ lệch khi soi gương qua mặt phẳng giữa (nhỏ = đối xứng)."""
    from scipy.spatial import cKDTree
    a, b = P.min(0), P.max(0); Q = P.copy(); Q[:, truc] = a[truc] + b[truc] - Q[:, truc]; return float(cKDTree(P).query(Q, workers=1)[0].mean() / max(np.ptp(P, 0).max(), 1e-9))


def dat_dung(V, I, duoi, nhac):
    P, N = _mau_mat(V, I)
    # tệp thật chỉ hay lẫn giữa hai kiểu: Z hướng lên hoặc Y hướng lên. Vật ngoài đời thường trước sau giống nhau hơn là trên dưới giống nhau
    khac = 'y' if duoi in ('stl', 'ply') else '-y'; R = _HUONG[khac]; truoc_sau, tren_duoi = _doi_xung(P, 1) + .004, _doi_xung(P, 2) + .004; a, b = _cham_dung(P, N, V), _cham_dung(P @ R.T, N @ R.T, V @ R.T); ti = truoc_sau / tren_duoi
    doi = b > a + .65 and ti > 2.5 if duoi in ('glb', 'gltf', 'fbx') else any(b > a + x and ti > y for x, y in ((-1.3, 6), (-.5, 2.5), (.65, .9), (1.3, .3)))      # glb, fbx có ghi hướng nên hiếm khi sai
    if doi: V, P = V @ R.T, P @ R.T; nhac.append('App đã dựng đứng lại mô hình. Nếu món bị nằm, mở Chỉnh cỡ, xoay, màu rồi bấm Lật tới.')
    co = np.ptp(V, 0)
    if co[0] > 1.6 * co[1] > .25 * co[0]:      # nằm ngang đường: vật dài có mặt trái, phải giống nhau thì quay cho mũi về phía trước
        x, y = _doi_xung(P, 0), _doi_xung(P, 1)
        if y < .012 and x > 1.8 * y: V = V @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]]).T; nhac.append('App đã quay mũi mô hình về phía trước. Nếu ngược đầu, hãy xoay 180 độ.')
    return V


def dat_co(V, nhac):
    """Tệp không ghi rõ đơn vị: đưa về cỡ hợp lý so với xe và thú."""
    d = float(np.ptp(V, 0).max())
    if .12 <= d <= 40: return V
    k = min((.001, .01, .0254, .1, 10., 39.37, 100., 1000.), key=lambda k: abs(math.log(d * k / 2.)) + (0 if .3 <= d * k <= 12 else 9))
    if not .3 <= d * k <= 12: k = 2. / d
    nhac.append(f'Cỡ trong tệp quá {"to" if d > 1 else "nhỏ"} nên app đã đổi lại thành {("%.1f" % (d * k)).replace(".", ",")} m. Hãy xem và chỉnh ở mục Cỡ.')
    return V * k


def tren_dat(V):
    a, b = V.min(0), V.max(0); return V - np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]])


# ───────────────────────── nhập trọn một tệp ─────────────────────────
def xu_ly(duoi, tep, nhac, ngan_sach=NGAN_SACH):
    manh, goc = doc_bpy(duoi, tep); bao(buoc='lam_gon'); sach = []
    for d in manh:       # số hỏng (NaN, vô cực) bỏ trước
        g = np.isfinite(d['P']).all((1, 2)) & (np.abs(d['P']) < 1e9).all((1, 2))
        if g.any(): sach.append(dict(d, P=d['P'][g], uv={k: x[g] for k, x in d['uv'].items()}, mau=None if d['mau'] is None else d['mau'][g]))
    if not sach: raise LoiNhap(HONG)
    # vài mảnh lạc rất xa làm vật bé xíu: bỏ khi chúng gần như không có diện tích
    if any(d['uv'] for d in sach) and sum(len(d['P']) for d in sach) < ngan_sach * .8: sach = chia_theo_mau(sach, max(int(ngan_sach * .62), min(int(ngan_sach * .96), 2 * sum(len(d['P']) for d in sach))))
    ds, bang = [], []
    for d in sach:
        c, e = _mau_goc(d); vl = d['vl']; trong = c[..., 3].mean(1); kinh = np.zeros(len(c), bool)
        if vl.kinh: kinh[:] = True
        else:
            giu = trong >= (.35 if d['uv'] else -1); m = trong[giu]      # ảnh khoét lỗ: bỏ phần trống
            if len(m) and (np.ptp(m) < .02 and m.mean() < .75): kinh[:] = True; giu[:] = True
            if giu.any() and not giu.all(): d['P'], c, e, kinh, trong = d['P'][giu], c[giu], e[giu], kinh[giu], trong[giu]
            elif not giu.any(): continue
        sang = np.round(np.clip(e.mean(1), 0, 1) * 2) / 2; bang.append(np.stack([np.full(len(c), round(min(1, max(.3, vl.nham)), 1)), np.full(len(c), round(min(vl.kim, 1) * .6, 1)), sang, kinh * 1.], 1)); C = c[..., :3]
        if kinh.any(): t = np.where(vl.kinh, .35, trong)[:, None, None]; C = np.where(kinh[:, None, None], 1 - (1 - C) * np.clip(t, .15, .8), C)
        ds.append((d['P'], C))
    if not ds: raise LoiNhap('Mô hình này trong suốt hoàn toàn nên không vẽ được.')
    B = np.concatenate(bang)
    if B[:, 3].all(): B[:, 3] = 0       # cả vật bằng kính: vẽ đục cho nhìn thấy
    P = np.concatenate([p for p, _ in ds]); C = np.concatenate([c for _, c in ds]); vl, M = np.unique(np.round(B, 2), axis=0, return_inverse=True); M = M.ravel()
    if len(vl) > 12:
        S = np.bincount(M); giu = np.argsort(-S)[:12]; g = np.array([giu[np.abs(vl[giu] - v).dot([1, 1, 1, 9]).argmin()] for v in vl]); M = np.searchsorted(np.sort(giu), g[M]); vl = vl[np.sort(giu)]
    del ds, bang, sach, manh; V, I, g = _han(P); I, C, M = I[g], C[g], M[g]
    if not len(I): raise LoiNhap('Tệp không có mặt nào để vẽ.')
    if np.ptp(V[np.unique(I)], 0).max() < 1e-9: raise LoiNhap(HONG)
    if len(I) > ngan_sach:
        V, I, C, M = giam(V, I, C, M, ngan_sach); V, J, g = _han(V[I]); I, C, M = J[g], C[g], M[g]
    dung, J = np.unique(I, return_inverse=True); V, I = V[dung], J.reshape(-1, 3); I, C = sua_mat(V, I, C); V = tren_dat(dat_co(dat_dung(V, I, duoi, nhac), nhac))
    if goc > 3 * ngan_sach: nhac.append('Mô hình rất nhiều chi tiết. App đã làm gọn để phim chạy nhanh.')
    dung, J = np.unique(M, return_inverse=True); return dict(V=V.astype('f4'), T=I.astype('i4'), C=np.round(_srgb(C) * 255).astype('u1'), M=J.ravel().astype('u1'), vl=vl[dung].astype('f4')), goc


def nhap(tep, ra, ngan_sach=NGAN_SACH):
    """Nhập một tệp 3D. Đọc tệp lạ trong tiến trình con riêng: Blender có sập thì app vẫn báo lỗi tử tế."""
    import shutil, subprocess, tempfile
    bao(buoc='kiem'); duoi, d, kem, nhac = lam_sach(os.path.abspath(tep)); os.makedirs(ra, exist_ok=True); tam = tempfile.mkdtemp(prefix='ntv_nhap_')
    try:
        f = os.path.join(tam, 'vat.' + duoi)
        for ten, x in {'vat.' + duoi: d, **kem}.items():
            with open(os.path.join(tam, ten), 'wb') as t: t.write(x)
        del d, kem; bao(buoc='doc'); an = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), '_doc', duoi, f, tam, str(int(ngan_sach))], cwd=tam, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', **an); loi = None
        for l in p.stdout:
            if l.startswith('@@NTV '):
                j = json.loads(l[6:]); loi = j.get('loi') or loi
                if j.get('buoc') not in (None, 'xong'): bao(buoc=j['buoc'])
            else: print(l, end='', file=sys.stderr)
        if p.wait() or loi: raise LoiNhap(loi or 'Không đọc được tệp này. Có thể tệp bị hỏng hoặc quá nặng với máy. Hãy thử xuất lại dạng .glb.')
        doc_luoi(os.path.join(tam, 'luoi.npz'))
        with open(os.path.join(tam, 'thong_tin.json'), encoding='utf-8') as t: tin = json.load(t)
        tin['nhac'] = ' '.join(dict.fromkeys(nhac + tin['nhac']))
        with open(os.path.join(tam, 'thong_tin.json'), 'w', encoding='utf-8') as t: json.dump(tin, t, ensure_ascii=False)
        for k in ('luoi.npz', 'anh.png', 'thong_tin.json'): shutil.copyfile(os.path.join(tam, k), os.path.join(ra, k))
        return tin
    finally: shutil.rmtree(tam, ignore_errors=True)


def _gioi_han(byte):
    """Linux: chặn tiến trình đọc tệp lạ ăn hết bộ nhớ máy (0: bỏ chặn). Windows chưa có cách chặn tương đương."""
    try:
        import resource; _, cung = resource.getrlimit(resource.RLIMIT_DATA); resource.setrlimit(resource.RLIMIT_DATA, (byte or cung, cung))
    except (ImportError, ValueError, OSError): pass


def _doc(duoi, tep, ra, ngan_sach=NGAN_SACH):
    nhac = []
    try: may = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
    except (AttributeError, ValueError, OSError): may = 0
    if may > 0: _gioi_han(max(4 << 30, int(may * .7)))
    L, goc = xu_ly(duoi, tep, nhac, min(int(ngan_sach), 58000)); VatLieu.kho_anh.clear(); _gioi_han(0); np.savez_compressed(os.path.join(ra, 'luoi.npz'), dinh=L['V'], mat=L['T'], mau=L['C'].reshape(-1, 3), vl_mat=L['M'], vl=L['vl']); bao(buoc='chup'); chup(L, {}, os.path.join(ra, 'anh.png'))
    with open(os.path.join(ra, 'thong_tin.json'), 'w', encoding='utf-8') as f: json.dump(dict(goc=[max(.01, round(float(x), 3)) for x in np.ptp(L['V'], 0)], tam_giac=len(L['T']), tam_giac_goc=int(goc), nhac=nhac), f, ensure_ascii=False)


# ───────────────────────── đọc lưới đã lưu (có thể đến từ máy khác) ─────────────────────────
def doc_luoi(tep):
    """Đọc và kiểm luoi.npz. Không bao giờ giải pickle; sai cỡ, sai kiểu, chỉ số vượt là từ chối."""
    import zipfile
    try:
        with zipfile.ZipFile(tep) as z:
            tt = z.infolist()
            if sorted(i.filename for i in tt) != ['dinh.npy', 'mat.npy', 'mau.npy', 'vl.npy', 'vl_mat.npy'] or sum(i.file_size for i in tt) > 40 << 20: raise ValueError('lạ')
        with np.load(tep, allow_pickle=False) as q: V, T, C, M, vl = (q[k] for k in ('dinh', 'mat', 'mau', 'vl_mat', 'vl'))
        n = len(T)
        dung = V.dtype == '<f4' and T.dtype == '<i4' and C.dtype == M.dtype == 'u1' and vl.dtype == '<f4' and V.ndim == T.ndim == vl.ndim == 2 and V.shape[1] == T.shape[1] == 3 and C.shape == (3 * n, 3) and M.shape == (n,) and vl.shape[1] == 4
        if not dung or not 0 < n <= 60000 or not 3 <= len(V) <= 180000 or not 0 < len(vl) <= 32 or T.min() < 0 or T.max() >= len(V) or M.max() >= len(vl) or not np.isfinite(V).all() or np.abs(V).max() > 1000 or not np.isfinite(vl).all() or vl.min() < 0 or vl.max() > 1: raise ValueError('sai')
        if np.ptp(V, 0).max() < 1e-4: raise ValueError('rỗng')
    except (ValueError, KeyError, OSError, EOFError, zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, MemoryError): raise LoiNhap('Món này bị hỏng. Hãy nhập lại từ tệp gốc.') from None
    return dict(V=V, T=T, C=C.reshape(n, 3, 3), M=M, vl=vl)


def doc_chinh(c):
    c = c if isinstance(c, dict) else {}; so = lambda x, a, b, m: min(b, max(a, float(x))) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else m
    m, l = c.get('mau'), c.get('lat'); l = [int(v) for v in l] if isinstance(l, list) and len(l) == 2 and all(v in (0, 90, 180, 270) for v in l) else [0, 0]
    return dict(lat=l, co=so(c.get('co', 1), .001, 1000, 1.), xoay=so(c.get('xoay', 0), -1e6, 1e6, 0.), mau=m if isinstance(m, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', m) else None)


def ap_chinh(L, chinh):
    """Lưới sau khi chỉnh: (V mét đứng trên đất, C tuyến tính (m,3,3))."""
    c = doc_chinh(chinh); V = L['V'].astype('f8') * c['co']; a, b, g = (math.radians(x) for x in (*c['lat'], c['xoay']))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]]); V = V @ (Z @ Y @ X).T
    d = float(np.ptp(V, 0).max()); V = V * min(1, 60 / d); C = _tuyen_tinh(L['C'] / 255.)
    if c['mau']:      # nhuộm: giữ chỗ sáng chỗ tối của hình gốc, cùng công thức với hình 3D trong trang Kho tài nguyên
        X = L['C'] / 255. @ np.array([.2126, .7152, .0722]); C = _tuyen_tinh(np.array([int(c['mau'][i:i + 2], 16) / 255 for i in (1, 3, 5)]) * np.clip(X / max(X.mean(), .02), .35, 1.6)[..., None])
    return tren_dat(V), C


def dung_luoi(L, chinh, ten):
    """Mesh Blender: vật liệu Principled đọc màu 'Mau' theo góc, nên máy vẽ nhanh, EEVEE và Cycles ra cùng màu."""
    import bpy, chung
    V, C = ap_chinh(L, chinh); me = _bpy_luoi(V, L['T'], C, L['M'], f'DoVat_{ten}'); me.polygons.foreach_set('use_smooth', np.ones(len(L['T']), bool)); me.set_sharp_from_angle(angle=math.radians(38))
    for i, (nh, ki, sa, kinh) in enumerate(L['vl']):
        n = f'DoVat_{ten}_{i}'
        if kinh:
            g = L['M'] == i; m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; c = m.node_tree; c.nodes.clear(); t, r = c.nodes.new('ShaderNodeBsdfTransparent'), c.nodes.new('ShaderNodeOutputMaterial'); q = C[g].reshape(-1, 3).mean(0); t.inputs[0].default_value = (*map(float, q), 1); c.links.new(t.outputs[0], r.inputs[0]); m.diffuse_color = (*map(float, q), 1)
        else:
            nh, ki = float(nh), float(ki); ki = 1. if ki >= .3 else ki; nh = max(.24, nh*.8) if ki else nh      # vàng, thép ra hẳn kim loại
            bong = 0. if ki or sa else .8 if nh <= .41 else .45 if nh <= .51 else .15 if nh <= .61 else 0.      # nhựa, sơn, gỗ đánh véc ni có lớp bóng; vải, đất, lá thì không
            m = chung.vat_lieu(n, nham=nh, kim_loai=ki, phat_sang=float(sa) * .8, thuoc_tinh='Mau', phu_bong=bong); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .3
            if sa: m.node_tree.links.new(next(x for x in m.node_tree.nodes if x.bl_idname == 'ShaderNodeAttribute').outputs['Color'], b.inputs['Emission Color'])
        me.materials.append(m)
    me.update(); return me


def chup(L, chinh, tep, co=400):
    """Ảnh xem thử trong kho: nền xanh nhạt, nắng như trong phim."""
    import bpy, chung
    chung.canh_moi(); s = bpy.context.scene; o = chung.vat_the('vat', dung_luoi(L, chinh, 'xem'), s.collection); V, _ = ap_chinh(L, chinh); a, b = V.min(0), V.max(0); t = (a + b) / 2; r = float(np.linalg.norm(V - t, axis=1).max())
    w = bpy.data.worlds.new('xem'); s.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background']; n.inputs[0].default_value = (.60, .78, 1., 1); n.inputs[1].default_value = .6; R = r * 400
    chung.vat_the('san', chung.mesh('san', [(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [(0, 1, 2, 3)], [chung.vat_lieu('san', (.42, .62, .88), .95)]), s.collection); chung.mat_troi(50, 35, 2.5, goc_mem=2.)
    h = chung.Vector((.62, -.95, .5)).normalized(); f = 50.; goc = 2 * math.atan(18 / f); m = chung.may_quay(chung.Vector(t) + h * (r / math.sin(goc / 2) * 1.12), chung.Vector(t), f, 'xem'); m.data.clip_start = r / 50; m.data.clip_end = r * 2000
    chung.render(tep.replace('{', '{{').replace('}', '}}'), co, co, 8)


# ───────────────────────── hình ảnh ─────────────────────────
def doc_hinh(tep):
    """Đọc ảnh PNG đã chuẩn hóa -> (h, w, 4) u1. Có thể đến từ máy khác nên kiểm lại."""
    from PIL import Image
    try:
        with Image.open(tep, formats=('PNG',)) as a:
            if max(a.size) > 2048 or min(a.size) < 4: raise ValueError
            a = a.convert('RGBA'); a.thumbnail((1536, 1536), Image.LANCZOS); return np.asarray(a)
    except (OSError, ValueError, SyntaxError, struct.error, EOFError, IndexError, Image.DecompressionBombError): raise LoiNhap('Hình này bị hỏng. Hãy nhập lại từ tệp gốc.') from None


TU_SANG, NHAN_NANG = .62, .4      # phần màu tấm ảnh tự sáng và phần nhận nắng: khuất nắng vẫn tươi, giữa nắng không cháy màu


def nen_trong(H):
    """Ảnh có nền trong suốt (nhãn dán, logo): lên phim cắt theo hình."""
    a = H[..., 3]; return bool((a < 26).mean() > .01 and (a >= 128).mean() > .02)


def _loang_mau(H):
    """Tô chỗ trong suốt bằng màu ở mép hình, khỏi viền đen quanh hình khi ảnh thu nhỏ."""
    from PIL import Image, ImageFilter
    A = H.astype('f4') / 255; a = A[..., 3:]; tb = (A[..., :3] * a).sum((0, 1)) / max(float(a.sum()), 1e-6); mo = lambda x: np.asarray(Image.fromarray(np.round(x * 255).astype('u1')).filter(ImageFilter.GaussianBlur(6))).astype('f4') / 255
    m, d = mo(A[..., :3] * a), mo(a[..., 0])[..., None]; ra = A.copy(); ra[..., :3] = np.where(a > .95, A[..., :3], np.where(d > .02, np.clip(m / np.maximum(d, .02), 0, 1), tb)); return ra


def vl_anh(ten, H, cat=False):
    """Vật liệu dán ảnh. cat: cắt theo hình và mỗi mặt chỉ thấy từ phía trước; không thì phần trong suốt hiện nền trắng của tấm biển."""
    import bpy
    k = f'TamAnh_{ten}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    if cat: A = _loang_mau(H)
    else: H = H.astype('f4') / 255; A = np.ones_like(H); A[..., :3] = H[..., :3] * H[..., 3:] + (1 - H[..., 3:])
    h, w = A.shape[:2]; a = bpy.data.images.new(k, w, h, alpha=cat); a.colorspace_settings.name = 'sRGB'; a.alpha_mode = 'CHANNEL_PACKED'; a.pixels.foreach_set(A[::-1].ravel()); a.update(); a.pack()
    m = bpy.data.materials.new(k); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .2
    t = n.new('ShaderNodeTexImage'); t.image = a; t.extension = 'EXTEND'; u = n.new('ShaderNodeUVMap'); u.uv_map = 'UV'; l.new(u.outputs[0], t.inputs[0]); l.new(t.outputs[0], b.inputs['Emission Color']); q = n.new('ShaderNodeVectorMath'); q.operation = 'SCALE'; q.inputs['Scale'].default_value = NHAN_NANG; l.new(t.outputs[0], q.inputs[0]); l.new(q.outputs[0], b.inputs['Base Color']); b.inputs['Emission Strength'].default_value = TU_SANG
    if cat:
        g, v, x = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeMath'), n.new('ShaderNodeMath'); v.operation, x.operation = 'GREATER_THAN', 'SUBTRACT'; v.inputs[1].default_value = .5; x.use_clamp = True
        l.new(t.outputs[1], v.inputs[0]); l.new(v.outputs[0], x.inputs[0]); l.new(g.outputs['Backfacing'], x.inputs[1]); l.new(x.outputs[0], b.inputs['Alpha']); m['NTV_CAT'] = 1
    m['NTV_ANH'] = k; return m


def noi_xuat_nhanh():
    """Cho máy vẽ nhanh biết vật liệu dán ảnh: ghi ảnh thành PNG cạnh canh.json rồi dùng uv của lưới."""
    import xuat_nhanh as xn
    if getattr(xn.Xuat, 'co_anh', False): return
    cu = xn.Xuat._nhom
    def _nhom(s, m, D, tt_ten, cat_duoc):
        if not m.get('NTV_ANH'): return cu(s, m, D, tt_ten, cat_duoc)
        f = m['NTV_ANH'] + '.png'; T = len(D['O']); b = m.node_tree.nodes['Principled BSDF']; p = os.path.join(s.tm, f)
        if not os.path.exists(p):
            a = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image; w, h = a.size; x = np.empty(w * h * 4, 'f4'); a.pixels.foreach_get(x); x = np.round(np.clip(x.reshape(h, w, 4)[::-1], 0, 1) * 255).astype('u1')
            if m.get('NTV_CAT'): from PIL import Image; Image.fromarray(x).save(p, 'PNG')
            else: xn.png(p, x[..., :3])
        D['C'] = np.ones((T, 3, 4)); D['M'] = np.full(T, s.them_vl(m.name, mau=(NHAN_NANG,) * 3, nham=b.inputs['Roughness'].default_value, dinh=False, anh=f, bong=.2, tu_sang=round(TU_SANG / NHAN_NANG, 3), mot_mat=True if m.get('NTV_CAT') else None)); return D
    xn.Xuat._nhom = _nhom; xn.Xuat.co_anh = True


# ───────────────────────── đặt vào phim (phim.py gọi) ─────────────────────────
from mat_san import BAC, CAU, DAT, NOI, RAO, mat_cau
KHO_SAN = os.path.join(os.path.dirname(GOC_NGUON), 'do_san'); _SAN = {}
def do_san():
    """Đồ vật có sẵn của app, {mã: thẻ}; do_san.py dựng ra."""
    if not _SAN:
        try:
            with open(os.path.join(KHO_SAN, 'do_san.json'), encoding='utf-8') as t: _SAN.update({x['ma']: dict(nhom='do_vat', ten=x['ten']) for x in json.load(t)})
        except (OSError, ValueError, KeyError): pass
    return _SAN


class Kho:
    """Tài nguyên người dùng của một phim, đọc từ tai_nguyen.json cạnh canh.py."""
    def __init__(s, phim, thu_muc):
        s.p, s.ds, s.d, s.kho, s.vat, s.nhac = phim, {}, None, {}, [], []
        for g in thu_muc:
            f = g and os.path.join(g, 'tai_nguyen.json')
            if f and os.path.isfile(f):
                with open(f, encoding='utf-8') as t: s.ds, s.d = json.load(t), g
                break
        s.col = None; s.nen = s.cay_rao = None; s.rao, s.cau = [], []; s.tong = 0

    def lay(s, ma, nhom):
        ten = dict(do_vat='đồ vật', hinh_anh='hình ảnh')[nhom]; m = s.ds.get(ma) if isinstance(ma, str) and MA.fullmatch(ma) else None
        if m is None and nhom == 'do_vat' and isinstance(ma, str) and ma in do_san(): m = dict(do_san()[ma], tep=None)      # món có sẵn của app: không cần khai trước trong tai_nguyen.json
        if not isinstance(m, dict) or m.get('nhom', nhom) != nhom or not ma.startswith('dv_' if nhom == 'do_vat' else 'ha_'):
            co = [f"{k} ({v.get('ten', '')})" for k, v in s.ds.items() if k.startswith('dv_' if nhom == 'do_vat' else 'ha_')]; raise ValueError(f"không có {ten} {ma!r} trong phim này" + (f"; đang có: {', '.join(co)}" if co else ''))
        if ma not in s.kho:
            duoi, trong = ('.npz', 'luoi.npz') if nhom == 'do_vat' else ('.png', 'goc.png'); tep = [os.path.join(s.d or '', *q) for q in ((os.path.basename(str(m.get('tep') or ma + duoi)),), (ma + duoi,), ('tai_nguyen', ma, trong), (ma, trong))]; f = next((x for x in tep if os.path.isfile(x)), None) or (os.path.join(KHO_SAN, ma + '.npz') if nhom == 'do_vat' and ma in do_san() else None)
            if not f: raise ValueError(f"thiếu tệp của {ten} {m.get('ten') or ma}")
            try: x = doc_luoi(f) if nhom == 'do_vat' else doc_hinh(f)
            except LoiNhap as e: raise ValueError(f"{m.get('ten') or ma}: {e}") from None
            s.kho[ma] = dung_luoi(x, m.get('chinh'), ma) if nhom == 'do_vat' else x
        return s.kho[ma], str(m.get('ten') or ma)

    def bo(s):
        import chung
        if s.col is None: s.col = chung.bo_suu_tap('DO_VAT')
        return s.col

    # ---- mặt đất dưới chân vật
    def mat_dat(s, x, y, z):
        """Độ cao mặt đất tại (x, y), gần mức z của đường nhất; không thấy thì trả z."""
        import bpy
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        if s.nen is None:
            bpy.context.view_layer.update(); to = [o for o in bpy.data.collections['BOI_CANH'].all_objects if o.type == 'MESH' and not o.hide_render and sum(v > 60 for v in o.dimensions[:2]) == 2 and not o.name.startswith(('May', 'Troi', 'Nui'))]; s.nen = [(o, o.matrix_world.inverted()) for o in to if o.name.startswith(DAT + NOI)]; s.rao = [o for o in to if o.name.startswith(RAO)]; s.cau = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [f.vertices[:] for f in o.data.polygons]) for o in bpy.data.collections['BOI_CANH'].all_objects if o.type == 'MESH' and not o.hide_render and o.name.startswith(CAU)]
        tot = None
        for o, m in s.nen:
            t = z + 8.
            for _ in range(6):
                a, h = m @ Vector((x, y, t)), (m.to_3x3() @ Vector((0, 0, -1))); k, p, n, _ = o.ray_cast(a, h.normalized())
                if not k: break
                p = o.matrix_world @ p; t = p.z - .01
                if p.z < z - 25: break
                if abs((o.matrix_world.to_3x3() @ n).normalized().z) > .5 and (tot is None or p.z > tot and p.z < z + 3 or tot > z + 3 and p.z < tot): tot = p.z
        for c in s.cau:
            k = mat_cau(c, x, y, z)
            if k is not None: tot = k if tot is None else max(tot, k)
        return z if tot is None else tot

    def len_cau(s, q, ngang, r, ten):
        """Đặt ở cầu: mọi chân phải nằm trên mặt cầu, phía trong tay vịn. Chỗ không phải cầu thì giữ nguyên."""
        P = s.p.ven_duong(q, ngang, 0); s.mat_dat(P.x, P.y, P.z); d = 1 if ngang > 0 else -1; P = s.p.ven_duong(q, 4.2 * d, 0)
        if not any(mat_cau(c, P.x, P.y, P.z) is not None for c in s.cau): return ngang
        def du(n):
            for a, b in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
                P = s.p.ven_duong(min(max(q + a, 0), s.p.dai), n + b, 0)
                if abs(n + b) > 4.2 and not any(mat_cau(c, P.x, P.y, P.z) is not None and c.ray_cast((P.x, P.y, P.z + 2.2), (0, 0, -1), 2.2 - BAC)[0] is None for c in s.cau): return False
            return True
        P = s.p.ven_duong(q, ngang, 0)
        if s.mat_dat(P.x, P.y, P.z) > P.z - 1 and not any(mat_cau(c, P.x, P.y, P.z) is not None for c in s.cau): return ngang      # đầu cầu, đã ra tới đất liền
        n = next((n for n in np.arange(abs(ngang), 4.2 - 1e-6, -.1) if du(n * d)), None)
        if n is None: n = max(4.2, min(abs(ngang), 4.5)); s.nhac.append(f'{ten} to quá, không có chỗ trên lề cầu ở mét {q:.0f}: đổi s ra khỏi cầu')
        elif abs(ngang) - n > .6: s.nhac.append(f'{ten} ở mét {q:.0f}, ngang {ngang:g} là ngoài thành cầu, app đặt vào ngang {n * d:.1f}: muốn chỗ khác thì đổi s')
        return n * d

    def ne_rao(s, V, q, ngang, goc):
        """Cọc tiêu, hàng rào dọc đường là một lưới liền nên không ẩn từng cái được: món chạm vào thì nhích ra chỗ trống gần nhất, tối đa chừng hai mét, không lấn lòng đường."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        P = s.p.ven_duong(q, ngang, 0); s.mat_dat(P.x, P.y, P.z)
        if not s.rao: return q, ngang
        if s.cay_rao is None: s.cay_rao = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [f.vertices[:] for f in o.data.polygons]) for o in s.rao]
        D = V[V[:, 2] < 1.4]; (x0, y0), (x1, y1) = D[:, :2].min(0) - .03, D[:, :2].max(0) + .03; h = max(.1, min(1.4, float(D[:, 2].max()))); ho = 4.2 + min(float(np.abs(D[:, :2]).max()), abs(ngang) - 4.2)
        def vuong(q_, n_):
            if not 0 <= q_ <= s.p.dai: return True
            P = s.p.ven_duong(q_, n_, 0); z = s.mat_dat(P.x, P.y, P.z); g = s.p.duong(q_)[1] + goc; c, d = math.cos(g), math.sin(g)
            hop = BVHTree.FromPolygons([Vector((P.x + c * x - d * y, P.y + d * x + c * y, z + w)) for w in (.02, h) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            return any(hop.overlap(c_) for c_ in s.cay_rao)
        if not vuong(q, ngang): return q, ngang
        cho = sorted((math.hypot(a, b), a, b) for a in np.arange(-22, 23) * .1 for b in np.arange(-22, 23) * .1 if abs(ngang + b) >= ho - 1e-6 and (ngang + b) * ngang > 0)
        return next(((q + a, ngang + b) for _, a, b in cho if not vuong(q + a, ngang + b)), (q, ngang))

    def ne_doc(s, V, q, ngang, goc, r):
        """Bờ suối, mép vách dốc quá thì món chôn một bên: nhích tới chỗ bằng hơn trong vòng ba mét, không có thì để nguyên."""
        def lun(q_, n_):
            P = s.p.ven_duong(q_, n_, 0); z = [s.mat_dat(P.x + a * r, P.y + b * r, P.z) for a, b in ((0, 0), (.7, 0), (-.7, 0), (0, .7), (0, -.7))]; return z[0] - min(z), z[0] - P.z
        if lun(q, ngang)[0] <= .5: return q, ngang
        for _, a, b in sorted((math.hypot(a, b), a, b) for a in np.arange(-10, 11) * .3 for b in np.arange(-10, 11) * .3 if math.hypot(a, b) <= 3 and abs(ngang + b) >= 4.2 + min(r, abs(ngang) - 4.2) and (ngang + b) * ngang > 0):
            if 0 <= q + a <= s.p.dai: d, z = lun(q + a, ngang + b)
            else: continue
            if d < .3 and z > -1.5 and s.ne_rao(V, q + a, ngang + b, goc) == (q + a, ngang + b): return q + a, ngang + b
        return q, ngang

    def tren_mat_dat(s, q, ngang, r):
        P = s.p.ven_duong(q, ngang, 0)
        if abs(ngang) < 4.2: return P       # trên mặt đường
        z = [s.mat_dat(P.x + a * r, P.y + b * r, P.z) for a, b in ((0, 0), (.7, 0), (-.7, 0), (0, .7), (0, -.7))]; P.z = max(min(z), z[0] - .8); return P

    # ---- đặt
    def them(s, me, ten, P, goc, co, cha=None, q=None):
        """Đặt lưới me tại P (thế giới, hoặc theo cha), ghi sổ để cảnh báo."""
        import chung
        if len(s.vat) >= 80: raise ValueError('một phim đặt tối đa 80 đồ vật và tấm ảnh')
        o = chung.vat_the(me.name, me, s.p.cot if cha else s.bo(), cha, P, (0, 0, goc), (co,) * 3); s.tong += len(me.polygons); s.vat.append(dict(o=o, ten=ten, cha=cha, q=q)); return o

    def do_vat(s, ma, q, ngang, cao, co, xoay, theo):
        import bpy
        from mathutils import Vector
        me, ten = s.lay(ma, 'do_vat'); V = np.array([v.co[:] for v in me.vertices]); r = float(np.linalg.norm(V[:, :2], axis=1).max()) * co; h = float(V[:, 2].max()) * co
        if max(2 * r, h) > (12 if theo else 80): raise ValueError(f'{ten} to quá ({max(2 * r, h):.0f} m), giảm co')
        if theo is not None:      # gắn vào thân xe để nhún theo; toạ độ tính từ tâm xe trên mặt đất, s dương là phía trước
            than = _than(theo.xe); bpy.context.view_layer.update(); M = than.matrix_world.inverted() @ theo.xe.matrix_world; P = M @ Vector((ngang, -q, cao)); s.them(me, ten, P, xoay, co, than); s.vat[-1]['nv'] = theo
            return theo._vi_tri(0.)[0] + Vector((0, 0, cao + h / 2))
        if abs(ngang) >= 4.2 and cao < 1.2: q, ngang = s.ne_rao(V * co, q, ngang, xoay)
        D = V[V[:, 2] <= .1 * V[:, 2].max() + .02]
        if abs(ngang) >= 4.2 and cao < 1.2: ngang = s.len_cau(q, ngang, float(np.linalg.norm(D[:, :2], axis=1).max()) * co, ten)
        if 'PHO_Dat' in bpy.data.objects and 4.2 <= abs(ngang) < 9 and cao < .3:
            P = s.p.ven_duong(q, ngang, 0); z = [s.mat_dat(P.x + a, P.y + b, P.z) - P.z for a, b in ((math.cos(g) * x - math.sin(g) * y, math.sin(g) * x + math.cos(g) * y) for g in [s.p.duong(q)[1] + xoay] for x, y, _ in D[::max(1, len(D) // 60)] * co)]
            if min(z) < .06 and max(z) > .1 and max(z) < .4: s.nhac.append(f'{ten} ở mét {q:.0f}, ngang {ngang:g} nằm nửa dưới đường nửa trên vỉa hè: tăng |ngang| lên khoảng {abs(ngang) + .1 + max(0., 6.5 - min(abs(ngang + b) for b in (float(D[:, :2].min()) * co, float(D[:, :2].max()) * co))):.1f}')
        rd = min(float(np.linalg.norm(D[:, :2], axis=1).max()) * co, 3)
        if abs(ngang) >= 4.2 and cao < 1.2: q, ngang = s.ne_doc(V * co, q, ngang, xoay, rd)
        P = s.tren_mat_dat(q, ngang, rd); P.z += cao      # dò đất trong vùng chân, không theo tán cây
        _, g = s.p.duong(q); s.them(me, ten, P, g + xoay, co, q=q); return P + Vector((0, 0, h / 2))

    def tam_anh(s, ma, q, ngang, rong, cao, xoay):
        """Biển hai cột bên đường; vắt qua đường thì thành băng rôn treo cao, cột ở hai lề."""
        import bpy, chung
        from mathutils import Vector
        H, ten = s.lay(ma, 'hinh_anh'); cat = nen_trong(H); ti = H.shape[0] / H.shape[1]; rc = rong * ti
        if rc > 14: raise ValueError(f'{ten}: tấm ảnh cao tới {rc:.0f} m, giảm rong')
        qua = abs(ngang) - rong / 2 < 4.4; Pd = s.p.ven_duong(q, 0, 0); _, g = s.p.duong(q)
        if qua: day = max(6.2, cao or 0); P = s.p.ven_duong(q, ngang, 0); cot = [min(-7.6, ngang - rong / 2 - .25) - ngang, max(7.6, ngang + rong / 2 + .25) - ngang]
        else: day = 1.6 if cao is None else max(0., cao); P = s.tren_mat_dat(q, ngang, 1.); cot = [-rong * .32, rong * .32] if rong > 1.4 else [0.]; P.z = max(P.z, Pd.z - 6)
        V, F, M, U = [], [], [], []
        def hop(a, b, m):
            n = len(V); V.extend((x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])); F.extend([n + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))); M.extend([m] * 6); U.extend([(0, 0)] * 24)
        x0, x1, z0, z1, d, v = -rong / 2, rong / 2, day, day + rc, .05, min(.14, .03 * rong + .03)
        if cat:      # cắt theo hình: lưới chỉ gồm các ô có hình để bóng đổ cũng đúng dáng, cột đỡ dừng ngay dưới chỗ có hình
            v = 0.; m = H[..., 3] >= 128; c = max(H.shape[:2]) / 48; nx, nz = max(1, round(H.shape[1] / c)), max(1, round(H.shape[0] / c)); X, Z = np.linspace(0, H.shape[1], nx + 1).round().astype(int), np.linspace(0, H.shape[0], nz + 1).round().astype(int)
            for mat_sau in (0, 1):
                n = len(V); V.extend((x0 + X[i] / H.shape[1] * rong if not mat_sau else x1 - X[i] / H.shape[1] * rong, .015 if mat_sau else -.015, z1 - Z[j] / H.shape[0] * rc) for j in range(nz + 1) for i in range(nx + 1))
                for j in range(nz):
                    for i in range(nx):
                        if m[max(Z[j] - 1, 0):Z[j + 1] + 1, max(X[i] - 1, 0):X[i + 1] + 1].any():
                            o = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; F.append([n + q * (nx + 1) + p for p, q in o]); M.append(0); U.extend((X[p] / H.shape[1], 1 - Z[q] / H.shape[0]) for p, q in o)
            co_hinh = np.nonzero(m.any(0))[0]
            def cham_hinh(x):      # cột tại x: (x nằm dưới hình, mép dưới, mép trên của hình ở đó)
                i = co_hinh[np.abs((co_hinh + .5) / H.shape[1] * rong + x0 - x).argmin()]; r = np.nonzero(m[:, i])[0]; return (i + .5) / H.shape[1] * rong + x0, z1 - (r[-1] + 1) / H.shape[0] * rc, z1 - r[0] / H.shape[0] * rc
        else:
          for i, y in ((0, -d - .012), (1, d + .012)):      # hai mặt đều đọc xuôi
            n = len(V); a, b = (x0, x1) if i == 0 else (x1, x0); V.extend([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)]); F.append([n, n + 1, n + 2, n + 3]); M.append(0); U.extend([(0, 0), (1, 0), (1, 1), (0, 1)])
        for a, b in () if cat else (((x0 - v, -d - .05, z0 - v), (x1 + v, d + .05, z0)), ((x0 - v, -d - .05, z1), (x1 + v, d + .05, z1 + v)), ((x0 - v, -d - .05, z0), (x0, d + .05, z1)), ((x1, -d - .05, z0), (x1 + v, d + .05, z1)), ((x0, -d, z0), (x1, d, z1))): hop(a, b, 1)
        cr = .09 if not qua else .16
        for x in cot:
            if cat and not qua: x, z0_, _ = cham_hinh(x); cr = min(.05, .02 * rong + .015); hop((x - cr, -.01, z0_ - .02), (x + cr, .01, z0_ + .06 * rc), 2)      # que mỏng kẹp giữa hai mặt hình
            else: z0_ = z0
            Q = s.tren_mat_dat(q, ngang + x, .3) if qua else P; z = min(Q.z - P.z, 0) - .4; hop((x - cr, -cr, z), (x + cr, cr, (z1 + v + .25) if qua else z0_), 2)
        if qua and cat:
            a, b = cot; hop((a, -.05, z1 + .3), (b, .05, z1 + .4), 2)
            for x in (-rong * .25, rong * .25): x, _, z = cham_hinh(x); hop((x - .02, -.01, z - .03 * rc), (x + .02, .01, z1 + .3), 2)      # dây treo
        elif qua: a, b = cot; hop((a, -.05, z1 + v), (b, .05, z1 + v + .1), 2); hop((a, -.035, z0 - v - .07), (b, .035, z0 - v), 2)
        me = bpy.data.meshes.new(f'TamAnh_{ma}'); me.from_pydata(V, [], F); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.array(U, 'f4').ravel())
        for m in (vl_anh(ma, H, cat), chung.vat_lieu('TamAnh_vien', (.93, .95, .97), .5), chung.vat_lieu('TamAnh_cot', (.13, .33, .72), .45)): me.materials.append(m)
        me.polygons.foreach_set('material_index', np.array(M, 'i')); me.update(); s.them(me, ten, P, g + xoay, 1., q=q); return P + Vector((0, 0, (z0 + z1) / 2))

    # ---- xong cảnh: dọn cây cỏ mọc xuyên vật, soi va chạm
    def don_cho(s):
        """Cây, bụi, đồ nhỏ của bối cảnh nằm đúng chỗ đặt vật thì ẩn đi; vướng nhà thì nhắc."""
        import bpy
        vat = [v for v in s.vat if not v['cha'] and not v.get('don')]
        if not vat: return
        for v in vat: v['don'] = True
        bpy.context.view_layer.update(); lon = {o for o, _ in s.nen or ()}; ds = [o for o in bpy.data.collections['BOI_CANH'].all_objects if o.type == 'MESH' and not o.hide_render and o not in lon and not o.name.startswith(CAU) and max(o.dimensions[:2]) < 60]
        if not ds: return
        G = np.array([[*sum((np.array(c[:]) for c in o.bound_box), np.zeros(3)) / 8] for o in ds]); W = np.array([o.matrix_world for o in ds]); G = np.einsum('nij,nj->ni', W[:, :3, :3], G) + W[:, :3, 3]; R = np.array([o.dimensions.length / 2 for o in ds])
        for v in vat:
            P = s.diem(v); t, r = P.mean(0), np.linalg.norm(P - P.mean(0), axis=1).max()
            for i in np.nonzero(np.linalg.norm(G - t, axis=1) < R + r)[0]:
                o = ds[i]; B = np.array([c[:] for c in o.bound_box]); a, b = B.min(0), B.max(0); m = (a + b) / 2; k = np.array([.32, .32, .5]) if o.dimensions.z > 1.5 * .5 and max(o.dimensions[:2]) < 14 else np.array([.48, .48, .5]); q = (P - W[i, :3, 3]) @ np.linalg.inv(W[i, :3, :3]).T; trong = (np.abs(q - m) < (b - a) * k + 1e-3).all(1).mean()
                if trong < .01: continue
                if max(o.dimensions[:2]) < 14: o.hide_render = True
                elif trong > .05 and v.get('nha') is None: v['nha'] = True; s.nhac.append(f"{v['ten']} ở mét {v['q']:.0f} lấn vào nhà hoặc vách bên đường: đổi s hoặc ngang")

    def diem(s, v):
        """1500 điểm trên mặt vật, toạ độ thế giới (vật gắn xe: toạ độ so với xe ở giây 0)."""
        if 'diem' not in v:
            me = v['o'].data; me.calc_loop_triangles(); T = np.array([t.vertices[:] for t in me.loop_triangles]); V = np.array([x.co[:] for x in me.vertices]); M = np.array(v['o'].matrix_world); v['diem'] = _mau_mat(V, T, 1500)[0] @ M[:3, :3].T + M[:3, 3]
        return v['diem']

    def nhac_nguoi(s):
        """Diễn viên đứng lâu trùng chỗ hàng rào, cọc tiêu, hoặc ngoài thành cầu: chỉ nhắc, không dời."""
        import bpy
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        p = s.p; ds = [n for n in p.nv if getattr(n, 'la_nguoi', False) and not getattr(n, 'chuyen_xe', None)]
        if not ds or p._bc == 'phong': return []
        ra = []; Q = np.arange(0, p.dai + .1, 1.); tim = np.array([p.duong(float(q))[0][:] for q in Q]); s.mat_dat(*tim[0])
        if s.rao and s.cay_rao is None: s.cay_rao = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [f.vertices[:] for f in o.data.polygons]) for o in s.rao]
        for n in ds:
            K = n._do(); r = min(.16, .5 * float(K['hi'][0])); cao = float(K['hi'][2]); dem = {}; nho = {}
            for t in np.arange(0, p.giay, .25):
                P = n._vi_tri(float(t))[0]; i = int(((tim[:, :2] - P[:2]) ** 2).sum(1).argmin()); k = tuple(round(v, 2) for v in P)
                if k not in nho:
                    X = tim[i]; lech = float(np.hypot(*(np.array(P[:2]) - X[:2])))
                    vuong = any(c.find_nearest(Vector((P.x, P.y, P.z + h)), r)[0] is not None for c in (s.cay_rao or ()) if s.rao for h in (.35, .75) if h < cao)
                    hang = not vuong and lech > 4.2 and bool(s.cau) and P.z - s.mat_dat(P.x, P.y, float(X[2])) > 1.2 and P.z < X[2] + .6 or not vuong and 9 < lech < 16 and P.z < X[2] - 2.5 and 'PHO_Cau' in bpy.data.objects      # phố: ngoài thành cầu là sông
                    nho[k] = 'rao' if vuong else 'cau' if hang else None
                if nho[k]: dem.setdefault(nho[k], []).append((float(t), float(Q[i])))
            for k, d in dem.items():
                if len(d) < 3: continue      # chạy lướt qua thì thôi
                t, q = d[0]; ra.append(f'{n.ten} ở giây {t:.1f}, mét {q:.0f} ' + ('đứng trùng hàng rào hoặc cọc tiêu, rào xuyên qua người: đổi ngang hoặc s' if k == 'rao' else 'đứng ngoài thành cầu: bớt |ngang|'))
        return ra

    def canh_bao(s):
        """Lời nhắc khi vật chắn đường, bị xe đâm phải hoặc cắm vào thân xe. Gọi khi diễn xuất đã xong."""
        import bpy
        nguoi = s.nhac_nguoi()
        if not s.vat: return nguoi
        s.don_cho()
        sc = bpy.context.scene; cu = sc.frame_current; ra = nguoi + list(s.nhac); p = s.p
        gan, tam = {}, {v['o'] for v in s.vat}
        for n in p.nv: gan[n.ten, id(n)] = [o for o in n.xe.children_recursive if o.type == 'MESH' and o not in tam and not o.hide_render]
        try:
            sc.frame_set(1); hop = []
            for n in p.nv:
                I = np.linalg.inv(np.array(n.xe.matrix_world)); B = [np.array([c[:] for c in o.bound_box]) @ (I @ np.array(o.matrix_world))[:3, :3].T + (I @ np.array(o.matrix_world))[:3, 3] for o in gan[n.ten, id(n)]]; hop.append((n, np.concatenate(B).min(0), np.concatenate(B).max(0)) if B else None)
            hop = [h for h in hop if h]; qd = {id(n): [(t, *n._vi_tri(t)[:2]) for t in np.arange(0, p.giay + .01, .1)] for n, *_ in hop}
            for v in s.vat:
                if v['cha']:
                    n = v['nv']; k = _cam_vao(s.diem(v), gan[n.ten, id(n)])
                    noc = next((b[2] for m, _, b in hop if m is n), 0)
                    if k > .12: ra.append(f"{v['ten']} cắm vào thân {n.ten}: tăng cao (chỗ cao nhất của {n.ten} là {noc:.1f} m), hoặc đổi s, ngang")
                    continue
                P = s.diem(v); dam = None
                for n, a, b in hop:
                    for t, X, h in qd[id(n)]:
                        d = P - np.array(X)
                        if (d[:, 0]**2 + d[:, 1]**2).min() > 120: continue
                        L = np.stack([d[:, 0] * math.cos(h) + d[:, 1] * math.sin(h), -d[:, 0] * math.sin(h) + d[:, 1] * math.cos(h), d[:, 2]], 1)
                        if ((L > a + .06) & (L < b - .06)).all(1).any(): dam = n, t; break
                    if dam: break
                if dam: ra.append(f"{dam[0].ten} đâm vào {v['ten']} ở giây {dam[1]:.1f}: đổi lan của xe, hoặc đổi s, ngang của đồ vật")
                elif v['q'] is not None:
                    X, h = p.duong(v['q']); d = P - np.array(X); n_ = d[:, 0] * math.cos(h) + d[:, 1] * math.sin(h)
                    if ((np.abs(n_) < 4.2) & (d[:, 2] > .12) & (d[:, 2] < 4.5)).any(): ra.append(f"{v['ten']} ở mét {v['q']:.0f} nằm trên mặt đường, chắn lối xe chạy. Nếu không cố ý, đặt |ngang| lớn hơn")
        finally: sc.frame_set(cu)
        if s.tong > 400_000: ra.append('Cảnh có rất nhiều đồ vật nặng, dựng phim sẽ chậm hơn')
        return ra


def _than(xe):
    """Khối thân nhún theo đường: cha của ghế ngồi; không có thì chính xe."""
    g = next((o for o in xe.children_recursive if '_GHE' in o.name), None); return g.parent if g and g.parent else xe


def _cam_vao(P, vat):
    """Phần điểm của P nằm sâu trong các khối của xe hơn 8 cm."""
    from mathutils import Vector
    sau = np.zeros(len(P), bool); P = P[::3]; sau = sau[::3]
    for o in vat:
        M = o.matrix_world; I = M.inverted(); B = np.array([c[:] for c in o.bound_box]); a, b = B.min(0), B.max(0); Q = P @ np.array(I)[:3, :3].T + np.array(I)[:3, 3]
        for i in np.nonzero(~sau & ((Q > a) & (Q < b)).all(1))[0]:
            k, p, n, _ = o.closest_point_on_mesh(Vector(Q[i]))
            if k and (Vector(Q[i]) - p).dot(n) < 0 and (M @ p - M @ Vector(Q[i])).length > .08: sau[i] = True
    return float(sau.mean())


# ───────────────────────── lệnh ─────────────────────────
def main(a):
    v = a[0] if a else ''
    if v == 'nhap' and len(a) == 3: return nhap(a[1], os.path.abspath(a[2]))
    if v == 'nhap_nv' and len(a) == 3: return nhap(a[1], os.path.abspath(a[2]), 55000)      # nhân vật: giữ nhiều chi tiết hơn đồ vật
    if v == '_doc': _doc(*a[1:5]); return {}
    if v in ('anh', 'kiem') and len(a) == 2:
        d = os.path.abspath(a[1]); L = doc_luoi(os.path.join(d, 'luoi.npz')); c = {}
        if v == 'anh':
            try:
                with open(os.path.join(d, 'tn.json'), encoding='utf-8') as t: c = json.load(t).get('chinh')
            except (OSError, ValueError, AttributeError): pass
            chup(L, c, os.path.join(d, 'anh_moi.png')); os.replace(os.path.join(d, 'anh_moi.png'), os.path.join(d, 'anh.png'))
        return dict(goc=[max(.01, round(float(x), 3)) for x in np.ptp(L['V'], 0)], tam_giac=len(L['T']))
    raise LoiNhap('Lệnh không hợp lệ.')


if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr): o.reconfigure(encoding='utf-8', errors='replace')
    import traceback
    try: bao(buoc='xong', tin=main(sys.argv[1:]))
    except LoiNhap as e: bao(loi=str(e)); sys.exit(3)
    except MemoryError: bao(loi='Mô hình quá nặng với bộ nhớ của máy. Hãy dùng bản nhẹ hơn.'); sys.exit(3)
    except Exception: traceback.print_exc(); bao(loi='Không đọc được tệp này. Hãy thử xuất lại dạng .glb.'); sys.exit(3)
