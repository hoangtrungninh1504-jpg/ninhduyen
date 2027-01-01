"""Kiểm mưa, tuyết, trời u ám; micro lúc hát; đèn phụ cho diễn viên đứng trong bóng.
    python kiem_thoi_tiet.py <thư mục tạm>      -> dòng cuối là JSON {"loi": [...]}; để lại cảnh đã xuất ở <thư mục>/kho_rao, mua, bong"""
import json, os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(G, 'nguon'))
tam = os.path.abspath(sys.argv[1]); os.environ.setdefault('NTV_KHO_DEM', os.path.join(tam, 'kho')); os.chdir(tam)
import numpy as np
from phim import *
import hieu_ung as H, thu, xuat_nhanh
loi = []


def can(dung, ten):
    if not dung: loi.append(ten)
def sai(ten, f, chu):
    try: f()
    except ValueError as e: can(chu in str(e), f'{ten}: báo lỗi không rõ: {e}')
    else: loi.append(f'{ten}: không báo lỗi')
def nang(): return sum(o.data.energy for o in bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN')
def canh(bc, troi=None, muc='vua', giay=3, **ts):
    json.dump({'muc': muc}, open('hieu_ung.json', 'w')); p = Phim(bc, giay=giay); a = p.dien_vien('be_na', s=100, ngang=.8, quay=10)
    if troi: p.thoi_tiet(troi, **ts)
    p.may_dung(p.ven_duong(104, .6, 1.3), p.ven_duong(99, -.2, 1.), 34); return p, a
def kieu(p): return np.bincount(p.lam_hu()['hat'][:, 21].astype(int), minlength=10)


# 1. đường Blender dự phòng: hạt bằng lưới, mặt đường bóng
can(not thu.BO_LONG, 'chưa bật chế độ nhẹ mà BO_LONG đã đặt'); p, _ = canh('pho', 'mua', t=1, den=2); p.hoan_tat(); sc = bpy.context.scene; o = bpy.data.objects.get('TT_hat_0')
can(o is not None, 'đường Blender không có hạt mưa')
if o:
    z = []
    for f in (6, 36, 37, 66): sc.frame_set(f); z.append((o.location.z < -100, o.location.z))
    can([q[0] for q in z] == [True, False, False, True], f'hạt mưa hiện sai lúc {z}'); can(z[2][1] < z[1][1]-.2 or z[2][1] > z[1][1]+5, 'hạt mưa không rơi')
m = bpy.data.materials.get('PHO_mau'); can(m and m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value > .3, 'mặt đường không ướt')

# 2. máy vẽ nhanh, mọi loại bối cảnh
xuat_nhanh.che_do_nhe()
for bc, troi in (('rung', 'mua'), ('pho', 'tuyet'), ('mau_pho_dem', 'mua'), ('pho', 'u_am')):
    p, _ = canh(bc); p.hoan_tat(); n0 = nang(); k0 = kieu(p); can(not k0[H.MUA], f'{bc}: trời ráo mà có mưa')
    p, _ = canh(bc, troi); p.hoan_tat(); k = kieu(p); can(nang() < n0*.9, f'{bc} {troi}: nắng không dịu đi'); can('TT_hat_0' not in bpy.data.objects, 'máy vẽ nhanh không cần hạt lưới')
    can((k[H.MUA] > 500 and k[H.VANH] > 100) == (troi == 'mua'), f'{bc} {troi}: số hạt mưa {k}'); can((k[H.BAY] > 200) == (troi == 'tuyet') or troi == 'u_am', f'{bc} {troi}: bông tuyết {k}')
p, _ = canh('pho', 'mua', muc='tat'); p.hoan_tat(); can(kieu(p)[H.MUA] > 500, 'tắt hiệu ứng thì mưa vẫn phải rơi')
so = []
for m in (.4, 1.6): p, _ = canh('pho', 'mua', manh=m); p.hoan_tat(); so.append(kieu(p)[H.MUA])
can(so[1] > so[0]*3, f'manh không đổi lượng mưa {so}')

# 3. gọi sai thì nói rõ
p, _ = canh('pho'); sai('tên lạ', lambda: p.thoi_tiet('bao_cat'), 'chọn một trong'); sai('tạnh trước khi mưa', lambda: p.thoi_tiet('mua', t=2, den=1), 'lớn hơn'); p.thoi_tiet('mua'); sai('gọi hai lần', lambda: p.thoi_tiet('tuyet'), 'hai Doan')

# 4. xuất cho máy vẽ: độ ướt tăng dần, tạnh rồi vẫn ướt; vật liệu diễn viên được đánh dấu, vật liệu cảnh thì không
def xuat(ten, *a, **k): p, _ = canh(*a, **k); xuat_nhanh.xuat_canh(p, os.path.join(tam, ten), 320, 180); return json.load(open(os.path.join(tam, ten, 'canh.json'), encoding='utf8'))
J = xuat('kho_rao', 'pho'); can('thoi_tiet' not in J, 'trời ráo mà có độ ướt'); J = xuat('mua', 'pho', 'mua', giay=3); u = J['thoi_tiet']['uot']; can(len(u) >= 72 and 0 < u[0] <= u[-1] <= 1, f'độ ướt {u[:3]}')
p, _ = canh('pho', 'mua', giay=4, t=1, den=2); u = p._muc_troi(96); can(u[0] == 0 and u[40] > 0 and u[-1] >= u[48], 'mưa tạnh mà đường khô ngay')
J = xuat('bong', 'mau_pho_tet'); D = [v for v in J['vat_lieu'] if v['tham_so'].get('dien_vien')]; can(len(D) >= 2, 'diễn viên không được đánh dấu'); can(not any(v['ten'].startswith(('PHO_', 'Rung')) for v in D), 'đánh dấu nhầm vật của cảnh')

# 5. micro: nhảy, hát vẫn cầm và đưa lên gần miệng; bắt tay thì cất
def micro(viec):
    p = Phim('phong', giay=5); a = p.dien_vien('ca_si_vy', s=100, ngang=.6); b = p.dien_vien('be_na', s=100, ngang=-.6); viec(p, a, b); k = a._dung_san(); T = k['T']; ban = next(t for _, t, l in a.cam_do if l == 'mic')
    return a._co_do(T, 'mic'), np.linalg.norm(k['R'].P[:, a.X.chi['tay_'+ban].ban]-k['R'].P[:, a.X.so('dau')], axis=1)/a.X.L
w, d0 = micro(lambda p, a, b: p.nhay('nhay_vui', [a], t=.2)); can(w.min() > .99, 'nhảy mà mất micro')
cau = []; w, d = micro(lambda p, a, b: cau.extend(p.hat(a, .3, bai='Nắng lên rồi, ta cùng hát nhé').cau)); can(w.min() > .99, 'hát mà mất micro'); gan = float(d[int((cau[0][0]+.4)*24):int(cau[-1][1]*24)].max());      # suốt lúc đang hát, không chỉ một đoạn
can(gan < .4 < np.median(d0), f'hát mà micro xa miệng {gan:.2f}')
w, _ = micro(lambda p, a, b: p.tuong_tac('bat_tay', 1, a, b)); can(w.min() < .05, 'bắt tay mà vẫn cầm micro')
# 6. tuyết ngày lẫn đêm: bông tuyết và tuyết bánh xe hất lên trắng, ngả xanh chứ không nâu, không sẫm; cảnh không tuyết thì bụi giữ nguyên màu cũ
def mau_hat(bc, troi=None):
    json.dump({'muc': 'vua'}, open('hieu_ung.json', 'w')); p = Phim(bc, giay=3); x = p.them('dom_dom', s=100, lan=-1.7, toc_do=12); x.truot(.5, 'trai', dai=1.3)
    if troi: p.thoi_tiet(troi)
    p.may_theo(x, lech=(4, 5, 2), nhin=(0, 0, .8), tieu_cu=28); p.hoan_tat(); A = p.lam_hu()['hat']; k = A[:, 21].astype(int)
    return A[(k == H.BAY) & (A[:, 22] == H.HINH_TEN.index('tuyet'))][:, 12:19], A[k == H.KHOI][:, 12:19]
for bc, troi in (('mau_pho_tuyet', None), ('pho', 'tuyet'), ('mau_pho_dem', 'tuyet'), ('mau_dem_trang', 'tuyet')):
    bay, bui = mau_hat(bc, troi)
    for ten, m, san in (('bông tuyết', bay, .6), ('tuyết bánh xe', bui, .6)):
        can(len(m) > 5, f'{bc}: không có {ten}'); c = m[:, :3] if len(m) else np.ones((1, 3))
        can((c[:, 2] >= c[:, 0]).all(), f'{bc}: {ten} ngả vàng, nâu {c.mean(0).round(2)}'); can(c.mean() > san, f'{bc}: {ten} sẫm {c.mean(0).round(2)}')
print(json.dumps(dict(loi=loi), ensure_ascii=False))
