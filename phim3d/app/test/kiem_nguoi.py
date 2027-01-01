"""Bài kiểm người nặn bằng mã: đủ khớp, trọng số đúng luật, số tam giác, khoá hình chạy, đứng chạm đất, dáng khó không vỡ lưới.
    python app/test/kiem_nguoi.py [phần/tổng]      ví dụ 1/4: chạy phần đầu trong bốn phần (chạy song song cho nhanh)"""
import sys, os, json, time
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(G, 'nguon'), os.path.dirname(os.path.abspath(__file__))]
from chung import *
import nguoi, xem_nguoi

BANG = json.load(open(os.path.join(G, 'nguon', 'tuy_chon_nguoi.json'), encoding='utf-8'))['loai']['nguoi']; TR = {t['ma']: t for t in BANG['truong']}
CAN = [f'{a}_{b}' for b in 'TP' for a in ('vai', 'khuyu', 'co_tay', 'ban_tay', 'hang', 'goi', 'co_chan', 'mui_chan', *(f'{n}_{{}}' for n in ()))]+[f'ngon_{n}_{b}_{i}' for n in ('cai', 'tro', 'giua', 'nhan', 'ut') for b in 'TP' for i in (1, 2)]+['hong', 'lung', 'nguc', 'co', 'dau']
loi = []
def dung_(dk, *ghi):
    if not dk: loi.append(' '.join(map(str, ghi))); print('  LỖI', *ghi, flush=True)
def dinh(o): v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)

def kiem(ten, ct):
    t = time.time(); canh_moi(); c = bo_suu_tap('K'); nv = nguoi.dung(ct, c); t = time.time()-t; kh, cha = nv['khop'], nv['cha']
    for k in CAN: dung_(k in kh, ten, 'thiếu khớp', k)
    for k in kh: dung_(k == 'hong' or cha.get(k) in kh, ten, 'khớp không có cha', k); dung_(k in CAN or k.startswith(('phu_', 'vay_')), ten, 'tên khớp lạ', k)
    V = None
    for o, w in nv['da']:
        V = dinh(o); W = np.array(list(w.values())); dung_(np.isfinite(V).all(), ten, 'đỉnh hỏng'); dung_(set(w) <= set(kh), ten, 'trọng số cho khớp không có', set(w)-set(kh)); dung_(all(len(x) == len(V) for x in w.values()), ten, 'thiếu trọng số'); dung_(abs(W.sum(0)-1).max() < 1e-3 and W.min() >= 0, ten, 'tổng trọng số', W.sum(0).min(), W.sum(0).max()); dung_((W > 0).sum(0).max() <= 4, ten, 'quá 4 khớp mỗi đỉnh')
    vat = {o.name: o for o in c.all_objects if o.type == 'MESH'}; n = 0
    for o in vat.values(): o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    dung_(9000 < n < 48000, ten, 'số tam giác', n); dung_(-.012 < V[:, 2].min() < .012, ten, 'chân không chạm đất', V[:, 2].min())
    cung = {o.name for o, _ in nv['cung']}|{o.name for o, _ in nv['da']}; dung_(set(vat) <= cung, ten, 'vật chưa gắn vào khớp', set(vat)-cung); dung_(all(k in kh for _, k in nv['cung']), ten, 'gắn vào khớp lạ')
    m = nv['mat']; mat = next(o for o in m.children if 'khuon_mat' in o.name)
    for nut, x in (('ham', 1), ('cuoi', 1), ('tron', 1), ('nham_mat', 1), ('may', 1), ('buon', 1)):
        dung_(nut in m, ten, 'thiếu nút', nut); cu = m[nut]; m[nut] = 0.; m.update_tag(); bpy.context.view_layer.update(); a = [k.value for k in mat.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks]; m[nut] = float(x); m.update_tag(); bpy.context.view_layer.update(); b = [k.value for k in mat.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks]; dung_(np.abs(np.subtract(a, b)).max() > .5, ten, 'nút không chạy', nut); m[nut] = cu
    # pháp tuyến cùng phía với mặt tam giác: ngược thì cận mặt có mảng xám (từng hỏng ở kẽ tai)
    me = mat.data; Nm = np.array([x.vector for x in me.corner_normals]); Lm = np.array([x.loops[:] for x in me.loop_triangles]); Tm = np.array([x.vertices[:] for x in me.loop_triangles]); Vm = dinh(mat); f = np.cross(Vm[Tm[:, 1]]-Vm[Tm[:, 0]], Vm[Tm[:, 2]]-Vm[Tm[:, 0]]); dt = np.linalg.norm(f, axis=1); nguoc = (np.einsum('tcj,tj->tc', Nm[Lm], f).min(1) < 0); dung_(dt[nguoc].sum() < .004*dt.sum(), ten, 'pháp tuyến mặt bị ngược', int(nguoc.sum()), 'tam giác', round(float(dt[nguoc].sum()/dt.sum()), 4))
    # dáng khó: cạnh không giãn quá nhiều so với dáng gốc
    e = np.array([x.vertices[:] for o, _ in nv['da'] for x in o.data.edges]); L0 = np.linalg.norm(V[e[:, 0]]-V[e[:, 1]], axis=1); w = nv['da'][0][1]; te = None
    for d in ('xom', 'gio_tay', 'van', 'da_chan', 'chay', 'ngoi', 'cui', 'xoac'):
        D = xem_nguoi.the(kh, cha, xem_nguoi.DANG[d]); q = np.zeros_like(V); v1 = np.c_[V, np.ones(len(V))]
        for k, x in w.items(): q += np.asarray(x, float)[:, None]*(v1@D[k][:3].T)
        L = np.linalg.norm(q[e[:, 0]]-q[e[:, 1]], axis=1); g = L-np.maximum(L0*4.5, .05); dung_((g > .03).mean() < .002, ten, d, 'lưới bị kéo rách', int((g > .03).sum()), 'cạnh, dài nhất', round(float(L.max()), 3))
    print(f'{ten}: {n} tam giác, {t:.1f} giây', flush=True); return n

if __name__ == '__main__':
    ds = [(k, v) for k, v in nguoi.MAU.items()]
    ds += [(f'{t}={c["ma"]}', {'gia_tri': {t: c['ma'], **k}}) for t, k in (('toc', dict(gioi='nu')), ('ao', {}), ('quan', {}), ('giay', dict(tuoi=7)), ('mu', dict(gioi='nu', toc='bob')), ('cam_phai', {}), ('rau', {}), ('kinh', {})) for c in TR[t]['chon']]
    ds += [(f'tuổi {t} béo {b} {g}', dict(tuoi=t, beo=b, gioi=g)) for t, b, g in ((1, 1, 'nam'), (6, -1, 'nu'), (30, 1, 'nu'), (30, -1, 'nam'), (85, 1, 'nam'), (14, 0, 'nu'))]
    ds += [('giá trị lạ', dict(gia_tri=dict(tuoi='abc', beo=99, mau_da='đỏ', toc='không có', ao=None, mu='x')))]
    if len(sys.argv) > 1 and '/' not in sys.argv[1]: i = 0; ds = [d for d in ds if sys.argv[1] in d[0]]      # chỉ những ca có chữ này trong tên
    elif len(sys.argv) > 1: i, n = map(int, sys.argv[1].split('/')); ds = ds[i-1::n]
    else:      # một lần cho đủ: phần của bảng tuỳ chọn và mẫu
        i = 1
    if i == 1:
        dung_(len(nguoi.MAU) >= 12, 'ít mẫu'); dung_(len(TR['toc']['chon']) >= 14, 'ít kiểu tóc')
        for t in TR.values():
            if t['ma'] in nguoi.MAC_DINH and t['ma'] not in nguoi.TU_CHON and t['ma'] != 'tuoi': dung_(t['mac_dinh'] == nguoi.MAC_DINH[t['ma']], 'mặc định lệch', t['ma'])
        dung_([m['ma'] for m in BANG['mau_san']] == list(nguoi.MAU), 'mẫu trong bảng lệch với MAU')
    for k, ct in ds:
        try: kiem(k, ct)
        except Exception as e: import traceback; traceback.print_exc(); dung_(False, k, repr(e))
    print('XONG' if not loi else f'{len(loi)} LỖI', len(ds)); sys.exit(bool(loi))
