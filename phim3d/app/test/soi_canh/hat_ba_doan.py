# giay=20
from phim import Phim, Doan
def mot(p):
    a = p.dien_vien('be_na', s=72, ngang=3); p.nhac('nhac_vui', to=.6); a.noi(.5, 'Mình cùng đi chơi nhé!'); p.may_theo(a)
def hai(p):
    a = p.dien_vien('be_na', s=72, ngang=3); b = p.dien_vien('anh_tuan', s=72, ngang=4.3, ); p.hat([a, b], 1, bai='Nắng lên rồi dậy thôi'); p.may_theo(a)
def ba(p):
    a = p.dien_vien('anh_tuan', s=90, ngang=3); a.noi(1, 'Hay quá!'); p.may_theo(a)
def tao():
    return [Doan('rung', 4, mot), Doan('rung', 10, hai), Doan('rung', 6, ba)]
