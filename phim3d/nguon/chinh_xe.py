"""Chỉnh xe đạp, xe tay ga cho vừa người lái thấp bé, như chỉnh xe thật cho trẻ em.

Người lái vừa xe thì không đụng gì: xe không người lái và xe người lớn lái giữ nguyên từng đỉnh.
Xe đạp: yên hạ xuống, đưa tới trước; đùi đĩa ngắn lại; bàn đạp lót guốc. Chân quá ngắn (em bé, chim, gấu) thì lắp thêm trục bàn đạp trẻ em phía trên trục cũ.
Hai xe: ghi đông thu hẹp, kéo về gần bằng cổ nối; người lái ngồi giữa yên chứ không trôi khỏi mũi yên.
Một xe cả phim chỉ chỉnh một kiểu, theo người lái nhỏ nhất.
Người ngồi sau chân ngắn không tới gác chân: lắp thêm đôi gác chân trẻ em vừa tầm, để gối gập, ngồi hẳn trên yên.
"""
import json, math
import numpy as np
from mathutils import Vector
import tuong_tac as TT, xe_hai_banh as HB

pi2 = math.pi/2
TAM = .5      # gốc nút THAN cao hơn mặt đất bấy nhiêu
GUOC_MAX = .06


class SoDo:
    """Số đo người lái, mét ngoài đời."""
    def __init__(s, th, co):
        P = th.P; s.L, s.nua, s.bung, s.chan, s.mc = (co*v for v in (TT.tay_day(th), TT.nua_vai(th), TT.bung_truoc(th), sum(th.chan['P']), P['co_chan_P'][2])); dh = TT.day_hong(th)
        s.om = dh < 0      # hông khối ôm trùm mặt yên (robot)
        s.vai, s.hang, s.hx = co*(TT.cao_vai(th)-P['hong'][2]+dh), co*(P['hang_P'][2]-P['hong'][2]+dh), co*abs(P['hang_T'][0])


def _thieu_chan(d, y, z, c, r, x):
    """Chân còn thiếu mấy mét ở điểm xa nhất của vòng đạp: hông (y, z), tâm vòng của cổ chân c, bán kính r."""
    return math.hypot(math.hypot(y-c[0], z-c[1])+r, max(0., x-d.hx))-.985*d.chan


def can_chinh(kieu, c, N, d):
    """Người này ngồi xe để nguyên có hụt tay, hụt chân, tụt khỏi yên không. N: dáng ngồi đã giải trên xe để nguyên."""
    y = float(N['goc'][1]); truoc = c['ngoi'][1]-y
    if N['hut'] > .02 or truoc > (.12 if kieu == 'xe_dap' else .07): return True
    B = HB.BAN_DAP; return kieu == 'xe_dap' and _thieu_chan(d, y, N['z']+d.hang, (c['chan'][1], c['chan'][2]+d.mc), B['dai'], B['x']) > .02


def tinh(kieu, c, d):
    """Cỡ xe hợp với người lái: dict(yen=(y, z) giữa mặt yên, tam, dai: trục và dài đùi đĩa, guoc, x: bàn đạp, hep: bề ngang ghi đông, lai=(dy, dz), rieng: có trục trẻ em)."""
    q = dict(kieu=kieu, rieng=False); tx, ty, tz = c['tay'][1:4]
    if kieu == 'xe_dap':
        B = HB.BAN_DAP; r = min(B['dai'], .2*d.chan); x = B['x']; lui = .16*d.chan+.01; day = B['z']+.012+d.mc
        xa = math.sqrt(max((.965*d.chan)**2-max(0., x-d.hx)**2, .01))-r; z = min(c['ngoi'][2], day+xa*.985-d.hang); ys = .12+.06*float(np.clip((z-.69)/.058, 0, 1)); guoc = 0.
        if z < .69: guoc, z = .69-z, .69
        q.update(yen=(ys, z), tam=(B['y'], B['z']), dai=r, guoc=guoc, x=x, lui=.04)
        if guoc > GUOC_MAX:      # trục bàn đạp trẻ em
            ys, z, x = .045, .625, .125; r = float(np.clip(.25*d.chan, .035, .085)); xa = math.sqrt(max((.965*d.chan)**2-max(0., x-d.hx)**2, .002))-r
            q.update(rieng=True, yen=(ys, z), dai=r, guoc=0., x=x, lui=.035, tam=(ys-.035-max(.045, .25*d.chan), max(.40+r, z+d.hang-d.mc-.012-xa*.97)))
        if d.om and not q['rieng']: q['yen'] = (q['yen'][0]+.04, q['yen'][1]); q['lui'] += .04      # lùi yên cho mũi yên khỏi thò ra trước hông
        q['lui_chan'] = min(.08, lui); y = q['yen'][0]-q['lui']
    else: y, z = .05, c['ngoi'][2]; q.update(yen=(y, z), lui=0.)
    q['hep'] = float(np.clip((d.nua+.10)/tx, .72, 1.)); hx = tx*q['hep']
    tay_z = min(tz, max(z+.60*d.vai, z+.17)); dz = z+d.vai-tay_z; toi = math.sqrt(max((.90*d.L)**2-dz*dz-max(0., hx-d.nua)**2, .0))-.20*hx
    q['lai'] = [max(0., y-toi-ty-.10), tay_z-tz]; q['gan'] = y-d.bung*.6-.055-ty; q['lai'][0] = max(0., min(q['lai'][0], q['gan'])); return q


def ghe(c, q, d):
    """Số đo chỗ lái sau khi chỉnh, cùng khuôn với Xe.cho_ngoi."""
    y = q['yen'][0]-q['lui']; z = q['yen'][1]; loai, tx, ty, tz, truc, nga, he = c['tay']; ey, ez = q['lai']
    c = {**c, 'ngoi': (0, y, z), 'truot': (0., 0.), 'tay': (loai, tx*q['hep'], ty+ey, tz+ez, (truc[0], truc[1]+ey, truc[2]+ez), nga, he)}
    if q['kieu'] == 'xe_dap': c.update(chan=(q['x'], q['tam'][0]+q['lui_chan'], q['tam'][1]+.012+q['guoc']), dai_dap=q['dai'], yen=.09 if not q['rieng'] else .07)
    else:      # chân không tới sàn thì gập gối ở mép yên, buông xuống trước thân xe
        x, san = c['chan'][0], c['chan'][2]; yc = -.15; dz = math.sqrt(max((.93*d.chan)**2-(y-yc)**2-max(0., x-d.hx)**2, .0)); c['chan'] = (x, yc, max(san, z+d.hang-dz-d.mc))
    return c


def _duoi(o, t): return o.name.split('.')[0].endswith('_'+t)


def _mesh_rieng(s, o):
    """Mesh riêng của chiếc xe này để sửa đỉnh, xe khác cùng mẫu không đổi theo."""
    s.append((o, o.data)); o.data = o.data.copy(); n = len(o.data.vertices); v = np.empty(n*3, 'f'); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3).astype(float)


def _ghi(o, V): o.data.vertices.foreach_set('co', V.astype('f').ravel()); o.data.update()


def tra_lai(xe):
    """Trả xe về nguyên bản."""
    import bpy
    x = xe.__dict__.pop('_chinh', None)
    if not x: return
    for o, m in x['mesh']: r = o.data; o.data = m; bpy.data.meshes.remove(r)
    for o, vt, co in x['cho']: o.location, o.scale = vt, co
    for o in x['them']: bpy.data.objects.remove(o)


def _bo_cum(o, V, trong):
    """Xoá các mảnh rời nằm trọn trong vùng trong(V)."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); g = trong(V); da = set(); xoa = []
    for v in b.verts:
        if v.index in da or not g[v.index]: continue
        cum, ngan = [], [v]; da.add(v.index)
        while ngan:
            w = ngan.pop(); cum.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in da: da.add(u.index); ngan.append(u)
        if all(g[w.index] for w in cum): xoa += cum
    bmesh.ops.delete(b, geom=xoa, context='VERTS'); b.to_mesh(o.data); b.free(); return len(xoa)


def dat(xe, q):
    """Dời các phần của xe theo cỡ q."""
    import xe_song as X
    from xe_song import Gom, ong, cong, hop, A
    tra_lai(xe); ds = list(xe.xe.children_recursive); tim = lambda t: next(o for o in ds if _duoi(o, t)); th, ct = tim('THAN'), tim('CHITIET'); col = ct.users_collection[0]; luu = xe._chinh = dict(q=q, mesh=[], cho=[], them=[]); ten = ct.name.split('.')[0][:-7]
    vl = lambda t, du=0: next((m for m in ct.data.materials if m and m.name.split('.')[0].endswith('_'+t)), ct.data.materials[du])
    def nho(o): luu['cho'].append((o, o.location.copy(), o.scale.copy())); return o
    def xong(G, t, cha, goc=(0, 0, 0)): luu['them'].append(G.xong(f'{ten}{t}', col, cha, goc))
    # ghi đông: cả trục quay dời về phía người lái, cổ nối đứng yên theo khung
    ey, ez = q['lai']; l = nho(tim('TRUCLAI0')); l.location = l.location+Vector((0, ey, ez)); m = tim('TAYLAI0_LUOI'); V = _mesh_rieng(luu['mesh'], m)
    k = np.clip((np.abs(V[:, 0])-.03)/.05, 0, 1)*np.clip((.16-V[:, 2])/.10, 0, 1); V[:, 0] *= 1-(1-q['hep'])*k; _ghi(m, V)      # gương giữ nguyên bề ngang cho khỏi vướng mặt
    G, n = Gom(), json.loads(xe.xe['cho_ngoi'])['lai']['tay']; truc, nga = n[4], math.radians(n[5]); doc = A(0, math.cos(nga), math.sin(nga)); c0 = A(*truc); e = A(0, ey, ez)
    if math.hypot(ey, ez) > .01:
        day, r = (.10, .017) if q['kieu'] == 'xe_dap' else (.13, .026); a, b = c0-doc*(day-.02), c0+e-doc*(day-.03); G.them(ong([a-doc*.03, a, b], r), vl('crom')); G.them(ong([b-doc*.022, b+doc*.022], r+.008), vl('crom'))
    if q['kieu'] != 'xe_dap': G.v and xong(G, 'CO_NOI', th, (0, 0, TAM)); return
    # yên
    c = json.loads(xe.xe['cho_ngoi'])['lai']['ngoi']; y, z = q['yen']; o = nho(tim('YEN')); co = .82 if q['rieng'] else 1.; o.scale = (co,)*3; o.location = (0, y-c[1]*co, z-c[2]*co-TAM)
    V = _mesh_rieng(luu['mesh'], ct); _bo_cum(ct, V, lambda V: (np.abs(V[:, 0]) < .09) & (V[:, 1] > .18) & (V[:, 1] < .345) & (V[:, 2] > .630-TAM) & (V[:, 2] < .722-TAM))
    B = HB.BAN_DAP; u = .72 if q['rieng'] else .93; p = A(0, B['y']+.165*u, B['z']+.35*u); d = A(0, y+.01, z-.035); G.them(ong(cong([p, p+A(0, -.02, .03) if not q['rieng'] else p+A(0, -.03, .004), (p+d)/2+A(0, .012, -.004), d], 16), .015), vl('crom')); G.them(hop((.035, .05, .007), .006, tuple(d-A(0, 0, .016))), vl('crom'))
    # đùi đĩa, bàn đạp
    Cy, Cz = q['tam']; r, x = q['dai'], q['x']; dd = nho(tim('DUIDIA')); dd.location = (0, Cy, Cz-TAM); m = tim('DUIDIA_LUOI'); V = _mesh_rieng(luu['mesh'], m); tay = np.abs(V[:, 0]) > .09
    V[tay, 1] *= r/B['dai']; V[tay, 0] -= np.sign(V[tay, 0])*(B['x']-x)
    if q['rieng']: V[~tay, 1:] *= .36
    _ghi(m, V)
    for sg, t in ((1, 'T'), (-1, 'P')):
        b = nho(tim('BANDAP_'+t)); b.location = (sg*x, -sg*r, 0)
        if q['rieng']: b.scale = (.85,)*3
        if q['guoc'] > .004: g = Gom(); h = q['guoc']; g.them(hop((.034, .029, h/2), min(.006, h*.45), (0, 0, .011+h/2)), vl('ke')); xong(g, f'GUOC_{t}', b)
    if q['rieng']:      # ống đỡ, trục và hộp xích con nối xuống trục cũ
        C = A(0, Cy, Cz); b = A(0, B['y'], B['z']); G.them(ong([b, C], .016), vl('khung')); G.them(ong([C-A(.074, 0, 0), C+A(.074, 0, 0)], .017), vl('crom'))
        g = math.atan2(C[2]-b[2], C[1]-b[1]); vong = lambda c, r, a: np.c_[c[1]+r*np.cos(a), c[2]+r*np.sin(a)]; a = np.linspace(-pi2, pi2, 12); G.them(HB._tam_yz(np.r_[vong(C, .044, g+a), vong(b, .050, g+math.pi+a)], .052, .067, .004), vl('ke'))
    xong(G, 'BO_TRE_EM', th, (0, 0, TAM))


def vua(nv, xe, c, giai):
    """Chỉnh xe cho người lái nv nếu cần; trả về số đo chỗ lái để dùng. giai(c) là dáng ngồi của nv ở chỗ c."""
    import len_xe as LX
    kieu = LX._kieu(xe); cu = getattr(xe, '_chinh', None); N = giai(c); d = SoDo(nv._than_tt, N['f']*nv.co); q = None
    if can_chinh(kieu, c, N, d):
        q = tinh(kieu, c, d); q.update(tam_voc=float(d.chan+d.L), nguoi=nv); tot = None
        for _ in range(14):      # còn hụt thì kéo ghi đông gần thêm, tới sát bụng thì thôi
            h = giai(ghe(c, q, d))['hut']
            if tot is None or h < tot[0]-.001: tot = h, list(q['lai'])
            if h <= .008 or q['lai'][0] >= q['gan']: break
            q['lai'][0] = min(q['gan'], q['lai'][0]+.02)
        q['lai'] = tot[1]
    if cu and (q is None or cu['q']['tam_voc'] <= q['tam_voc']): q = cu['q']      # xe đã chỉnh cho người nhỏ hơn thì giữ
    elif q: dat(xe, q)
    return ghe(c, q, d) if q else c


def gac_sau(nv, xe, ten, c):
    """Người ngồi sau chân chưa tới chỗ gác thì duỗi thẳng đơ như đứng: trả về chỗ ngồi có gác chân cao vừa tầm (gối gập), xe hai bánh thì lắp thêm đôi gác đó."""
    import len_xe as LX
    d = SoDo(nv._than_tt, nv.co); l = d.chan; y, H = c['ngoi'][1], c['ngoi'][2]+d.hang; cx, cy, cz = c['chan']
    if math.dist((d.hx, y, H), (cx, cy, cz+d.mc)) <= .90*l: return c
    V = []; I = np.linalg.inv(np.array(xe.xe.matrix_world))
    for o in xe.xe.children_recursive:
        if o.type == 'MESH' and not o.hide_render: v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); M = I @ np.array(o.matrix_world); V.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3])
    V = np.concatenate(V); yf = y-.42*l; x = d.hx
    for _ in range(4):      # bàn chân, ống chân nằm ngoài thân xe; chân choãi ra bao nhiêu thì gác cao lên bấy nhiêu
        z = H-math.sqrt(max((.77*l)**2-(y-yf)**2-(x-d.hx)**2, (.3*l)**2)); g = (np.abs(V[:, 1]-yf+.03) < .07) & (V[:, 2] > z-.02) & (V[:, 2] < z+.45*l); rong = float(np.abs(V[g, 0]).max()) if g.any() else 0.
        x = min(max(d.hx, rong+.045), d.hx+.62*l)
    z = H-math.sqrt(max((.77*l)**2-(y-yf)**2-(x-d.hx)**2, (.3*l)**2)); san = z-d.mc; c = {**c, 'chan': (x, yf, san)}
    if LX._kieu(xe) in LX.HAI_BANH: _dung_gac(xe, LX._kieu(xe), ten, x, yf, san, rong)
    return c


def _dung_gac(xe, kieu, ten, x, y, z, rong):
    from xe_song import Gom, ong, cong, hop
    nho = xe.__dict__.setdefault('_gac_sau', [])
    if any(math.dist(q, (x, y, z)) < .04 for q in nho): return
    nho.append((x, y, z)); ds = list(xe.xe.children_recursive); ct = next(o for o in ds if _duoi(o, 'CHITIET')); th = next(o for o in ds if _duoi(o, 'THAN')); G = Gom(); vl = lambda t: next((m for m in ct.data.materials if m and m.name.split('.')[0].endswith('_'+t)), ct.data.materials[0])
    day = z-.018; trong = (.085, .50, .678) if kieu == 'xe_dap' else (max(.05, rong-.05), y-.03, day)
    G.them(ong(cong([trong, ((trong[0]+x)/2+.01, (trong[1]+y-.03)/2, day+(trong[2]-day)*.35), (x-.02, y-.03, day), (x+.035, y-.03, day)], 16), .010), vl('crom'), True); G.them(hop((.036, .045, .008), .005, (x, y-.03, z-.009)), vl('nhua' if kieu == 'xe_dap' else 'cao_su'), True)
    G.xong(f"{ct.name.split('.')[0][:-7]}GAC_{ten}_{len(nho)}", ct.users_collection[0], th, (0, 0, TAM))
