"""Kiểm phần tính của hiệu ứng bằng bpy thật, trên nền trơn. hieu_ung.test.mjs gọi tệp này; chạy tay: python app/test/hieu_ung_thu.py"""
import json, math, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import phim, hieu_ung as H, xuat_nhanh
xuat_nhanh.che_do_nhe()


def tao(muc='vua', muon=False):
    os.chdir(tempfile.mkdtemp()); json.dump({'muc': muc}, open('hieu_ung.json', 'w'))
    p = phim.Phim('phong', giay=8); a = p.them('ho', s=60, lan=-1.8, toc_do=13); b = p.them('dom_dom', s=60, lan=1.8, toc_do=13)
    may = lambda: (p.may_theo(a, tu=0, den=4), p.may_theo(b, tieu_cu=40, tu=4, den=8))
    if not muon: may()
    a.tang_toc(.3, dai=.8, them=5); a.nhay(1.6, cao=1); b.truot(1, 'trai', dai=1);
    p.cham_lai(2, .6); p.chu(.4, 'BÙM! Ấy Ữ', kieu='no'); p.hieu_ung(2, 'no', tai=b); p.hieu_ung(1, 'tuyet', dai=2); a.phanh(4.2, .6); b.nhay(5, doc=False); a.lac_lu(5.6, 7); b.xoay(6.2)
    b.cam_xuc(3, 'so'); p.mau_sac(3, 'am')
    if muon: may()
    p.hoan_tat(); return p, a, b


p, a, b = tao(); h = p.lam_hu()
hat, nhom = h['hat'], h['nhom'].astype(int)
assert np.isfinite(hat).all() and np.isfinite(h['man']).all() and np.isfinite(h['chu']).all()
assert len(hat) > 300 and (nhom[:, 1::2] >= nhom[:, ::2]).all() and nhom.max() <= len(hat)
for f in range(0, p.so_khung, 5):      # khoảng đọc mỗi khung phải gồm mọi hạt đang sống
    u = h['man'][f, 19]; song = np.flatnonzero((hat[:, 3] <= u) & (hat[:, 3]+hat[:, 7] > u)); trong = np.zeros(len(hat), bool)
    for g in range(3): trong[nhom[f, g*2]:nhom[f, g*2+1]] = True
    assert trong[song].all(), f
print('hat', len(hat), 'nhieu nhat', int((nhom[:, 1::2]-nhom[:, ::2]).sum(1).max()))

# xe bay thật, không lún xuống đất, bánh chạm đất lúc không nhảy
for n in (a, b):
    K = n._do(); thap = []
    for v in n.vet[1:p.so_khung+1]:
        M = np.array(v['M']); thap.append(min((M @ [x, y, 0, 1])[2] for x, y, *_ in K['banh'])-v['z0'])
    assert min(thap) > -.03, (n.ten, min(thap)); assert max(thap) > .8, (n.ten, max(thap)); assert max(thap[-6:]) < .1
assert len([o for o in phim.bpy.data.objects if o.name.startswith('HU_Doc')]) == 1
q = [a._s(t) for t in np.linspace(0, 8, 200)]; assert (np.diff(q) > -1e-6).all(), 'xe không được lùi'
assert abs((a._s(2.4)-a._s(2.35))/.05) < .5*13, 'chậm lại phải chậm hẳn'
assert abs(p.gio(8)-(8-.65*.6)) < .2
# phanh xong đứng yên
assert a._s(5.2)-a._s(5) < .05

# dựng lại ra y hệt; lệnh máy quay viết trước hay sau cũng vậy
p2, *_ = tao(muon=True); h2 = p2.lam_hu()
for k in ('hat', 'nhom', 'man', 'neo', 'chu', 'chu_dau', 'sdf', 'khoi'): assert np.array_equal(h[k], h2[k]), k

# mức: tắt thì không có gì tự động, rực rỡ nhiều hơn vừa, vừa nhiều hơn nhẹ
so = {m: len(tao(m)[0].lam_hu()['hat']) for m in ('nhe', 'ruc_ro')}; assert so['nhe'] < len(hat) < so['ruc_ro'], (so, len(hat))
os.chdir(tempfile.mkdtemp()); json.dump({'muc': 'tat'}, open('hieu_ung.json', 'w')); p = phim.Phim('phong', giay=1); n = p.them('gio', s=20); p.may_theo(n); p.hoan_tat()
assert H.xuat(p, None) is None and not n.nhay_mat and p._co_phu() is False

# chữ: đủ ký tự tiếng Việt, không tràn khung
os.chdir(tempfile.mkdtemp()); p = phim.Phim('phong', giay=3); n = p.them('gio', s=20)
for i, c in enumerate(H.CHO_CHU): p.chu(.1+i*.4, 'ĐƯỜNG RỪNG KỲ THÚ!', kieu='ten', cho=c, dai=.4)      # dài dưới 1 giây thì app tự kéo lên 1
p.chu(1, 'Ằ Ẵ Ặ Ỡ Ử Ỵ', kieu='no', tai=n); p.chu(1, 'LẠ QUÁ Ỵ', kieu='no', cho='duoi'); p.may_theo(n, nhin=(0, -.3, .3), tieu_cu=60); p.hoan_tat(); h = p.lam_hu(); c = h['chu']
em = np.maximum(c[:, 4], c[:, 5]); x, y = c[:, 0]*.8889+c[:, 2], c[:, 1]*.5+c[:, 3]; ten = c[:, 9] < len(H.CHO_CHU); on = (c[:, 10] > np.where(ten, .62, .3)) & (c[:, 10] < .85)      # lúc rơi vào, lúc tan đi được phép ở ngoài
assert (abs(x[on])+em[on]*.3 < .89).all() and (y[on]-em[on]*.38 > -.505).all() and (y[on]+em[on]*1.29 < .505).all(), 'chữ tràn khung'      # đủ chỗ cho dấu nặng, khối nổi và Ẳ có viền
assert c[:, 9].max() == len(H.CHO_CHU)+1
assert len(h['sdf']) == len(H.HINH_TEN)+len(set('ĐƯỜNGRỪNGKỲTHÚ!ẰẴẶỠỬỴLẠQUÁ'))

# lệnh sai báo bằng tiếng Việt
for f, chu in ((lambda: p.hieu_ung(0, 'bum', tai=n), 'không có hiệu ứng'), (lambda: p.hieu_ung(0, 'no'), 'cần tai'), (lambda: p.chu(0, ''), 'trống'), (lambda: n.truot(0, 'len'), 'trai'), (lambda: n.bieu_tuong(0, 'x'), 'biểu tượng'), (lambda: p.mau_sac(0, 'x'), 'tông màu'), (lambda: n.cham_ve(n, 1), 'nhân vật khác'), (lambda: n.nhay('a'), 'phải là một số'), (lambda: p.mo_nen(6, 2), 'giây kết thúc')):
    try: f()
    except ValueError as e: assert chu in str(e), e
    else: raise AssertionError(chu)

# đâm nhau, máy chui vào xe thì nhắc; cụng vè đúng cách thì không
def nhac(f):
    os.chdir(tempfile.mkdtemp()); p = phim.Phim('phong', giay=2); a = p.them('cuu_hoa', s=60, lan=-1.7, toc_do=10); b = p.them('lam_lam', s=60, lan=1.7, toc_do=10); f(p, a, b); p.hoan_tat(); return ' '.join(p.nhac_hu)
assert nhac(lambda p, a, b: (a.cham_ve(b, 1), p.may_theo(a))) == ''
assert 'đâm vào nhau' in nhac(lambda p, a, b: (a.truot(.3, 'trai', goc=.9), b.doi_lan(.8, -.8), p.may_theo(a)))
assert 'chui vào' in nhac(lambda p, a, b: p.may_theo(a, lech=(3.4, 0, 1)))
assert 'quẹt vào' in nhac(lambda p, a, b: (a.nhay(.5), b.doi_lan(.4, .6), p.may_theo(a)))

# đang bay thì không phanh, không đứng khựng trên trời; chạy đà rồi nhảy không lún bánh; hai xe hai dốc gần nhau dùng chung
def chay(f, giay=6, hai=False, muc='vua'):
    os.chdir(tempfile.mkdtemp()); json.dump({'muc': muc}, open('hieu_ung.json', 'w')); p = phim.Phim('phong', giay=giay); a = p.them('ho', s=60, toc_do=14); b = p.them('dom_dom' if not hai else 'soi', s=45, lan=0 if hai else 2.6, toc_do=14); q = f(p, a, b); p.may_theo(a, lech=(5, -8, 2)); p.hoan_tat(); return p, a, b, q
def banh(n, p):
    K = n._do(); return np.array([[(np.array(v['M']) @ [x, y, 0, 1])[2]-v['z0'] for x, y, *_ in K['banh']] for v in n.vet[1:p.so_khung+1]])
for f in (lambda p, a, b: (a.nhay(2), a.phanh(2.8, .5))[0], lambda p, a, b: (a.nhay(2), a.toc(2.2, 14), a.toc(3, 0))[0], lambda p, a, b: (a.toc(2.6, 14), a.toc(2.9, 2), a.nhay(2))[2]):
    p, a, _, dap = chay(f); z = banh(a, p); assert abs(z[-1]).max() < .05, z[-1]; assert z.max() > 1
    that = next(t for t, k, n, _ in p.su_kien if k == 'dap_dat' and n is a); assert abs(that-dap) < .15, (that, dap); assert not any('treo' in x for x in p.nhac_hu)
p, a, _, dap = chay(lambda p, a, b: (a.tang_toc(.5), a.nhay(1))[1]); assert banh(a, p).min() > -.03, banh(a, p).min()
p, a, b, _ = chay(lambda p, a, b: (a.nhay(1), b.nhay(2.2)), hai=True); z = max(banh(a, p).max(), banh(b, p).max()); assert z < 2.7, z; assert len([o for o in phim.bpy.data.objects if o.name.startswith('HU_Doc')]) == 1
p, a, *_ = chay(lambda p, a, b: (a.phanh(4, .5), a.toc(2, 20))); assert abs(a._toc_goc(3.9)-20) < .01 and a._toc_goc(4.6) < .01      # phanh viết trước hay sau đều vậy

# tốc độ lên dốc đúng cả khi nhảy ngay giây 0 hay trùng lúc quay chậm; mốc tốc độ viết cho sau cú phanh không kéo ngược lên trước
for t, cham in ((0, None), (4, 3.9), (4, 4)): p, a, *_ = chay(lambda p, a, b: (cham and p.cham_lai(cham), a.nhay(t))); assert abs(a.doc[0].v-14) < .3, (t, cham, a.doc[0].v)
p, a, *_ = chay(lambda p, a, b: (a.phanh(3), a.toc(5, 6))); assert abs(a._toc_goc(2.9)-14) < .01 and abs(a._s(5.9)-a._s(4.9)) > 4
# đứng yên mà bứt tốc: không lùi, không vặn thân. Quay chậm thì sang làn cũng chậm, xe không bò ngang
p, a, *_ = chay(lambda p, a, b: (a.toc(0, 0), a.tang_toc(1))); assert (np.diff([a._s(t) for t in np.linspace(0, 6, 200)]) > -1e-9).all() and np.ptp([v['h'] for v in a.vet]) < .01
p, a, *_ = chay(lambda p, a, b: (a.doi_lan(2, -3, trong=.8), p.cham_lai(2, .8))); assert max(abs(a._lan(t+.01)-a._lan(t))/(a._s(t+.01)-a._s(t)) for t in np.arange(1.9, 4, .02)) < .7 and a._lan(4) == -3
# khung đầu đã có tông màu đặt từ giây 0, có bụi sau xe; mỗi máy quay một số; hạt bay quanh máy có cỡ riêng, biểu tượng vẽ sau cùng
p, a, b, _ = chay(lambda p, a, b: (p.mau_sac(0, 'ruc_ro'), p.mau_sac(1, 'buon'), b.cam_xuc(1, 'buon'), p.may_theo(a), p.may_theo(a, tieu_cu=60, tu=2), a.bieu_tuong(1, 'tim'))); h = p.lam_hu(); m = h['man']; H_ = h['hat']; assert np.allclose(m[:, :6], [1.2, 1.06, 1.02, 1, .99, .10]) and m[40, 21] != m[60, 21] and ((H_[:, 3] < 0) & (H_[:, 21] == H.KHOI)).sum() > 10
assert min(v[0] for v in H.MAU_SAC.values()) >= .95, 'không tông nào được làm xám phim'; assert any(x[1] == 'nuoc_mat' for x in b.bieu), b.bieu      # buồn: màu phim giữ nguyên, nước mắt tự hiện
assert (H_[-3:, 21] == H.BIEU).all(); q = H_[int(h['nhom'][0, 4]):]; q = q[q[:, 21] != H.BIEU]; assert len(q) and (q[:, 11] < .8).all() and np.ptp(q[:, 11]) > .01

# khung dọc: xe bay cao vẫn trong khung ở cú p.quay không phải cú đầu; tiêu cự lúc bứt tốc đổi êm
phim.TI_LE = 9/16; p, a, b, _ = chay(lambda p, a, b: (a.tang_toc(.6), a.nhay(3, cao=2.4), p.quay('ngang_mat', a, co='can', tu=0), p.quay('bam_ngang', a, tu=2.6))); K = a._do(); cao = []; L = {}
for f in range(p.so_khung):
    o = p._may_o_k(f)[0]; M = a.vet[f+1]['M']; X = np.array([[x, y, K['hi'][2]] for x in (K['lo'][0], K['hi'][0]) for y in (K['lo'][1], K['hi'][1])]); cao.append(p._chieu(f, X @ M[:3, :3].T+M[:3, 3])[:, 1].max()/H._nua_cao()); L.setdefault(o, []).append(p._tc[o, f])
assert len(L) == 2 and max(cao) < 1, max(cao); assert all(abs(np.diff(np.log(v))).max() < .04 for v in L.values()); phim.TI_LE = 16/9

# mọi pha ở ngoài phim: chỉ nhắc, không sập
for t in (-3, -.2, 7, 99):
    for f in (lambda a, b: a.tang_toc(t), lambda a, b: a.phanh(t), lambda a, b: a.truot(t), lambda a, b: a.nhay(t), lambda a, b: a.xoay(t), lambda a, b: a.lac_lu(t), lambda a, b: a.giat_minh(t), lambda a, b: a.cham_ve(b, t), lambda a, b: a.bieu_tuong(t, 'tim')): p, *_ = chay(lambda p, a, b: f(a, b), giay=1); p.lam_hu()

# nổ sát bên thì hất xe, nổ xa thì không
p, a, b, _ = chay(lambda p, a, b: p.hieu_ung(1, 'no', tai=a, lech=(2, 0, 1.4), to=1.5)); z = banh(a, p); assert z[24:36].max() > .5 and abs(z[-1]).max() < .05 and z.min() > -.03, (z.max(), z.min())
p, a, b, _ = chay(lambda p, a, b: p.hieu_ung(1, 'no', tai=(40, 0, 1))); assert abs(banh(a, p)).max() < .05

# chiếu ra màn hình khớp với máy quay thật của Blender, kể cả lúc rung, nhảy, đổi góc rộng
from bpy_extras.object_utils import world_to_camera_view as W
p, a, b, _ = chay(lambda p, a, b: (a.tang_toc(.3), a.nhay(2.6, cao=2.3))); sc = phim.bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
for f in (3, 14, 30, 70, 78, 90, 100):
    sc.frame_set(f+1); sc.camera = p.may[0]; X = np.array(a.vet[f+1]['P'])+[0, 0, 3]; q = W(sc, p.may[0], phim.Vector(X)); m = p._chieu(f, X); assert abs(m[0]-(q.x-.5)*16/9) < .004 and abs(m[1]-(q.y-.5)) < .004, (f, m, tuple(q))

# tiếng động bằng chữ theo kiểu quốc tế; chữ người dùng muốn ghi thì giữ nguyên
for a_, b_ in {'BÙM!': 'BOOM!', 'KÉÉÉT!': 'SCREECH!', 'KÉTTT!': 'SCREECH!', 'RẦM RẦM!!': 'CRASH CRASH!!', 'Vúttt': 'WHOOSH', 'Ầm! Uỳnh!': 'BOOM! BOOM!', 'ĐÙNG!': 'BOOM!', 'DÙNG': 'DÙNG', 'BOOM!': 'BOOM!', 'KNOCK KNOCK': 'KNOCK KNOCK', 'PHÚ QUỐC': 'PHÚ QUỐC', 'VŨ': 'VŨ', 'RING!': 'RING!', 'BANG!': 'BANG!', 'CHÚC MỪNG NĂM MỚI!': 'CHÚC MỪNG NĂM MỚI!', 'VÙ!': 'WHOOSH!', '3, 2, 1': '3, 2, 1', 'TÙM!': 'SPLASH!'}.items(): assert H.tieng_quoc_te(a_) == b_, (a_, H.tieng_quoc_te(a_))
# chữ không đè mặt; ký tự không vẽ được thì nói
p, a, b, _ = chay(lambda p, a, b: [p.chu(t, 'KÉTTT!', cho=c, dai=.8) for t, c in ((.2, 'tren_trai'), (1.4, 'tren'), (2.6, 'giua'), (3.8, (0, .3)))])
h = p.lam_hu(); sai = []
for f in range(6, p.so_khung, 6):
    i, k = h['chu_dau'][f].astype(int); c = h['chu'][i:i+k]
    for n, x0, y0, x1, y1 in p._mat_man(f):
        for ax, ay, ox, oy, sx, sy, *_ in c: X, Y = ax*.8889+ox, ay*.5+oy; sai += [f] if x0 < X < x1 and y0 < Y+.1*sy < y1 else []
assert not sai, sai
p.chu(0, '100.000₫ → vui')
try: p.chu(0, '❤ 🎉')
except ValueError as e: assert '❤' in str(e)
else: raise AssertionError('phải báo ký tự lạ')
# chữ Nhật, Trung, Hàn, Nga mượn phông của máy: có phông thì phải ra nét thật, mỗi chữ một khác; máy không có phông thì báo như ký tự lạ
for loi in ('影が…ない!?', '快跑啊', '도망쳐!', 'БЕГИ!'):
    if None in [H._phong(c) for c in loi]: print('máy này không có phông cho', loi); continue
    kho = {}; o, rong = H.xep_chu(loi, kho); assert len(kho['anh']) == len(set(loi)) and rong > 1 and all((x > 140).sum() > 8 for x in kho['anh']), loi; assert len({x.tobytes() for x in kho['anh']}) == len(set(loi)), loi
assert H._phong('ก') is None and H._phong('ع') is None

# phụ đề và chữ nảy không chồng lên nhau: chữ ở trên thì phụ đề xuống dưới, chữ ở đáy thì phụ đề lên trên
import phan_canh
def phu_de(cho, tai=False, cu=0):
    os.chdir(tempfile.mkdtemp()); p = phim.Phim('phong', giay=4); a = p.them('te', s=60, lan=-1.8, toc_do=8); phan_canh.theo_doi(phim); phan_canh.LOI.clear()
    a.noi(.5, 'Tôi thắng!'); p.may_theo(a, lech=((.6, -8.2, 2.2), (.4, -7, 2.9))[cu], nhin=((0, -1, 2.3), (0, -1, 3.2))[cu], tieu_cu=(30, 44)[cu], tu=0, den=4)
    if cho: p.chu(.4, 'VỀ NHẤT!', cho=cho, dai=2, tai=a if tai else None)
    x = phan_canh.so_lieu(p)['loi'][0]; return bool(x.get('tren')), p
assert phu_de(None)[0] is False and phu_de(None, cu=1)[0] is True      # không có chữ nảy: như cũ, chỉ lên trên khi mặt nằm ở đáy hình
da_thu = set()
for cho in ('tren', 'duoi'):
    for cu in (0, 1):
        tren, p = phu_de(cho, cu=cu); c = p._chu[0]; y0 = (c['cho'][1]*H._nua_cao()-.42*c['K'])/H._nua_cao()/2+.5; y1 = (c['cho'][1]*H._nua_cao()+.84*c['K'])/H._nua_cao()/2+.5
        da_thu.add('tren' if y1 > .83 else 'duoi' if y0 < .17 else 'giua')
        assert not (tren and y1 > .83) and not (not tren and y0 < .17), (cho, cu, tren, y0, y1)
assert 'tren' in da_thu and 'duoi' in da_thu, da_thu
print('TỐT')
