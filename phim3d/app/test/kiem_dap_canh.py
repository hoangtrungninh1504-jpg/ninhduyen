"""Chim, dơi vỗ cánh thì cánh phải đập thật, lượn thì giang cánh gần như yên, đứng thở thì cánh khép."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'nguon'))
import numpy as np
from phim import Phim

def canh(ten, dt):      # bàn cánh lên xuống bao nhiêu so với đầu, tính theo chiều dài con vật
    p = Phim('phong', giay=3); a = p.dien_vien(ten, s=93, ngang=0)
    if dt: a.lam(0, dt, den=3)
    R = a._dung_san()['R']; c = a.X.chi['tay_T']; q = (R.P[24:60, c.ban]-R.P[24:60, a.X.vai_tro['dau']])[:, 2]
    return float(np.ptp(q)/a.X.L)

if __name__ == '__main__':
    for ten in ('Vẹt Xanh', 'cv_doi'):
        vo, luon, yen = (canh(ten, d) for d in ('chim vỗ cánh', 'chim lượn', None)); print(ten, round(vo, 2), round(luon, 2), round(yen, 2)); assert vo > .8, 'vỗ cánh mà cánh không đập'; assert luon < .6, 'lượn mà cánh đập'; assert yen < .2
