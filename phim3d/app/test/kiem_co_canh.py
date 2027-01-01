"""Thứ tự cỡ cảnh: đầu nhân vật phải to dần từ đại cảnh, toàn, trung, cận tới đặc tả, với mọi loại nhân vật, khung ngang lẫn dọc. Cần bpy.

    python kiem_co_canh.py [ngang|doc] [mã nhân vật...]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'))
import numpy as np, phim, may_quay as Q
DOC = 'doc' in sys.argv[1:2]; phim.TI_LE = phim.chuyen_canh.TI_LE = 9/16 if DOC else 16/9
XE = ['ho', 'soi', 'te', 'sau', 'mau_vit', 'gio', 'dom_dom', 'ben_ut', 'bac_buyt', 'cuu_hoa']
DV = ['be_na', 'anh_tuan', 'Hổ Lửa', 'Thỏ Bông', 'Chó Đốm', 'Ngựa Nâu', 'Rùa Đủng Đỉnh', 'Gà Trống Gáy', 'Cú Đêm', 'Cá Cảnh Sọc Vàng', 'Cá Mập Răng Khểnh', 'Rắn Lục', 'Bạch Tuộc Tím', 'Bướm Xuân', 'rb_ti_tach', 'qv_mot_mat', 'dv_tra_sua']
hong = []
for ma in sys.argv[2:] or XE+DV:
    p = phim.Phim('pho', giay=len(Q.BAC)); n = p.them(ma, s=196, lan=-1.9, toc_do=0) if ma in XE or ma.startswith('mau_') else p.dien_vien(ma, s=196, ngang=2)
    for i, co in enumerate(Q.BAC): p.quay('ngang_mat', n, tu=i, den=i+1, co=co, goc=20, rung='khong')
    p.hoan_tat(); ra = []
    for c in p._cu_may:
        c.giai(); i = np.flatnonzero(c.trong)[12]; x, y, _ = c.chieu(c.r, c._khoi(n, 'mat')); ra.append(float((y[i].max()-y[i].min())/2))
    buoc = [b/a for a, b in zip(ra, ra[1:])]; tot = min(buoc) >= 1.12
    print('ĐẠT ' if tot else 'HỎNG', ma, ' '.join(f'{co} {v:.2f}' for co, v in zip(Q.BAC, ra)), '| mỗi bậc gấp', ' '.join(f'{b:.2f}' for b in buoc), flush=True); hong += [] if tot else [ma]
print('HỎNG: '+', '.join(hong) if hong else 'TẤT CẢ ĐẠT'); sys.exit(bool(hong))
