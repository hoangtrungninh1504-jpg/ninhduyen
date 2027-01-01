from phim import Phim
def tao():
    p = Phim('phong', giay=14)
    a = p.dien_vien('be_na', s=72, ngang=1); b = p.dien_vien('ong_noi', s=72, ngang=-1); m = p.dien_vien('Mèo Mướp', s=72, ngang=2.4)
    a.noi(.3, 'Ông ơi hát đi ạ!'); m.noi(2, 'Meo meo!')
    print('XONG1', p.hat(a, 4)); print('XONG2', p.hat(b, 12.5, bai='Nắng lên rồi dậy thôi', giong='ba'))
    p.may_theo(a)
    return p
