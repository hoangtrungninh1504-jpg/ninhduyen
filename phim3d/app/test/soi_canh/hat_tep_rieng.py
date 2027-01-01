from phim import Phim
def tao():
    p = Phim('rung', giay=12)
    a = p.dien_vien('be_na', s=72, ngang=3); x = p.them('lam_lam', s=62, toc_do=0)
    p.nhac('nhac_vui', to=.6)
    x = p.hat([a, x], 3, tep='bai.wav')
    print('XONG', float(x), x.cau, x.nhip)
    p.may_theo(a)
    return p
