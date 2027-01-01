from phim import Phim
def tao():
    p = Phim('pho', giay=9)
    xe = p.them('bac_buyt', s=200, lan=2, toc_do=0)
    for i, (m, c) in enumerate((('Cáo Lém', 'ben'), ('co_lan', 'sau'), ('cu_ti', 'sau_2'), ('anh_tuan', 'sau_3'))):
        try: n = p.dien_vien(m, s=201+i*.9, ngang=-1.5-.5*(i % 2)); print('XONG', m, n.len_xe(.2+.2*i, xe, c))
        except Exception as e: print('LOI', m, e)
    p.may_dung(p.ven_duong(207, -7, 2.6), p.ven_duong(201, -.5, 1), 34)
    return p
