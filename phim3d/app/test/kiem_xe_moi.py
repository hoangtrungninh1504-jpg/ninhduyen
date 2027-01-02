"""Kiểm các xe biết nói thêm sau: cỡ, bánh chạm đất, đủ mắt miệng, chỗ ngồi, nút riêng, xe tự tạo cùng kiểu. python kiem_xe_moi.py <mã xe>... ; thoát khác 0 khi có lỗi."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np, bpy, chung, xe_song as X, tu_tao_nv as T
loi = []
def dung(k, **v): return T.dung_xe(dict(ma='nv_thu000', ten='Thử', loai='xe', nhom='nhan_vat', gia_tri=dict(kieu=k, **v)), cot) if v else X.dung(k, cot)
def hop(g, loc=lambda o: True):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in g.children_recursive:
        if o.type == 'MESH' and loc(o): e = o.evaluated_get(dg); a = np.empty(len(e.data.vertices)*3); e.data.vertices.foreach_get('co', a); M = np.array(e.matrix_world); P.append(a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3])
    return np.concatenate(P)
def nut(g, **k):
    for a, b in k.items(): g[a] = float(b)
    g.update_tag(); bpy.context.view_layer.update()
for k in sys.argv[1:]:
    chung.canh_moi(); cot = chung.bo_suu_tap('T'); g = dung(k); V = hop(g); d, r, c = np.ptp(V[:, 1]), np.ptp(V[:, 0]), V[:, 2].max(); ten = [o.name for o in g.children_recursive]
    def xet(co, chu):
        if not co: loi.append(f'{k}: {chu}')
    quai = k.startswith('quai_')
    if quai:      # quái vật: to gấp 2 đến 3 lần xe thường cùng loại, mà vẫn lọt giữa hai hàng cây, đèn (10,6 m)
        import xe_quai_mau as QM; chung.canh_moi(); w = np.ptp(hop(X.dung(QM.SO_VOI[k], chung.bo_suu_tap('T'))), axis=0); gap = float(np.prod(np.ptp(V, axis=0)/w)**(1/3)); xet(2 <= gap <= 3 and d/w[1] >= 1.55 and r <= 10.4, f'cỡ {d:.2f} x {r:.2f} x {c:.2f}, gấp {gap:.2f} lần {QM.SO_VOI[k]}')
        chung.canh_moi(); nho = chung.bo_suu_tap('T'); g = X.dung(k, nho); QM.phong_to(g, .5); Vn = hop(g); xet(abs(np.ptp(Vn[:, 1])-d/2) < .05 and abs(Vn[:, 2].min()) < .03, 'thu nhỏ một nửa thì lệch cỡ hoặc hở đất'); chung.canh_moi(); cot = chung.bo_suu_tap('T'); g = dung(k)
    xet(quai or d <= 7.5 and r <= (4.4 if k == 'may_bay' else 2.9) and c <= 3.5, f'cỡ {d:.2f} x {r:.2f} x {c:.2f}'); xet(abs(V[:, 2].min()) < .03, f'đáy ở {V[:, 2].min():.3f}, không chạm đất')
    for q in ('_MIENG', '_NHANCAU_T', '_NHANCAU_P', '_HAM', '_VO', '_BANH_', '_GHE'): xet(any(q in t for t in ten), f'thiếu {q}')
    cho = json.loads(g.get('cho_ngoi', '{}')); xet('lai' in cho and cho['lai'].get('tay'), 'thiếu ghế lái hoặc chỗ nắm tay'); xet(all(len(x['ngoi']) == 3 and len(x['cua']) == 2 for x in cho.values()), 'số đo ghế sai')
    if k == 'may_bay': nut(g, bay=1); xet(abs(hop(g)[:, 2].min()-6) < .9, 'nút bay không nâng máy bay'); banh = hop(g, lambda o: 'BANH' in o.name); xet(banh[:, 2].min() > 5, 'bánh máy bay bị bỏ lại dưới đất')
    if k == 'may_xuc': nut(g, gau=1); xet(hop(g)[:, 2].max() > c+.4, 'nút gau không vươn lên')
    if k == 'thuyen': nut(g, song=0); xet(len(V) and np.ptp(hop(g)[:, 1]) <= d+.01, 'nút song sai')
    chung.canh_moi(); cot = chung.bo_suu_tap('T'); g = dung(k, mau_than='#8a4be0', mau_phu='#ffe066', mau_ke='#22c0a0', mu='luoi_trai', tai='meo', noc='qua', co=True, ria='cong', chu='THỬ', may='ram', banh='hoa'); W = hop(g); ten = [o.name.split('.')[0] for o in g.children_recursive]
    for q in ('MU', 'TAI', 'NOC', 'CO', 'RIA', 'BIENTRUOC'): xet(f'nv_thu000_{q}' in ten, f'xe tự tạo thiếu {q}')
    xet(np.isfinite(W).all() and np.ptp(W[:, 1]) < (13 if quai else 8.5), 'xe tự tạo méo'); xet('cho_ngoi' in g, 'xe tự tạo mất chỗ ngồi')
print('\n'.join(loi) or 'XONG'); sys.exit(bool(loi))
