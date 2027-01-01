"""Người đang nói có bị con khác che mặt không: đặt máy cứng rồi đo phần mặt thấy được và câu nhắc. Cần bpy."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'))
import phim, phan_canh
phan_canh.theo_doi(phim); hong = []


def thu(ten, ga, sa, muon, nhac, sau=False, xe=False):
    phan_canh.LOI.clear(); p = phim.Phim('pho', giay=4)
    if xe: a, b = p.them('mau_vit', s=200, lan=-1.9, toc_do=0), p.them('bac_buyt', s=200+sa, lan=-1.9+ga, toc_do=0); m = dict(lech=(0, -16, 1.6), nhin=(0, 0, 1.4))
    else: a, b = p.dien_vien('be_na', s=200, ngang=1), p.dien_vien('anh_tuan', s=200+sa, ngang=1+ga); m = dict(lech=(0, 5 if sau else -5, 1.1), nhin=(0, 0, .9))
    a.noi(.4, 'Hôm nay trời đẹp quá, mình đi chơi nhé cả nhà!'); p.may_theo(a, tu=0, rung=0, **m); r = phan_canh.so_lieu(p); x = [w for _, w in r['loi'][0]['thay']]; co = [c for c in r['nhac'] if 'đứng che quá nửa mặt' in c]
    tot = all(muon[0] <= w <= muon[1] for w in x) and bool(co) == nhac; print('ĐẠT ' if tot else 'HỎNG', ten, x, co, flush=True); hong.extend([] if tot else [ten])


thu('đứng cạnh', 1, 0, (1, 1), False); thu('đứng chắn phía trước', 0, 1, (0, .1), True); thu('đứng phía sau', 0, -1, (1, 1), False); thu('lệch nửa mét', .5, 1, (.9, 1), False); thu('quay lưng', 1, 0, (0, 0), False, sau=True); thu('xe bị xe che', 0, 7, (0, .2), True, xe=True); thu('xe cạnh xe', 3.8, 0, (1, 1), False, xe=True)
print('HỎNG: '+', '.join(hong) if hong else 'TẤT CẢ ĐẠT'); sys.exit(bool(hong))
