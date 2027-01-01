"""Lộn xong, nhảy xong không con nào giật xoay trong một khung hay xoay thừa sau khi chạm đất.  python kiem_lon_giat.py [tên...]; không ghi tên thì đo các dáng thân tiêu biểu."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'nguon'))
import numpy as np
from phim import Phim

def do(ten, dt):      # (xoay hông nhiều nhất trong một khung, tổng xoay sau khi đã đứng yên), độ
    p = Phim('phong', giay=5); a = p.dien_vien(ten, s=93, ngang=0); a.lam(.5, dt); G = a._dung_san()['R'].G[:, a.X.vai_tro['hong']]
    g = np.degrees(np.arccos(np.clip((np.einsum('tij,tij->t', G[1:], G[:-1])-1)/2, -1, 1))); return float(g.max()), float(g[62:110].sum())

if __name__ == '__main__':
    loi = []
    for ten in sys.argv[1:] or ('Cua Càng Đỏ', 'Ốc Mượn Hồn', 'Chó Đốm', 'Vẹt Xanh', 'Hổ Lửa', 'dv_tra_sua'):
        for dt in ('nhào lộn', 'lộn trên không'):
            m, s = do(ten, dt); print(ten, dt, round(m), round(s))
            if m > 45 or s > 60: loi.append(f'{ten} {dt}: giật {m:.0f} độ một khung, xoay thừa {s:.0f} độ')
    assert not loi, loi
