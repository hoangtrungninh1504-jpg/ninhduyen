"""Soi cách cắt máy: những lỗi dựng phim mà nhìn một ảnh không thấy. Gọi sau hoan_tat().

    for s in soi(p): print('CẢNH BÁO:', s)
"""
import bpy, math
from mathutils import Vector

FPS = 24
NGAN = 1.2                # giây: cú ngắn hơn thì mắt chưa kịp nhìn
GOC_GIONG, CO_GIONG = 25, 1.35      # hai cú lệch dưới 25 độ và cỡ người chênh dưới 1,35 lần: nhìn như bị giật hình


def _g(f): return f'{f/FPS:.1f}'.rstrip('0').rstrip('.')


def _nhin(p, cu, t):
    """Mỗi nhân vật trong hình: vị trí, độ sâu, cỡ trên màn hình."""
    ra = {}
    for n in p.nv:
        M = n.diem_mat(t); x, y, z = p.chieu(cu, t, M)
        if z > .5: ra[n] = dict(x=x, y=y, z=z, co=n.cao*cu['o'].data.lens/z, huong=(cu['o'].location-M).normalized(), trong=-.02 < x < 1.02 and -.05 < y < 1.05)
    return ra


def _chinh(cu, v):
    """Nhân vật chính của cú: máy theo ai thì người đó, không thì người to và gần giữa hình nhất."""
    if cu['nv'] in v: return cu['nv']
    q = [(d['co']*(1.2-abs(d['x']-.5)), i, n) for i, (n, d) in enumerate(v.items()) if d['trong']]
    return max(q)[2] if q else None


def _bi_che(p, cu, n, t):
    """Tên vật chắn giữa máy và mặt nhân vật; None khi thấy rõ. Bắn vài tia quanh mặt, chắn quá nửa mới tính."""
    sc = bpy.context.scene; sc.frame_set(round(t*FPS)+1); dg = bpy.context.evaluated_depsgraph_get()
    p.chieu(cu, t, (0, 0, 0)); O = cu['o'].location.copy(); M = n.diem_mat(t); phai = (M-O).cross(Vector((0, 0, 1))).normalized(); che = []
    nha = {n.xe.name} | {o.name for o in n.xe.children_recursive}
    for a, b in ((0, 0), (.6, .1), (-.6, .1), (0, .5), (0, -.5)):
        D = M+phai*a*n.cao*.3+Vector((0, 0, b*n.cao*.3))-O; co, _, _, _, o, _ = sc.ray_cast(dg, O+D.normalized()*.05, D.normalized(), distance=D.length)
        if co and o.name not in nha: che.append(next((m.ten for m in p.nv if o.name == m.xe.name or o in m.xe.children_recursive), 'cây hoặc nhà'))
    return max(set(che), key=che.count) if len(che) >= 3 else None


def soi(p, vao=None, sang=None):
    """vao: hiệu ứng từ đoạn trước sang (Chuyen); sang: hiệu ứng sang đoạn sau, None khi là đoạn cuối."""
    sau = sang is not None
    ds, K, ra = p.cu_hien(), p.so_khung, []; dau = [0, *(c['khung'] for c in ds[1:]), K]
    co_ht = {round(t*FPS) for t, ct in p.ct if ct.k}; ht = lambda c: any(abs(c-x) <= 8 for x in co_ht)
    for i, c in enumerate(ds):
        a, b = dau[i], dau[i+1]; t = a/FPS
        if b-a < int(NGAN*FPS) and len(ds) > 1: ra.append(f'cú máy từ giây {_g(a)} đến {_g(b)} chỉ {_g(b-a)} giây, quá ngắn để kịp nhìn: kéo dài ít nhất 1.5 giây hoặc bỏ')
        if c['truot'] and p.ke is None and (c['den'] is None or c['den'] > b/FPS+.05) and i+1 < len(ds): ra.append(f'cú máy từ giây {_g(a)} có lech2 nhưng thiếu den hoặc den muộn hơn chỗ cắt nên bị cắt khi máy còn đang trượt: ghi den={_g(b)}')
        # khung đầu của cú: phải thấy nhân vật ngay
        v = _nhin(p, c, t); n = _chinh(c, v)
        if n is None or not v[n]['trong']:
            giua = _nhin(p, c, min(t+.5, (b-1)/FPS))
            if not any(d['trong'] for d in giua.values()): ra.append(f'cú máy từ giây {_g(a)} mở ra không thấy nhân vật nào trong hình: đổi chỗ đặt máy, hoặc để nhin là nhân vật')
        elif v[n]['z'] < 60 and (vat := _bi_che(p, c, n, t)): ra.append(f'{n.ten} bị {vat} che mặt ở đầu cú máy giây {_g(a)}: đổi dấu x của lech hoặc dời máy')
        if not i or ht(a): continue
        # so với cú trước, tại đúng chỗ cắt
        u = _nhin(p, ds[i-1], t); chung = [m for m in v if m in u and v[m]['trong'] and u[m]['trong']]; m = n if n in chung else None
        if m and m is _chinh(ds[i-1], u):
            goc = math.degrees(v[m]['huong'].angle(u[m]['huong'])); co = v[m]['co']/u[m]['co']
            if goc < GOC_GIONG and 1/CO_GIONG < co < CO_GIONG and math.hypot(v[m]['x']-u[m]['x'], v[m]['y']-u[m]['y']) < .25: ra.append(f'hai cú máy nối nhau ở giây {_g(a)} quá giống (lệch {goc:.0f} độ, cỡ gần bằng nhau) nên hình bị giật: đổi góc trên 30 độ, hoặc đổi hẳn cỡ hình, hoặc gộp làm một cú')
        for m in chung:
            lai = getattr(m, 'viec_lai', ()); d = m._q(t+.1)-m._q(t-.1) if lai else m._s(t+.1)-m._s(t-.1)
            if (abs(d) if lai else d) < .4: continue      # đứng yên thì không có hướng chạy
            if lai and any(g0 < b/FPS and g1 > dau[i-1]/FPS and abs(goc) > 1 for g0, g1, goc, _ in m._khuc_cua()): continue      # một trong hai cú thấy xe rẽ, quay đầu: đổi hướng là có lý do
            _, h, _, _ = m._vi_tri(t); di = Vector((math.sin(h), -math.cos(h), 0))*(1 if d > 0 else -1); k = []
            for x in (ds[i-1], c): p.chieu(x, t, (0, 0, 0)); k.append(di.dot(x['o'].rotation_euler.to_matrix().col[0]))
            if k[0]*k[1] < 0 and min(abs(k[0]), abs(k[1])) > .5: ra.append(f'chỗ cắt ở giây {_g(a)} làm {m.ten} đang chạy sang {"phải" if k[0] > 0 else "trái"} bỗng chạy sang {"phải" if k[1] > 0 else "trái"}: giữ máy cùng một bên xe (cùng dấu x của lech), hoặc thêm p.chuyen({_g(a)}, \'lia\')')
    noi = [(n, a, b-.12) for n in p.nv for ds_ in n.loi.values() for a, b, *_ in ds_]
    for c in [*dau[1:-1], *([K] if sau else [])]:
        for n, a, b in noi:
            if a+.15 < c/FPS < b-.15: ra.append(f'{n.ten} đang nói dở (giây {a:.1f} đến {b:.1f}) thì bị cắt ở giây {_g(c)}: cắt sau khi nói xong' + (', hoặc cho đoạn dài thêm' if c == K else ''))
    noi_doan = [(t, ct) for t, ct in ((0., vao), (p.giay, sang)) if ct]
    if not sau: ra += [f'{n.ten} chưa nói xong khi hết phim (giây {a:.1f} đến {b:.1f}): nói sớm hơn hoặc bớt chữ' for n, a, b in noi if a < p.giay < b-.15]
    for t, ct in p.ct+noi_doan:
        mep = t <= 8/FPS or t >= p.giay-8/FPS; dai = ct.trong if mep and (t, ct) not in noi_doan else ct.trong/2      # mở phim, kết phim: cả hiệu ứng nằm ở một phía
        if ct.k in ('den', 'trang', 'tron', 'sao', 'soc', 'son'):
            for n, a, b in noi:
                if a < t+dai and b > t-dai and (mep or not a+.15 < t < b-.15): ra.append(f'hiệu ứng ở giây {t:g} che mất lúc {n.ten} đang nói (giây {a:.1f} đến {b:.1f}): để lời nói cách chỗ chuyển {dai:.1f} giây')
    return ra
