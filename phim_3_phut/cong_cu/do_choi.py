"""Tự dựng đạo cụ của phim (mũ sinh nhật, nến có lửa) thành lưới .npz đúng khuôn kho tài nguyên của app.
    python do_choi.py <thư mục chương>      -> dv_*.npz và tai_nguyen.json cạnh canh.py"""
import json, math, os, sys
import numpy as np


class Lam:
    def __init__(s): s.V, s.T, s.C, s.M, s.vl = [], [], [], [], []
    def chat(s, nham=.5, kim=0., sang=0.): s.vl.append([nham, kim, sang, 0.]); return len(s.vl)-1
    def xoay(s, bien, mau, vl, n=40, tam=(0, 0, 0), vong=12):
        """Vật tròn xoay: bien = [(bán kính, cao)]. mau(góc 0..1, cao 0..1) -> (r, g, b) 0..255."""
        goc = len(s.V); P = np.array(bien, float); z = np.interp(np.linspace(0, len(P)-1, vong*(len(P)-1)+1), range(len(P)), P[:, 1]); r = np.interp(np.linspace(0, len(P)-1, len(z)), range(len(P)), P[:, 0])
        for a, b in zip(r, z):
            for i in range(n): w = 2*math.pi*i/n; s.V.append((tam[0]+a*math.cos(w), tam[1]+a*math.sin(w), tam[2]+b))
        for j in range(len(z)-1):
            for i in range(n):
                q = [goc+j*n+i, goc+j*n+(i+1) % n, goc+(j+1)*n+(i+1) % n, goc+(j+1)*n+i]; m = mau((i+.5)/n, (j+.5)/(len(z)-1))
                for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): s.T.append(t); s.C += [m]*3; s.M.append(vl)
    def cau(s, R, mau, vl, tam, det=1., n=20): s.xoay([(max(1e-3, R*math.sin(math.pi*k/12)), -R*det*math.cos(math.pi*k/12)) for k in range(13)], lambda a, b: mau, vl, n, tam, 1)
    def ghi(s, tep): np.savez(tep, dinh=np.array(s.V, '<f4'), mat=np.array(s.T, '<i4'), mau=np.array(s.C, 'u1'), vl_mat=np.array(s.M, 'u1'), vl=np.array(s.vl, '<f4'))


def mu():
    """Mũ nón sinh nhật: sọc xoắn vàng, xanh, quả bông trắng trên chóp, viền bông dưới vành. Cao 1 m, đặt bằng co=..."""
    k = Lam(); g = k.chat(.45); b = k.chat(.9)
    k.xoay([(.42, .04), (.02, 1.)], lambda a, z: ((255, 205, 40), (40, 150, 255), (255, 255, 255))[int((a*3+z*2.2) % 1*3)], g, 48, vong=28)
    for i in range(18): w = 2*math.pi*i/18; k.cau(.085, (255, 255, 255), b, (.42*math.cos(w), .42*math.sin(w), .07), n=10)
    k.cau(.14, (255, 90, 120), b, (0, 0, 1.03)); return k


def nen(lua=True):
    """Nến sọc xoắn đỏ trắng cao 1 m, ngọn lửa hai lớp tự sáng."""
    k = Lam(); g = k.chat(.4); k.xoay([(.13, 0.), (.13, .72), (.02, .74)], lambda a, z: (255, 255, 250) if (a+z*2.) % .5 < .25 else (60, 140, 255), g, 40, vong=24)
    d = k.chat(.8); k.xoay([(.02, .72), (.02, .82)], lambda a, z: (50, 40, 40), d, 8, vong=1)
    if lua:
        n = k.chat(.6, 0, .75); t = k.chat(.6, 0, 1.)
        k.xoay([(.01, .78), (.13, .88), (.17, .98), (.12, 1.14), (.05, 1.29), (.004, 1.4)], lambda a, z: (255, int(120+60*(1-z)), 20), n, 24, vong=3)
        k.cau(.12, (255, 240, 130), t, (0, -.085, .97), 1.5); k.cau(.12, (255, 240, 130), t, (0, .085, .97), 1.5)
    return k


if __name__ == '__main__':
    d = sys.argv[1]; ds = dict(dv_musn01=('Mũ sinh nhật', mu()), dv_nenlua=('Nến có lửa', nen()), dv_nentat=('Nến đã tắt', nen(False)))
    for ma, (_, k) in ds.items(): k.ghi(os.path.join(d, ma+'.npz'))
    with open(os.path.join(d, 'tai_nguyen.json'), 'w', encoding='utf-8') as f: json.dump({ma: dict(nhom='do_vat', ten=t, tep=ma+'.npz') for ma, (t, _) in ds.items()}, f, ensure_ascii=False)
