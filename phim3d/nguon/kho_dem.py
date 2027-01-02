"""Kho đệm bối cảnh và nhân vật đã dựng: lần đầu dựng bằng mã rồi cất thành .blend, các lần sau nạp lại trong tích tắc.

    g = kho_dem.boi_canh(thanh_pho, col)      # như thanh_pho.dung(col)
    xe, thu = kho_dem.xe_thu('ho', col)       # như thu.dung_xe_thu
    xe = kho_dem.xe('bac_buyt', col)          # như xe_song.dung
    python nguon/kho_dem.py tat_ca            # dựng sẵn mọi thứ, dùng khi đóng gói

Kho nằm ở biến môi trường NTV_KHO_DEM (đặt 'tat' là không dùng kho), mặc định phim3d/.kho_dem.
Tên file: <món>-<khoá>-<tổng kiểm>.blend. Khoá băm từ mã nguồn liên quan và bản bpy: sửa mã là tự dựng lại.
Tổng kiểm băm từ nội dung file: file hỏng hay chép dở thì bỏ qua. Mọi trục trặc đều quay về dựng bằng mã.

Nạp hàng nghìn vật thể từ .blend chậm hơn dựng lại (bpy 5.3 mất 10-35 giây), nên vật thể đơn giản (cây, nhà...) chỉ
được ghi thành bảng số cạnh mesh; vật có cha, driver, đèn... thì cất nguyên trong .blend.
"""
import contextlib
import bpy, os, sys, re, json, time, glob, hashlib, tempfile
import numpy as np
GOC_NGUON = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC_NGUON)

PHIEN, BANG = 1, 'NTV_BANG'
MAC_DINH = os.path.join(os.path.dirname(GOC_NGUON), '.kho_dem')
BOI_CANH = {'duong_rung': 'rung', 'thanh_pho': 'pho'}
# Cột của bảng vật thể đơn giản; mọi thuộc tính khác phải đúng mặc định, không thì vật được cất nguyên.
SO = (('location', 3), ('rotation_euler', 3), ('scale', 3), ('color', 4)); CO = ('hide_render', 'visible_shadow')
BO_QUA = {'name', 'data', 'matrix_world', 'matrix_basis', 'matrix_local', 'matrix_parent_inverse', 'dimensions', 'active_material', 'rna_type',
          'tag', *(k for k, _ in SO), *CO}


def _bao(s): print('kho đệm:', s, file=sys.stderr, flush=True)


# ───────────────────────── khoá và file ─────────────────────────
def _nguon(ten, da=None):
    """File mã của một mô đun và mọi mô đun cùng thư mục mà nó nhập, theo thứ tự tên."""
    da = {} if da is None else da; f = os.path.join(GOC_NGUON, ten + '.py')
    if ten not in da and os.path.isfile(f):
        with open(f, 'rb') as t: da[ten] = t.read().replace(b'\r\n', b'\n')
        for m in re.findall(rb'^[ \t]*(?:from[ \t]+(\w+)[ \t]+import|import[ \t]+([\w, \t]+))', da[ten], re.M):
            for k in (m[0] or m[1]).decode().split(','): _nguon((k.split() or [''])[0], da)
    return da


_NPZ = []
def _bam_npz():
    """Băm một lần cho mọi tệp bộ phận xe mẫu."""
    if not _NPZ:
        h = hashlib.sha256()
        for f in sorted(glob.glob(os.path.join(glob.escape(GOC_NGUON), 'xe_*.npz'))):
            with open(f, 'rb') as t: h.update(t.read())
        _NPZ.append(h.digest())
    return _NPZ[0]


def _khoa(mo_dun):
    # không băm file này (nó nhập mọi mô đun): đổi cách cất thì tăng PHIEN
    h = hashlib.sha256(f'{PHIEN} {bpy.app.version_string} {sys.byteorder}'.encode())
    h.update(_bam_npz())      # bộ phận xe mẫu đổi thì phải dựng lại
    for k, v in sorted(_nguon(mo_dun).items()): h.update(f'\0{k} {len(v)}\0'.encode()); h.update(v)
    return h.hexdigest()[:16]


# Khoá tính ngay lúc nạp, trước khi các mô đun dựng được nhập; mã đổi giữa chừng thì không cất (xem lay).
KHOA = {k: _khoa(k) for k in ('duong_rung', 'thanh_pho', 'thu', 'xe_song', 'tu_tao_nv', 'nguoi', 'con_vat', 'may_moc')}


def _tong(f):
    with open(f, 'rb') as t: return hashlib.file_digest(t, 'blake2b').hexdigest()[:24]


def _kho(): return os.path.abspath(os.environ.get('NTV_KHO_DEM') or MAC_DINH)


def tat(): return os.environ.get('NTV_KHO_DEM', '').lower() in ('tat', '0')


def _tim(mon, khoa):
    """File nguyên vẹn của món, tìm cả ở kho mặc định (kho dựng sẵn khi đóng gói)."""
    for d in dict.fromkeys((_kho(), MAC_DINH)):
        for f in sorted(glob.glob(os.path.join(glob.escape(d), f'{mon}-{khoa}-*.blend'))):
            try:
                if _tong(f) == f[:-6].rsplit('-', 1)[1]: return f
                _bao(f'{os.path.basename(f)} bị hỏng, bỏ đi'); os.remove(f)
            except OSError: pass


def _don(d, mon, khoa):
    """Xoá bản cũ của món (mã nguồn đã đổi) và file tạm bỏ lại quá một ngày. File đang bị giữ thì để lần sau."""
    for f in os.listdir(d):
        p = os.path.join(d, f); m = re.fullmatch(r'(.+)-([0-9a-f]{16})-[0-9a-f]{24}\.blend', f)
        try:
            if (m and m[1] == mon and m[2] != khoa) or (f.startswith('tam_') and time.time() - os.path.getmtime(p) > 86400): os.remove(p)
        except OSError: pass


# ───────────────────────── cất ─────────────────────────
def _gia(o, k):
    v = getattr(o, k); return tuple(v) if hasattr(v, '__len__') and not isinstance(v, str) else v


def _cay(col, tru=()):
    """Cây bộ sưu tập dưới col: [tên, chỉ số cha (-1 là col), [vật thể]]."""
    ra = []
    def di(c, cha):
        i = len(ra); ra.append([c, cha, list(c.objects)])
        for x in c.children: di(x, i)
    for c in col.children:
        if c not in tru: di(c, -1)
    return ra


def _cat(tep, col, tru, vat_tru, them, the_gioi):
    """Ghi mọi thứ mới có trong col vào tep. them: thông tin trả về cùng món."""
    cay = [[None, -1, [o for o in col.objects if o not in vat_tru]]] + [[c, cha + 1 if cha >= 0 else -1, ds] for c, cha, ds in _cay(col, tru)]
    vat = list(dict.fromkeys(o for _, _, ds in cay for o in ds)); so = {o: i for i, o in enumerate(vat)}
    luoi = {}; dong, nguyen = [], []; mau = None
    try:
        for i, o in enumerate(vat):
            don = o.type == 'MESH' and o.parent is None and o.animation_data is None and not o.keys() and not o.modifiers and not o.constraints and not o.vertex_groups and all(s.link == 'DATA' for s in o.material_slots)
            if don:
                if mau is None:
                    mau = bpy.data.objects.new('NTV_MAU', o.data); tt = [p.identifier for p in mau.bl_rna.properties if not p.is_readonly and p.type != 'COLLECTION' and p.identifier not in BO_QUA]
                    chuan = [_gia(mau, k) for k in tt]
                don = all(_gia(o, k) == v for k, v in zip(tt, chuan))
            if don: luoi.setdefault(o.data, len(luoi)); dong.append(i)
            else: nguyen.append(i)
    finally:
        if mau: bpy.data.objects.remove(mau)
    b = bpy.data.collections.new(BANG)
    try:
        if b.name != BANG: raise RuntimeError('trùng tên bảng')
        b['tin'] = json.dumps(dict(them=them, cay=[[c and c.name, cha, len(ds)] for c, cha, ds in cay], ten=[o.name for o in vat], luoi=[m.name for m in luoi], nguyen=nguyen, the_gioi=the_gioi and the_gioi.name))
        # cất dạng byte float32: đúng từng bit, đọc nhanh
        b['o_dau'] = np.array([so[o] for _, _, ds in cay for o in ds], '<i4').tobytes()
        if dong:
            D = [vat[i] for i in dong]; b['dong'] = np.array([(i, luoi[vat[i].data], *(getattr(vat[i], k) for k in CO)) for i in dong], '<i4').tobytes()
            for k, _ in SO: b[k] = np.array([getattr(o, k)[:] for o in D], '<f4').tobytes()
        bpy.data.libraries.write(tep, {b, *luoi, *(vat[i] for i in nguyen), *([the_gioi] if the_gioi else [])}, path_remap='NONE', fake_user=False, compress=True)
    finally: bpy.data.collections.remove(b)


# ───────────────────────── nạp ─────────────────────────
def _nut_giong(a, b):
    """Hai cây nút giống hệt nhau, bỏ qua chỗ đặt nút trên màn hình."""
    def ta(t):
        for n in t.nodes:
            yield n.name, n.bl_idname, n.mute
            for p in n.bl_rna.properties:
                if not p.is_readonly and p.type in ('BOOLEAN', 'INT', 'FLOAT', 'ENUM', 'STRING') and p.identifier not in ('select', 'location', 'location_absolute', 'width', 'height', 'show_options', 'show_preview', 'show_texture', 'name', 'warning_propagation'): yield p.identifier, _gia(n, p.identifier)
            if hasattr(n, 'color_ramp'): yield n.color_ramp.interpolation, [(e.position, tuple(e.color)) for e in n.color_ramp.elements]
            yield [_gia(s, 'default_value') for q in (n.inputs, n.outputs) for s in q if hasattr(s, 'default_value')]
        yield sorted((l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in t.links)
    return list(ta(a)) == list(ta(b))


def _gop_vat_lieu(ten, ds):
    """Vật liệu dùng chung (cao su, thép...) đã có trong cảnh thì dùng lại như chung.vat_lieu, khỏi nhân đôi."""
    for t, m in zip(ten, ds):
        cu = bpy.data.materials.get(t) if m.name != t else None
        if cu and not any(x.animation_data and x.animation_data.drivers for k in (m, cu) for x in (k, k.node_tree) if x) and _nut_giong(m.node_tree, cu.node_tree):
            m.user_remap(cu); bpy.data.materials.remove(m)


def _con(x):
    try: return bool(x.name)
    except ReferenceError: return False


def _nap(tep, col):
    """Nạp món vào col, trả về (thông tin, {tên lúc cất: vật thể})."""
    cu = set(bpy.data.libraries); moi = []; d = bpy.data
    try:
        with d.libraries.load(tep, link=False) as (a, b):
            if list(a.collections).count(BANG) != 1: raise ValueError('thiếu bảng')
            b.collections = [BANG]; b.objects = a.objects; b.meshes = a.meshes; b.worlds = a.worlds; b.materials = a.materials
            ten_vat, ten_luoi, ten_tg, ten_vl = list(a.objects), list(a.meshes), list(a.worlds), list(a.materials)      # b.* sẽ bị thay bằng vật thật
        moi += [x for q in (b.collections, b.objects, b.meshes, b.worlds, b.materials) for x in q if x]
        B = b.collections[0]; tin = json.loads(B['tin']); doc = lambda k, t: np.frombuffer(B[k], t) if k in B else np.zeros(0, t)
        if None in (*b.objects, *b.meshes, *b.materials, *b.worlds): raise ValueError('thiếu dữ liệu')
        luoi = dict(zip(ten_luoi, b.meshes)); luoi = [luoi[t] for t in tin['luoi']]; san = dict(zip(ten_vat, b.objects))
        ten = tin['ten']; vat = [None] * len(ten)
        for i in tin['nguyen']: vat[i] = san[ten[i]]
        cot = [doc(k, '<f4').reshape(-1, n).tolist() for k, n in SO]; tao = d.objects.new; trang = [1.] * 4
        for (i, l, an, bong), vt, xoay, ti, mau in zip(doc('dong', '<i4').reshape(-1, 2 + len(CO)).tolist(), *cot):
            o = vat[i] = tao(ten[i], luoi[l]); moi.append(o); o.location = vt; o.rotation_euler = xoay; o.scale = ti
            if mau != trang: o.color = mau
            if an: o.hide_render = True
            if not bong: o.visible_shadow = False
        if None in vat: raise ValueError('thiếu vật thể')
        cay, k, od = [], 0, doc('o_dau', '<i4').tolist()
        if len(od) != sum(n for _, _, n in tin['cay']): raise ValueError('bảng sai')
        for t, cha, n in tin['cay']:
            if t is None: c = col
            else: c = d.collections.new(t); moi.append(c); (cay[cha] if cha >= 0 else col).children.link(c)
            cay.append(c); lk = c.objects.link
            for i in od[k:k + n]: lk(vat[i])
            k += n
        tg = dict(zip(ten_tg, b.worlds)).get(tin['the_gioi'])
        if tg: bpy.context.scene.world = tg
        d.collections.remove(B)
        _gop_vat_lieu(ten_vl, b.materials)
        return tin['them'], dict(zip(ten, vat))
    except Exception:
        # gỡ sạch phần nạp dở để dựng lại từ đầu không bị trùng tên
        try: d.batch_remove([x for x in moi if _con(x)])
        finally: d.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True); raise
    finally:
        for l in set(d.libraries) - cu: d.libraries.remove(l)


# ───────────────────────── một món ─────────────────────────
def _ten_trung(truoc):
    """Những thứ mới dựng bị Blender đổi tên vì trùng thứ có sẵn trong cảnh (hai con cùng mẫu khác màu): [(kho, thứ mới, tên gốc)]."""
    return [(kho, x, x.name.rsplit('.', 1)[0]) for kho, cu in truoc.items() for x in getattr(bpy.data, kho) if x.name not in cu and re.search(r'\.\d{3,}$', x.name) and x.name.rsplit('.', 1)[0] in cu]


@contextlib.contextmanager
def _tra_ten_goc(truoc, tin):
    """Trong lúc cất: thứ mới mang đúng tên gốc, như khi dựng nó ở cảnh trống; cất xong trả tên cũ cho cả hai bên."""
    ds = sorted(_ten_trung(truoc), key=lambda v: (v[0], v[2], len(v[1].name), v[1].name)); chu = json.dumps(tin, default=str); tam, moi, dat = [], [], set()
    for _, x, goc in ds:
        if x.name in chu: raise RuntimeError(f'cảnh đã có {goc}')      # thông tin cất kèm có ghi tên đã đổi
    try:
        for kho, x, goc in ds:
            n = 0; ten = goc      # con có hai cái khuy thì ở cảnh trống là khuy, khuy.001
            while (kho, ten) in dat: n += 1; ten = f'{goc}.{n:03d}'
            dat.add((kho, ten)); moi.append((x, x.name, ten)); cu = getattr(bpy.data, kho).get(ten)
            if cu: tam.append((cu, ten))
        for i, (o, _) in enumerate([*tam, *((x, 0) for x, *_ in moi)]): o.name = f'NTV_tam_{i}'
        for x, _, ten in moi: x.name = ten
        yield
    finally:
        for i, (x, *_) in enumerate(moi): x.name = f'NTV_tra_{i}'
        for cu, ten in tam: cu.name = ten
        for x, sau, _ in moi: x.name = sau


def lay(mon, mo_dun, col, dung_moi, the_gioi=False, them='', ten_rieng=('objects', 'collections', 'meshes', 'materials')):
    """dung_moi() -> (thông tin ghi được bằng json, [vật thể trả về]). Trả về đúng hai thứ đó, từ kho hoặc dựng mới.
    them: chuỗi quyết định thêm hình dáng món (công thức của món tự tạo), nằm trong khoá cùng mã nguồn."""
    if tat(): return dung_moi()
    f = None
    try:
        khoa = goc_khoa = KHOA[mo_dun]
        if them: khoa = hashlib.sha256(f'{khoa}\0{them}'.encode()).hexdigest()[:16]
        f = _tim(mon, khoa)
        if f: t, vat = _nap(f, col); return t['tin'], [vat[k] for k in t['goc']]
    except Exception as e:
        _bao(f'không nạp được {mon}, dựng lại bằng mã ({type(e).__name__}: {e})')
        try: f and os.remove(f)      # để bản dựng lại được cất thay, không thì lần nào cũng chậm
        except OSError: pass
    tru, vat_tru = set(col.children), set(col.objects); truoc = {k: {x.name for x in getattr(bpy.data, k)} for k in ten_rieng}
    tin, goc = dung_moi(); tam = None
    try:
        if _khoa(mo_dun) != goc_khoa: raise RuntimeError('mã nguồn vừa đổi')
        d = _kho(); os.makedirs(d, exist_ok=True); h, tam = tempfile.mkstemp('.blend', 'tam_', d); os.close(h)
        with _tra_ten_goc(truoc, tin): _cat(tam, col, tru, vat_tru, dict(tin=tin, goc=[o.name for o in goc]), bpy.context.scene.world if the_gioi else None)
        if not _tim(mon, khoa): os.chmod(tam, 0o644); os.replace(tam, os.path.join(d, f'{mon}-{khoa}-{_tong(tam)}.blend')); _don(d, mon, khoa)
    except Exception as e: _bao(f'chưa cất được {mon} ({type(e).__name__}: {e})')
    finally:
        for q in (tam, tam and tam + '1'):
            try: q and os.path.exists(q) and os.remove(q)
            except OSError: pass
    return tin, goc


def boi_canh(b, col):
    """Như b.dung(col). Chỉ bối cảnh trong kho gốc mới được đệm."""
    ten = getattr(b, '__name__', None)
    if ten not in BOI_CANH or os.path.dirname(os.path.abspath(b.__file__)) != GOC_NGUON: return b.dung(col)
    fn = []
    def dung(): g = dict(b.dung(col)); fn.append(g.pop('duong')); return g, []
    g, _ = lay(BOI_CANH[ten], ten, col, dung, True); return {'duong': fn[0] if fn else b.duong, **g}


def thu(ten, col, mat_do=1.):
    """Như thu.dung_thu."""
    import thu as T
    tran = '_khong_long' if T.BO_LONG and T.THU[ten]().long else ''      # cờ BO_LONG đổi kết quả nên phải nằm trong tên món
    return lay(f'thu_{ten}_{float(mat_do):g}{tran}', 'thu', col, lambda: (0, [T.dung_thu(ten, col, mat_do)]))[1][0]


def xe_thu(ten, col, mat_do=1.):
    """Như thu.dung_xe_thu: gầm và thú cất riêng để thú còn ngồi được lên xe khác."""
    import thu as T
    root, ghe = lay(f'gam_{ten}', 'thu', col, lambda: (0, list(T.dung_gam(T.THU[ten](), col))))[1]
    t = thu(ten, col, mat_do); T.gan_ngoi(t, root, ghe); return root, t


def xe(ten, col):
    """Như xe_song.dung."""
    import xe_song as X
    if ten.startswith('quai_'): return X.dung(ten, col)      # xe quái vật nạp thẳng từ npz dưới 1 giây, cất thêm .blend chỉ nặng gói
    return lay(f'xe_{ten}', 'xe_song', col, lambda: (0, [X.dung(ten, col)]))[1][0]


def khoang(ten, col):
    """Xe cũ bản khoét rỗng cabin cho người ngồi (len_xe.py)."""
    import len_xe as L
    return lay(f'xe_{ten}_khoang', 'xe_song', col, lambda: (0, [L._dung_khoang(ten, None, col)]))[1][0]


def _trong_so(o):
    """{xương: trọng số từng đỉnh} đọc từ nhóm đỉnh."""
    ten = [q.name for q in o.vertex_groups]; W = np.zeros((len(ten), len(o.data.vertices)))
    for v in o.data.vertices:
        for q in v.groups: W[q.group, v.index] = q.weight
    return dict(zip(ten, W))


def nhan_vat(mo_dun, ct, col, them=''):
    """Như <mo_dun>.dung(ct, col) của người, con vật, robot và đồ vật: trọng số da cất thành nhóm đỉnh, lúc nạp thì đọc lại."""
    import importlib, thu as T
    m = importlib.import_module(mo_dun); giu = []
    def dung():
        r = m.dung(ct, col); giu.append(r); g = [o for o, _ in r['da']]+[o for o, _ in r['cung']]; g += [] if r['mat'] in g else [r['mat']]; tin = {}
        for k, v in r.items():
            if k in ('da', 'cung', 'mat'): continue
            v = {a: [float(x) for x in b] for a, b in v.items()} if k == 'khop' else v
            try: tin[k] = json.loads(json.dumps(v, default=float))
            except (TypeError, ValueError): pass
        tin['_ghep'] = [[len(r['da']), [k for _, k in r['cung']], g.index(r['mat'])]]
        for o, w in r['da']:
            o.vertex_groups.clear()
            for k, u in w.items():
                q = o.vertex_groups.new(name=k); u = np.round(np.asarray(u, float), 4)
                for x in np.unique(u[u > 0]): q.add(np.nonzero(u == x)[0].tolist(), float(x), 'REPLACE')
        r['da'] = [(o, _trong_so(o)) for o, _ in r['da']]      # dùng đúng số đã làm tròn như khi đọc từ kho: dựng bằng mã hay nạp ra đều giống từng byte
        return tin, g
    chu = json.dumps([ct, m.MAU.get(ct)] if isinstance(ct, str) and isinstance(getattr(m, 'MAU', None), dict) else ct, ensure_ascii=False, sort_keys=True, default=str)+them+str(T.BO_LONG); ma = re.sub(r'\W+', '_', str(ct if isinstance(ct, str) else ct.get('ma') or ct.get('ten') or 'nv').encode('ascii', 'ignore').decode())[:24]
    tin, g = lay(f'nv_{mo_dun}_{ma}', mo_dun, col, dung, them=chu, ten_rieng=('objects', 'collections'))      # lưới, chất liệu tên chung ('dom', 'MM_CauMat'...) có đuôi .001 cũng không sao, không chỗ nào gọi theo tên
    if giu: return giu[0]
    nd, kc, im = tin.pop('_ghep')[0]; da = []
    for o in g[:nd]: da.append((o, _trong_so(o)))
    return {**tin, 'khop': {k: tuple(v) for k, v in tin['khop'].items()}, 'da': da, 'cung': list(zip(g[nd:nd+len(kc)], kc)), 'mat': g[im]}


def tat_ca():
    """Dựng sẵn mọi món còn thiếu. Trả về số món không cất được."""
    import importlib, thu as T, xe_song as X, khoang_xe as KX
    from chung import canh_moi, bo_suu_tap
    if tat(): _bao('NTV_KHO_DEM đang tắt kho'); return 1
    mon = [(k, m, lambda c, m=m: boi_canh(importlib.import_module(m), c)) for m, k in BOI_CANH.items()]
    def dat(co, f): T.BO_LONG = co; f()
    for k in T.THU:
        mon += [(f'gam_{k}', 'thu', lambda c, k=k: xe_thu(k, c)), (f'thu_{k}_1', 'thu', lambda c, k=k: thu(k, c))]
        if T.THU[k]().long: mon.append((f'thu_{k}_1_khong_long', 'thu', lambda c, k=k: dat(True, lambda: thu(k, c))))
    mon += [(f'xe_{k}', 'xe_song', lambda c, k=k: xe(k, c)) for k in X.XE if not k.startswith('quai_')]+[(f'xe_{k}_khoang', 'xe_song', lambda c, k=k: khoang(k, c)) for k in KX._MO]; tong = hong = 0
    for k, m, f in mon:
        t = time.time(); khoa = KHOA[m]; co = _tim(k, khoa)
        if not co: canh_moi(); T.BO_LONG = False; f(bo_suu_tap('KHO')); co = _tim(k, khoa)
        n = os.path.getsize(co) if co else 0; tong += n; hong += not co; print(f'{k:16}{n/1e6:7.1f} MB{time.time()-t:7.1f} giây' if co else f'{k:16} KHÔNG CẤT ĐƯỢC', flush=True)
    print(f'{len(mon)-hong}/{len(mon)} món, {tong/1e6:.1f} MB trong {_kho()}'); return hong


if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr): o.reconfigure(encoding='utf-8', errors='replace')
    if sys.argv[1:] != ['tat_ca']: sys.exit('Dùng: python kho_dem.py tat_ca')
    sys.exit(1 if tat_ca() else 0)
