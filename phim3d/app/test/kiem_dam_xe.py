"""Lời nhắc "đâm vào nhau": lên, xuống xe và đứng nói chuyện cạnh xe đỗ thì không được nhắc nhầm; xe chạy qua người, người đứng trong xe thì vẫn phải nhắc.  In ra số câu nhắc của từng cảnh."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import phim, len_xe as LX, xe_song
ra = []; phim.canh_bao = lambda c: ra.append(c)
import hieu_ung; hieu_ung.__dict__.get('canh_bao') and setattr(hieu_ung, 'canh_bao', phim.canh_bao)

def dem(lam):
    ra.clear(); p = phim.Phim('phong', giay=8); lam(p); p.may_dung(p.ven_duong(50, 8, 4), p.ven_duong(60, 0, 1), 30); p.hoan_tat(); return [c for c in ra+list(getattr(p, 'nhac_hu', [])) if 'đâm vào nhau' in c]

def len_xuong(k):
    def lam(p):
        x = p.them(k, s=60, lan=0, toc_do=0); cx, cy = LX.cac_cho(x)['lai']['cua']; a = p.dien_vien('anh_tuan', s=60-cy-1.5, ngang=cx*1.5); t = a.len_xe(.1, x, 'lai'); d = a.xuong_xe(t+.8); a.di(d+.3, ngang=4.6, den=d+2.3)
    return lam
def canh_xe(p): x = p.them('lam_lam', s=60, lan=0, toc_do=0); a = p.dien_vien('anh_tuan', s=60, ngang=x._do()['hi'][0]+.35, quay=90); a.lam(1, 'vẫy', den=4)
def can_nguoi(p): p.them('lam_lam', s=52, lan=0, toc_do=6); p.dien_vien('anh_tuan', s=62, ngang=0)
def dung_trong(p): p.them('lam_lam', s=60, lan=0, toc_do=0); p.dien_vien('be_na', s=60, ngang=.3)
def len_xe_khac(p): x = p.them('lam_lam', s=60, lan=0, toc_do=0); p.them('gio', s=52, lan=1.9, toc_do=7); p.dien_vien('anh_tuan', s=60.8, ngang=1.9).len_xe(1.2, x, 'lai')      # đứng chờ giữa làn xe khác đang chạy tới

if __name__ == '__main__':
    kq = {k: len(dem(len_xuong(k))) for k in xe_song.XE}; kq['canh_xe'] = len(dem(canh_xe)); kq.update({f.__name__: len(dem(f)) for f in (can_nguoi, dung_trong, len_xe_khac)}); print(json.dumps(kq))
