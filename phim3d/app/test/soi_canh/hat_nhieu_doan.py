from phim import Phim, Doan
def mot(p):
    a = p.dien_vien('be_na', s=72, ngang=3)
    p.nhac('nhac_vui', to=.6)
    p.may_theo(a)
def hai(p):
    a = p.dien_vien('be_na', s=72, ngang=3)
    x = p.hat(a, 0, bai='Nắng lên rồi dậy thôi')
    p.may_theo(a)
def tao():
    return [Doan('rung', 3, mot), Doan('rung', 9, hai)]
# giay=12
