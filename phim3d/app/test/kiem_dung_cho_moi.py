"""Nhào lộn, nhảy xa, vồ, sút bóng xong thì đứng lại ngay chỗ vừa tới, không trượt lùi về chỗ cũ; động tác đứng tại chỗ thì giống hệt như khi không có phép dời gốc.  python kiem_dung_cho_moi.py [thư mục nguon]"""
import sys, math
from pathlib import Path
NGUON = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[2]/'nguon'); sys.path.insert(0, NGUON)
import numpy as np
from phim import Phim
from xuong import quanh, LEN, nhan
loi = []
def sai(dk, chu): dk or loi.append(chu)

def do(a):      # hông, từng bàn chân ngoài đời theo khung
    k = a._dung_san(); Z = quanh(LEN, k['h']); W = lambda i: k['pos']+nhan(Z, k['R'].P[:, i])*a.co; return k, W(a.X.vai_tro['hong']), {c.ten: k['pos']+nhan(Z, k['dat'][c.ten][0])*a.co for c in a.X.chi.values() if c.ten in k['dat']}
khung = lambda t: int(round(t*24))+1

def kiem(ten, dt, quay=0, noi='phong', s=93, ngang=0.):
    p = Phim(noi, giay=7); a = p.dien_vien(ten, s=s, ngang=ngang, quay=quay); het = a.lam(.5, dt); l = a.lenh[-1]; k, H, C = do(a); i0, i1, i2 = khung(.3), khung(l.t1-l.ra*.35), khung(min(het+1.5, 6.9)); nhan_ = f'{ten} {dt} {noi}'
    # thú bốn chân lộn kiểu người thì cuối động tác đang chống hai chân sau: hông đưa tới trước khi hạ bốn chân xuống, chân sau vẫn phải đứng yên
    xa = np.linalg.norm(H[i2, :2]-H[i0, :2])/a.L; lui = np.linalg.norm(H[i2, :2]-H[i1, :2]); sau = [q for t, q in C.items() if t.startswith('chan')]
    truot = max([float(np.linalg.norm(np.diff(q[i1:, :2], axis=0), axis=1).sum()) for q in sau] or [0.]); giat = float(np.linalg.norm(np.diff(H[i0:], axis=0), axis=1).max())
    print(f'{nhan_}: đi xa {xa:.2f} chân, hông dời lại {lui:.3f} m, chân trượt {truot:.3f} m, hông nhanh nhất {giat:.3f} m/khung', flush=True)
    sai(xa > (.25 if 'sút' in dt or 'đá' in dt else .9), f'{nhan_}: không ở lại chỗ mới, chỉ còn cách {xa:.2f} chân'); sai(lui < max(.08*a.L, .03)+(.85*a.L if a.X.kieu == 'bon_chan' and dt[0] != '4' else 0), f'{nhan_}: hông trượt lại {lui:.3f} m'); sai(truot < .03*a.L+.003, f'{nhan_}: bàn chân trượt {truot:.3f} m sau khi tiếp đất')
    return a, k, H, C

def dat(p, x, y, z):
    from may_quay import can
    c = can(p); c.quanh(np.array([[x, y, z]])); return c.cao_dat(x, y, z+1.2)

if __name__ == '__main__':
    for ten in ('be_na', 'Vịt Vàng', 'Cò Trắng Lặn Lội', 'Hổ Lửa', 'dv_tra_sua', 'Cua Càng Đỏ', 'Ốc Mượn Hồn', 'Nhện Tơ Tím', 'Rắn Lục'):
        for dt in ('nhào lộn', 'nhảy xa'): kiem(ten, dt, 40)
    kiem('Chó Đốm', '4 vồ', 40); kiem('Chó Đốm', 'nhào lộn'); kiem('Vịt Vàng', 'đá bóng')
    # lệnh sau tính từ chỗ mới; đi tới mét tuyệt đối vẫn tới đúng mét đó; hai cú nối nhau cộng dồn
    p = Phim('phong', giay=17); a = p.dien_vien('be_na', s=93, ngang=0); t = a.lam(.5, 'nhào lộn'); s1 = 93+a._s(t); t = a.lam(t, 'nhào lộn'); s2 = 93+a._s(t); den = a.di(t+.3, s=99, ngang=1.); a.lam(den+.2, 'nhảy xa'); k, H, C = do(a); P = lambda q, n: np.array(a._toa(q, n)[0])[:2]
    sai(s1-93 > 1.5*a.L and abs((s2-s1)-(s1-93)) < .05*a.L, f'hai cú lộn nối nhau: {s1-93:.2f} m rồi {s2-s1:.2f} m'); e = np.linalg.norm(k['pos'][khung(den+.1), :2]-P(99, 1.)); sai(e < .01, f'đi tới mét 99 mà lệch {e:.3f} m'); v = np.linalg.norm(np.diff(k['pos'][:, :2], axis=0), axis=1)*24; d = k['pos'][khung(t+.3):khung(den), :2]-P(99, 1.); sai((np.diff(np.linalg.norm(d, axis=1)) < 1e-3).all(), 'đi tiếp sau khi lộn mà có lúc lùi lại'); sai(np.linalg.norm(k['pos'][khung(16), :2]-P(99, 1.)) > 1.9*a.L, 'nhảy xa sau khi đi không ở lại chỗ mới')
    # thân ngoài đời lúc đang lộn phải y nguyên như khi không dời gốc, kể cả lúc sắp đứng dậy
    import dien_vien as DV
    for ten, dt in (('be_na', 'nhào lộn'), ('Chó Đốm', '4 vồ'), ('Vịt Vàng', 'nhảy xa')):
        ra = []
        for tat in (0, 1):
            cu = getattr(DV, '_do_doi', None)
            if tat and cu: DV._do_doi = lambda X, l: None
            p = Phim('phong', giay=5); a = p.dien_vien(ten, s=93, ngang=0, quay=30); a.lam(.5, dt); ra.append((do(a), a.lenh[0], a.L)); 
            if cu: DV._do_doi = cu
        (k, H, C), l, L = ra[0]; _, H2, C2 = ra[1][0]; i = khung(l.t1-l.ra*.35)-2; e = max(np.linalg.norm(H[:i]-H2[:i], axis=1).max(), *(np.linalg.norm(C[q][:i]-C2[q][:i], axis=1).max() for q in C)); print(f'{ten} {dt}: thân lệch nhiều nhất {e*1000:.2f} mm trước khi rời động tác'); sai(e < .01*L+.001, f'{ten} {dt}: dời gốc làm thân nhích {e:.4f} m')
    p = Phim('phong', giay=5)
    for i, (ten, ds) in enumerate((('be_na', ('ngồi', 'vẫy tay', 'cúi chào', 'nhảy lên', 'ngã', 'lộn trên không')), ('Chó Đốm', ('ngồi', '4 ngồi', 'chào khán giả', 'nhảy lên')))):
        for dt in ds: a = p.dien_vien(ten, s=93+i, ngang=i); a.lam(.5, dt); sai(not getattr(a, '_doi_goc', list)(), f'{ten} {dt}: đứng tại chỗ mà lại bị dời gốc')
    # lộn xong mới bắt tay, mới lên đường tiếp: người kia phải đi tới chỗ mới
    p = Phim('phong', giay=12); a = p.dien_vien('be_na', s=93, ngang=0); b = p.dien_vien('Hổ Lửa', s=96, ngang=0, quay=180); t = a.lam(.5, 'nhào lộn'); x = a._s(t); het = p.tuong_tac('bat_tay', t+1.5, a, b); ka, kb = a._dung_san(), b._dung_san(); i = khung(t+2.5)
    sai(x > 1.5*a.L and abs(a._vi_tri(t+2.5)[0][0]-ka['pos'][i, 0]) < .01 and np.linalg.norm(ka['pos'][i, :2]-np.array(a._toa(93+x, 0)[0])[:2]) < .25, 'bắt tay sau khi lộn: không đứng ở chỗ mới'); sai(np.linalg.norm(ka['pos'][i, :2]-kb['pos'][i, :2]) < 1.2, 'bắt tay sau khi lộn: hai người đứng xa nhau'); e = np.linalg.norm(ka['R'].P[i, a.X.chi['tay_P'].ban]@quanh(LEN, ka['h'][i:i+1])[0].T+ka['pos'][i]-kb['R'].P[i, b.X.chi['tay_P'].ban]@quanh(LEN, kb['h'][i:i+1])[0].T-kb['pos'][i]); print(f'bắt tay sau khi lộn: hai cổ tay cách {e:.3f} m'); sai(e < .3, f'bắt tay sau khi lộn: tay không gặp nhau, cách {e:.2f} m')
    # lộn qua mép vỉa hè, hai chiều: lúc tiếp đất bàn chân không lún, không lơ lửng quá 1 cm
    for ten, cho in (('be_na', ((6.6, -90), (5.6, 90), (5.2, 90))), ('Vịt Vàng', ((6.15, -90), (5.85, 90), (5.75, 90))), ('Chó Đốm', ((6.6, -90), (5.6, 90), (5.2, 90)))):      # mép vỉa hè ở 5,95 m
        for ngang, quay in cho:
            p = Phim('mau_pho_tet', giay=6); a = p.dien_vien(ten, s=100, ngang=ngang, quay=quay); a.lam(.5, 'nhào lộn'); l = a.lenh[0]; k, H, C = do(a); z0 = float(k['pos'][5, 2]); x = []
            for t in np.arange(l.t1-l.ra*.35-.3, 5.5, .1):
                i = khung(t)
                for c, q in C.items():
                    if c.startswith('chan') and k['dat'][c][2][i] > .95: x.append(q[i, 2]-max(dat(p, q[i, 0]+u, q[i, 1]+w, q[i, 2]) for u, w in ((0, 0), (.02, 0), (-.02, 0), (0, .02), (0, -.02))))
            if not x: loi.append(f'{ten}: lộn qua vỉa hè mà chân không chạm đất'); continue
            print(f'{ten} lộn từ {ngang} hướng {quay}: đất đổi {k["pos"][-1, 2]-z0:+.3f} m, chân lún {-min(x)*100:.1f} cm, lơ lửng {max(x)*100:.1f} cm', flush=True); sai(min(x) > -.01 and max(x) < .01, f'{ten} lộn từ {ngang}: lún {-min(x):.3f}, lơ lửng {max(x):.3f} m')
    assert not loi, '\n'.join(loi)
    print('xong')
