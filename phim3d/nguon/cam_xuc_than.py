"""Cảm xúc cả người: nét mặt, dáng thân, tay, nhịp thở, nhịp chuyển động. Chỉ cần numpy và tuong_tac.py.

    th = Than(ket_qua_dung)
    c = DongCam('binh_thuong').dat(1, 'vui', .6).dat(3, {'nguong': .7, 'vui': .3}, trong=.8)
    d = chong(th, dong_tac_di, c, giay=6)      # chồng lên động tác đang làm (đi mà buồn), ra động tác theo hợp đồng DOT_2.md
    d = dung_im(th, c, giay=6)                 # đứng tại chỗ mà diễn

Động tác ra: bpm 60 nên nhịp là giây; mốc từng khung; có 'nut' cho mặt, 'cham' đã dời theo nhịp mới, 'cho' nếu động tác gốc có đường đi.
muc 0..1: dưới khoảng .35 chỉ có nét mặt và dáng nhẹ, mạnh dần thì tay mới tham gia. Tay đang bận (giơ cao, cầm đồ, chạm) thì cảm xúc nhường,
chỉ còn mặt, đầu, thân. Động tác có 'di' (dong_tac.py) hoặc 'cho' đều được; kết quả luôn ghi 'cho' = [(giây, x, y, hướng)]. Bàn chân giữ đúng chỗ của động tác gốc bằng IK; buồn, mệt thì bước ngắn lại và đường đi ngắn theo.
giu_nhip=True: không đổi nhanh chậm, dùng khi nhảy theo nhạc.

Góc theo tuong_tac.py. Dáng thân: x dương cúi ra trước, y dương nghiêng sang trái, z dương quay sang trái. Tay thả: (dang ra, đưa trước, gập khuỷu) độ.
"""
import math
import numpy as np
from tuong_tac import A_, BEN, I3, Than, don, do_sau, goc_euler, mat_ngoai, muot, phan_goc, quat, ma_tran, quay, slerp, bung_truoc, nua_vai

GIOI_HAN = dict(may=(-1, 1), cuoi=(-1, 1), ham=(0, 1), tron=(0, 1), nham_mat=(0, 1), nhin_x=(-1, 1), nhin_z=(-1, 1), buon=(0, 1))


def _c(ten, nut, than=None, hong=(0, 0, 0), tay=None, tha=(0, 0, 0), ngon=.18, tho=(15, 1.), toc=1., bien=1., buoc=1., rung=()):
    return dict(ten=ten, nut=nut, than=than or {}, hong=hong, tay=tay, tha=tha, ngon=ngon, tho=tho, toc=toc, bien=bien, buoc=buoc, rung=rung)


# rung: (khớp hoặc 'hong_x/y/z' (phần bề dài chân) hoặc nút mặt, trục 0..2, biên độ, lần mỗi giây, lệch pha, kiểu)
#   kiểu: sin; nhun (nảy lên); run (run rẩy); cuoi (từng tràng); nac (nức từng cơn); nhieu (lang thang êm); gat (gục từ từ rồi giật dậy); ngap; liec (đảo mắt từng cái)
CAM_XUC = {
    'binh_thuong': _c('Bình thường', dict(may=0, cuoi=.12)),
    'vui': _c('Vui', dict(cuoi=.85, may=.35, ham=.1), dict(nguc=(-4, 0, 0), dau=(-4, 3, 0)), (0, 0, -.012), None, (12, 6, 34), .2, (19, .8), 1.1, 1.15, 1.05, [('hong_z', 0, .03, 1.7, 0, 'nhun'), ('nguc', 1, 2.5, .85, 0, 'sin'), ('dau', 1, 4, .85, .6, 'sin')]),
    'hao_hung': _c('Hào hứng', dict(cuoi=1, may=.7, ham=.4), dict(nguc=(-7, 0, 0), dau=(-9, 0, 0)), (0, 0, -.03), 'gio_cao', (10, 10, 50), .8, (26, .9), 1.25, 1.25, 1.1, [('hong_z', 0, .06, 2.1, 0, 'nhun'), ('nguc', 2, 5, 1.05, 0, 'sin'), ('dau', 1, 3, 1.05, 0, 'sin')]),
    'cuoi_lan': _c('Cười lăn', dict(cuoi=1, ham=.7, nham_mat=.75, may=.25), dict(hong=(8, 0, 0), lung=(12, 0, 0), nguc=(10, 0, 0), dau=(-16, 0, 0)), (0, .05, -.09), 'om_bung', (8, 12, 40), .3, (24, 1.4), .85, .8, .7, [('nguc', 0, 4.5, 4.4, 0, 'cuoi'), ('dau', 0, 5, 4.4, 1, 'cuoi'), ('hong_z', 0, .012, 4.4, 0, 'cuoi'), ('lung', 0, 9, .33, 0, 'sin'), ('lung', 1, 5, .27, 1, 'sin'), ('ham', 0, .22, 4.4, 0, 'cuoi')]),
    'hanh_phuc': _c('Hạnh phúc', dict(cuoi=.95, nham_mat=.4, may=.35), dict(nguc=(-5, 0, 0), dau=(-4, 8, 0)), (0, 0, 0), 'om_ma', (10, 8, 30), .2, (13, 1.4), 1., 1.1, 1.05, [('hong', 1, 2.5, .45, 0, 'sin'), ('dau', 1, 4, .45, .5, 'sin'), ('hong_x', 0, .025, .45, 0, 'sin')]),
    'yeu': _c('Yêu', dict(cuoi=.7, nham_mat=.22, may=.3, buon=.2), dict(nguc=(-4, 0, 0), dau=(2, 12, 0)), (0, 0, 0), 'om_nguc', (4, 10, 30), .2, (14, 1.7), .9, .95, .95, [('hong', 1, 2, .4, 0, 'sin'), ('nguc', 1, 2, .4, .4, 'sin'), ('hong_x', 0, .02, .4, 0, 'sin')]),
    'xuc_dong': _c('Xúc động', dict(cuoi=.35, buon=.75, nham_mat=.3, may=.15), dict(nguc=(3, 0, 0), dau=(6, 7, 0)), (0, 0, 0), 'tay_len_tim', (0, 6, 20), .2, (17, 1.8), .85, .85, .9, [('nguc', 0, 1.2, 2.3, 0, 'nac'), ('dau', 0, 1.5, .3, 0, 'nhieu')]),
    'nguong': _c('Ngượng', dict(cuoi=.45, buon=.35, may=.1, nhin_x=.55, nhin_z=-.55, nham_mat=.15), dict(lung=(4, 0, 0), nguc=(5, 0, 6), dau=(15, 9, -20)), (0, 0, -.012), 'dan_tay', (-4, 10, 26), .3, (18, .8), .85, .75, .8, [('hong', 2, 6, .55, 0, 'sin'), ('nguc', 2, -4, .55, .3, 'sin'), ('dau', 1, 3, .55, .8, 'sin'), ('nhin_x', 0, .35, .4, 0, 'liec')]),
    'tu_hao': _c('Tự hào', dict(cuoi=.6, nham_mat=.32, may=.15), dict(lung=(-4, 0, 0), nguc=(-9, 0, 0), dau=(-8, 0, 0)), (0, -.02, 0), 'chong_hong', (16, -4, 26), .5, (12, 1.8), .95, 1.15, 1.1, [('dau', 2, 7, .22, 0, 'sin'), ('nguc', 2, 2, .22, .4, 'sin')]),
    'thanh_than': _c('Thanh thản', dict(cuoi=.45, nham_mat=.8, may=.15), dict(nguc=(-4, 0, 0), dau=(-9, 3, 0)), (0, 0, 0), None, (5, 0, 8), .15, (8, 2.6), .8, .9, .95, [('hong', 1, 1.2, .16, 0, 'sin'), ('dau', 1, 2, .16, .5, 'sin')]),
    'to_mo': _c('Tò mò', dict(may=.8, cuoi=.2, tron=.15), dict(hong=(5, 0, 0), lung=(6, 0, 0), nguc=(5, 0, 0), dau=(-8, 13, 0)), (0, .02, -.015), 'cam_cam', (4, 14, 40), .3, (16, .9), .9, .9, .85, [('dau', 2, 13, .3, 0, 'nhieu'), ('dau', 1, 6, .24, 1, 'nhieu'), ('nhin_x', 0, .6, .5, 0, 'liec')]),
    'nghi_ngo': _c('Nghi ngờ', dict(may=-.6, nham_mat=.42, cuoi=-.3, nhin_x=-.55), dict(nguc=(-3, 0, 6), dau=(3, 9, 16)), (0, .01, 0), 'khoanh_tay', (4, 8, 20), .3, (13, 1.), .9, .85, .9, [('dau', 1, 3, .2, 0, 'nhieu'), ('nhin_x', 0, .25, .35, 0, 'liec')]),
    'ghen_ti': _c('Ghen tị', dict(may=-.8, cuoi=-.55, nham_mat=.3, nhin_x=.8), dict(lung=(4, 0, 0), nguc=(4, 0, -10), dau=(7, -5, -20)), (0, 0, 0), 'khoanh_tay', (2, 6, 24), .7, (21, 1.2), 1., .9, .95, [('nguc', 1, 1.5, .5, 0, 'nhieu'), ('nhin_x', 0, .3, .4, 0, 'liec')]),
    'chan': _c('Chán', dict(nham_mat=.52, cuoi=-.4, may=-.05, nhin_z=.35, nhin_x=.4), dict(hong=(0, 4, 0), lung=(9, -4, 0), nguc=(7, -3, 0), dau=(9, 15, 0)), (.05, 0, -.03), None, (-3, 5, 4), .12, (9, 2.4), .75, .65, .8, [('dau', 2, 9, .13, 0, 'nhieu'), ('lung', 1, 3, .1, 0, 'nhieu'), ('nhin_x', 0, .5, .25, 0, 'liec')]),
    'met': _c('Mệt', dict(nham_mat=.55, buon=.5, ham=.2, cuoi=-.3), dict(hong=(8, 0, 0), lung=(13, 0, 0), nguc=(11, 0, 0), dau=(12, 4, 0)), (0, .06, -.085), None, (-6, 24, 6), .1, (32, 2.6), .65, .6, .7, [('dau', 0, 4, .25, 0, 'nhieu'), ('hong', 1, 2, .2, 0, 'nhieu'), ('ham', 0, .08, .53, 0, 'sin')]),
    'buon': _c('Buồn', dict(buon=.95, cuoi=-.8, nham_mat=.35, nhin_z=-.6), dict(lung=(9, 0, 0), nguc=(12, 0, 0), dau=(22, 5, 0)), (0, .02, -.02), None, (-5, 10, 6), .15, (10, 1.9), .65, .5, .68, [('dau', 2, 4, .15, 0, 'nhieu'), ('nguc', 1, 1.5, .12, 0, 'nhieu')]),
    'that_vong': _c('Thất vọng', dict(buon=.7, cuoi=-.7, nham_mat=.65, may=-.1), dict(lung=(8, 0, 0), nguc=(9, 0, 0), dau=(17, 0, 0)), (0, .02, -.03), 'do_tran', (-4, 6, 6), .15, (10, 2.4), .7, .6, .75, [('dau', 2, 6, .5, 0, 'sin')]),
    'khoc': _c('Khóc', dict(buon=1, cuoi=-1, nham_mat=.85, ham=.35), dict(lung=(9, 0, 0), nguc=(11, 0, 0), dau=(17, 0, 0)), (0, .03, -.045), 'lau_mat', (-2, 14, 20), .5, (24, 1.6), .7, .55, .65, [('nguc', 0, 4.5, 2.5, 0, 'nac'), ('dau', 0, 4, 2.5, .8, 'nac'), ('hong_z', 0, .012, 2.5, 0, 'nac'), ('ham', 0, .25, 2.5, 0, 'nac')]),
    'gian': _c('Giận', dict(may=-1, cuoi=-.65), dict(lung=(5, 0, 0), nguc=(4, 0, 0), dau=(6, 0, 0)), (0, 0, -.02), None, (20, 0, 30), 1., (25, 1.7), 1.18, 1.2, 1.08, [('nguc', 2, 2, .7, 0, 'nhieu'), ('dau', 0, 1.2, 9, 0, 'run')]),
    'tuc_dien': _c('Tức điên', dict(may=-1, cuoi=-.85, ham=.65), dict(hong=(5, 0, 0), lung=(7, 0, 0), nguc=(3, 0, 0), dau=(-6, 0, 0)), (0, .02, -.055), 'gio_dam', (28, 6, 55), 1., (42, 1.9), 1.35, 1.35, 1.15, [('dau', 2, 5, 3.1, 0, 'sin'), ('nguc', 0, 1.6, 11, 0, 'run'), ('dau', 0, 1.8, 11, 1, 'run'), ('hong_z', 0, .03, 1.55, 0, 'nhun'), ('ham', 0, .15, 3.1, 0, 'sin')]),
    'quyet_tam': _c('Quyết tâm', dict(may=-.6, cuoi=.3), dict(lung=(2, 0, 0), nguc=(-6, 0, 0), dau=(3, 0, 0)), (0, 0, -.015), 'nam_truoc', (10, 6, 30), 1., (16, 1.8), 1.12, 1.15, 1.08, [('nguc', 0, 1.5, .8, 0, 'sin')]),
    'nham_hiem': _c('Nham hiểm', dict(may=-.9, cuoi=.8, nham_mat=.25, nhin_x=.3), dict(lung=(8, 0, 0), nguc=(12, 0, 0), dau=(5, 7, -8)), (0, .03, -.035), 'xoa_tay', (4, 22, 50), .3, (17, 1.1), .85, .85, .8, [('nguc', 0, 2.2, 3.6, 0, 'cuoi'), ('dau', 1, 5, .3, 0, 'sin'), ('ham', 0, .15, 3.6, 0, 'cuoi')]),
    'so': _c('Sợ', dict(may=.45, buon=.9, cuoi=-.6, ham=.18), dict(lung=(6, 0, 0), nguc=(12, 0, 0), dau=(-7, 0, 5)), (0, .07, -.075), 'co_ro', (-6, 16, 60), .9, (36, 1.1), 1.1, .7, .7, [('nguc', 1, .9, 10.5, 0, 'run'), ('dau', 1, 1.2, 10.5, 1, 'run'), ('dau', 2, 13, .7, 0, 'liec'), ('nhin_x', 0, .75, .9, 0, 'liec'), ('ham', 0, .08, 10.5, 0, 'run')]),
    'lo_lang': _c('Lo lắng', dict(may=.2, buon=.8, cuoi=-.45, nhin_z=-.2), dict(lung=(5, 0, 0), nguc=(7, 0, 0), dau=(5, 3, 0)), (0, .02, -.02), 'van_tay', (-3, 16, 50), .4, (24, 1.2), 1.08, .8, .85, [('dau', 2, 11, .35, 0, 'liec'), ('hong_x', 0, .022, .5, 0, 'sin'), ('nhin_x', 0, .6, .6, 0, 'liec')]),
    'hoang': _c('Hoảng', dict(may=1, buon=.45, ham=.85, tron=.35, cuoi=-.5), dict(nguc=(-5, 0, 0), dau=(-8, 0, 0)), (0, .02, -.05), 'om_dau', (30, 10, 70), .1, (48, 1.4), 1.45, 1.2, .95, [('nguc', 2, 13, 1.5, 0, 'sin'), ('dau', 2, 16, 1.5, .9, 'sin'), ('hong_z', 0, .035, 3, 0, 'nhun'), ('nhin_x', 0, .7, 1.4, 0, 'liec')]),
    'ngac_nhien': _c('Ngạc nhiên', dict(may=1, ham=.6, tron=.8, cuoi=-.1), dict(lung=(-4, 0, 0), nguc=(-7, 0, 0), dau=(-5, 0, 0)), (0, .04, 0), 'gio_xoe', (22, 14, 50), 0., (7, .5), .8, .8, .7, [('dau', 0, .8, .5, 0, 'nhieu')]),
    'ghe': _c('Ghê', dict(may=-.5, nham_mat=.5, cuoi=-.95, ham=.15, nhin_x=-.3), dict(hong=(-4, 0, 0), lung=(-6, 0, 10), nguc=(-3, 0, 12), dau=(4, -8, 24)), (0, .05, -.02), 'day_ra', (6, 20, 60), 0., (17, .8), .9, .8, .75, [('dau', 2, 5, 2.3, 0, 'nac'), ('nguc', 1, 1, 9, 0, 'nac')]),
    'dau': _c('Đau', dict(nham_mat=.8, buon=.8, cuoi=-.75, ham=.3, may=-.25), dict(hong=(12, 0, 0), lung=(13, 6, 0), nguc=(9, 5, 0), dau=(-4, 6, 0)), (.03, .08, -.10), 'om_eo', (4, 14, 40), .6, (34, 1.6), .6, .55, .55, [('lung', 0, 3, .55, 0, 'sin'), ('dau', 1, 5, .4, 0, 'nhieu'), ('nguc', 0, 1, 8, 0, 'nac')]),
    'say': _c('Say', dict(nham_mat=.5, cuoi=.5, may=.35, ham=.18), dict(lung=(4, 0, 0), dau=(8, 0, 0)), (0, 0, -.045), None, (20, 10, 26), .15, (13, 1.6), .72, 1.1, .8, [('hong', 1, 8, .29, 0, 'sin'), ('hong_x', 0, -.06, .29, .5, 'sin'), ('hong', 0, 5, .21, 1, 'sin'), ('lung', 1, 7, .29, 1.2, 'sin'), ('dau', 1, 13, .29, 2.2, 'sin'), ('dau', 0, 8, .23, 0, 'nhieu'), ('nhin_x', 0, .6, .31, 0, 'nhieu')]),
    'buon_ngu': _c('Buồn ngủ', dict(nham_mat=.72, may=.1, cuoi=-.05), dict(lung=(7, 0, 0), nguc=(7, 0, 0), dau=(10, 5, 0)), (0, .03, -.035), 'dui_mat', (-4, 6, 4), .12, (8, 2.2), .6, .55, .7, [('dau', 0, 17, .24, 0, 'gat'), ('nguc', 0, 5, .24, 0, 'gat'), ('nham_mat', 0, .28, .24, 0, 'gat'), ('hong', 1, 2.5, .15, 0, 'sin'), ('ham', 0, .75, .13, 0, 'ngap')]),
    'boi_roi': _c('Bối rối', dict(may=.4, buon=.5, cuoi=-.2, tron=.2, nhin_z=.35), dict(nguc=(2, 0, -5), dau=(-2, 14, 6)), (.02, 0, -.01), 'gai_dau', (12, 20, 60), .1, (18, 1.), .85, .8, .75, [('dau', 2, 8, .4, 0, 'nhieu'), ('nhin_x', 0, .7, .55, 0, 'liec'), ('hong_x', 0, .015, .4, 0, 'sin')]),
}

# Cử chỉ tay. Mỗi bên một danh sách chỗ, dùng chỗ đầu tiên với tới được.
#   ('da', khớp, hướng từ giữa khối ra, hướng ngón, điểm bám): bàn tay áp vào da người mình. ('tu', (ra ngoài, trước, lên) theo bề dài tay tính từ vai, hướng ngón, hướng lòng): để giữa không.
#   Hướng viết cho bên TRÁI (+X ra ngoài), bên phải tự lật. Các khoá khác: nam ngón tay; khuyu hướng khuỷu; dong (hướng trong trục da, biên độ theo bề cao, lần mỗi giây).
CU_CHI = {
    'om_bung': dict(T=[('da', 'lung', (.25, -1, -.25), (-1, 0, .05), 'long')], P=[('da', 'lung', (.3, -1, .45), (-1, 0, .05), 'long')], nam=.15, khuyu=(1, .3, -.5)),
    'om_ma': dict(ca=[('da', 'dau', (.8, -.75, -.42), (.1, .1, 1), 'long'), ('da', 'dau', (.6, -.75, -.75), (.1, -.2, 1), 'long')], nam=.08, khuyu=(.8, -.2, -1)),
    'om_nguc': dict(P=[('da', 'nguc', (-.12, -1, .02), (-1, 0, .35), 'long')], T=[('da', 'nguc', (.35, -1, -.7), (-1, 0, .3), 'long')], nam=.08, khuyu=(1, .1, -.7)),
    'tay_len_tim': dict(P=[('da', 'nguc', (-.25, -1, -.15), (-1, 0, .35), 'long')], nam=.08, khuyu=(1, .1, -.7)),
    'dan_tay': dict(P=[('cap', (0, .42, -.72), (-.35, -.5, -1), (-1, 0, .15))], T=[('cap', (0, .42, -.72), (-.35, -.5, -1), (-1, 0, .15))], nam=.35, khuyu=(1, .3, -.4), dong=((0, 0, 1), .006, .9)),
    'chong_hong': dict(ca=[('da', 'hong', (1, .3, .5), (-.25, -1, -.45), 'long'), ('da', 'lung', (1, .3, -.2), (-.25, -1, -.45), 'long')], nam=.35, khuyu=(1, .35, -.1)),
    'cam_cam': dict(P=[('da', 'dau', (.12, -.8, -.8), (-.45, .8, .55), 'ngon'), ('da', 'dau', (.3, -.9, -.6), (-.3, .8, .6), 'ngon')], T=[('da', 'lung', (-.1, -1, .55), (-1, 0, .05), 'long')], nam=.45, khuyu=(1, -.3, -1), dong=((0, 0, 1), .003, .7)),
    'khoanh_tay': dict(P=[('khoanh', .5)], T=[('khoanh', -.5)], nam=.2, khuyu=(1, .1, -.5)),
    'lau_mat': dict(ca=[('da', 'dau', (.42, -1, .02), (-.5, .55, .75), 'ngon'), ('da', 'dau', (.42, -1, .02), (-1, .35, .3), 'ngon'), ('da', 'dau', (.55, -1, -.35), (-.3, .1, 1), 'ngon')], nam=.62, khuyu=(.9, -.3, -1), dong=((1, 0, 0), .008, 1.6)),
    'dui_mat': dict(P=[('da', 'dau', (.42, -1, .02), (-.5, .55, .75), 'ngon'), ('da', 'dau', (.42, -1, .02), (-1, .35, .3), 'ngon'), ('da', 'dau', (.55, -1, -.35), (-.3, .1, 1), 'ngon')], nam=.7, khuyu=(.9, -.3, -1), dong=((1, 0, 0), .009, 1.1)),
    'do_tran': dict(P=[('da', 'dau', (.22, -1, .5), (-.8, 0, .6), 'long'), ('da', 'dau', (.4, -1, .1), (-.6, 0, .8), 'long'), ('da', 'dau', (.6, -1, -.35), (-.5, 0, .9), 'long')], nam=.1, khuyu=(.8, -.4, -1)),
    'om_dau': dict(ca=[('da', 'dau', (1, -.15, .5), (-.35, .1, 1), 'long'), ('da', 'dau', (1, -.3, .05), (-.1, .1, 1), 'long'), ('da', 'dau', (.8, -.6, -.4), (0, .1, 1), 'long')], nam=.12, khuyu=(1, -.2, -.3)),
    'gai_dau': dict(P=[('da', 'dau', (.62, .75, .25), (-.7, 0, .7), 'ngon'), ('da', 'dau', (1, .2, .2), (-.2, .3, 1), 'ngon'), ('da', 'dau', (.9, -.35, -.35), (0, .2, 1), 'ngon')], T=[('tu', (.35, .5, -.45), (.5, -.85, .15), (0, -.1, 1))], nam=.42, khuyu=(1, .2, .1), dong=((0, 0, 1), .007, 2.6)),
    'co_ro': dict(ca=[('tu', (-.12, .42, -.02), (-.35, -.1, 1), (-.4, 1, 0))], nam=.95, khuyu=(.35, -.3, -1)),
    'gio_dam': dict(ca=[('tu', (.42, .38, .3), (.05, -.1, 1), (-.6, -.8, 0))], nam=1., khuyu=(1, .1, -.7), dong=((0, .5, 1), .017, 3.1)),
    'gio_cao': dict(ca=[('tu', (.4, .22, .72), (-.05, 0, 1), (-.4, -1, 0))], nam=.95, khuyu=(1, -.1, -.3), dong=((0, 0, 1), .025, 2.1)),
    'gio_xoe': dict(ca=[('tu', (.45, .45, .02), (.25, 0, 1), (0, -1, .1))], nam=0., khuyu=(.8, .2, -1)),
    'day_ra': dict(ca=[('tu', (-.02, .8, .02), (0, .15, 1), (0, -1, -.1))], nam=0., khuyu=(.9, 0, -.8), dong=((1, 0, 0), .006, 2.3)),
    'nam_truoc': dict(P=[('tu', (0., .52, .1), (-.15, -.05, 1), (-.5, 1, 0))], nam=1., khuyu=(.8, .1, -1), dong=((0, .4, 1), .006, .8)),
    'xoa_tay': dict(ca=[('cap', (0, .6, -.36), (0, -1, .55), (-1, 0, 0))], nam=.08, khuyu=(1, .2, -.6), dong=((0, -.88, .48), .016, 1.5)),
    'van_tay': dict(ca=[('cap', (0, .5, -.2), (0, -.55, .85), (-1, 0, 0))], nam=.4, khuyu=(.9, .1, -.8), dong=((0, -.5, .85), .008, 1.1)),
    'om_eo': dict(P=[('da', 'lung', (.35, -1, -.1), (-1, 0, -.1), 'long')], T=[('da', 'lung', (.75, .8, -.4), (-.75, .5, -.3), 'long'), ('da', 'lung', (1, 0, -.3), (0, .8, -.5), 'long')], nam=.2, khuyu=(.9, .6, -.7)),
}


def _song(kieu, hz, pha, T):
    """Dao động -1..1 (hoặc 0..1) theo giây."""
    w = 2*math.pi*hz*T+pha
    if kieu == 'sin': return np.sin(w)
    if kieu == 'nhun': return np.abs(np.sin(w/2+pha))-.3
    if kieu == 'run': return .6*np.sin(w)+.4*np.sin(w*1.31+1.7)*np.sin(T*2.3+pha)
    if kieu == 'cuoi': e = .5-.5*np.cos(2*math.pi*T/2.3+pha*.1); return np.sin(w)*(.25+.75*np.clip(e*1.5, 0, 1))
    if kieu == 'nac': u = (T/2.1+.13*pha) % 1.; e = np.clip(u*9, 0, 1)*np.exp(-3.*u)*1.5; return (.5-.5*np.cos(w))*e+.12*np.sin(T*1.7)
    if kieu == 'nhieu': return .5*np.sin(w)+.33*np.sin(w*1.618+1.3)+.22*np.sin(w*2.414+4.1)
    if kieu == 'gat': u = (T*hz+pha*.16) % 1.; return np.where(u < .8, (u/.8)**2.2, np.cos(np.clip((u-.8)/.1, 0, 1)*math.pi)*.5+.5)
    if kieu == 'ngap': u = (T*hz+.35) % 1.; return np.where(u < .32, np.sin(np.clip(u/.32, 0, 1)*math.pi)**1.4, 0.)
    if kieu == 'liec':       # đổi chỗ nhìn từng cái, giữa hai cái đứng yên
        c = T*hz*2+pha; i = np.floor(c); f = np.clip((c-i)/.22, 0, 1); f = f*f*(3-2*f); g = lambda n: np.sin(n*12.9898+pha*3.1)*.95; return g(i)*(1-f)+g(i+1)*f
    raise ValueError(kieu)


class DongCam:
    """Dòng cảm xúc theo giây. dat(t, tên hoặc {tên: phần}, muc, trong): từ giây t đổi sang cảm xúc mới trong khoảng trong giây."""
    def __init__(s, dau='binh_thuong', muc=1.): s.viec = [(-1e9, s._doc(dau, muc), 0.)]

    @staticmethod
    def _doc(ten, muc):
        d = {ten: 1.} if isinstance(ten, str) else dict(ten)
        for k, v in d.items():
            if k not in CAM_XUC: raise ValueError(f"không có cảm xúc '{k}', chọn một trong: {', '.join(CAM_XUC)}")
            if not (isinstance(v, (int, float)) and 0 <= v <= 1): raise ValueError(f"mức của '{k}' phải từ 0 tới 1")
        if not 0 <= muc <= 1: raise ValueError('mức cảm xúc phải từ 0 tới 1')
        t = max(1., sum(d.values())); return {k: v*muc/t for k, v in d.items()}

    def dat(s, t, ten, muc=1., trong=.6): s.viec.append((float(t), s._doc(ten, muc), max(.05, float(trong)))); s.viec.sort(key=lambda q: q[0]); return s

    def day(s, T):
        """Mức từng cảm xúc theo giờ: {tên: mảng}. Đổi êm, kể cả khi lần đổi trước chưa xong."""
        ten = sorted({k for _, d, _ in s.viec for k in d}); V = {k: np.full(len(T), s.viec[0][1].get(k, 0.)) for k in ten}
        for t, d, tr in s.viec[1:]:
            k = np.clip((T-t)/tr, 0, 1); k = k**3*(k*(6*k-15)+10)
            for q in ten: V[q] = V[q]*(1-k)+d.get(q, 0.)*k
        return V


def _em(x, k):
    if k < 1: return x
    w = np.hanning(2*k+3)[1:-1]; return np.convolve(np.pad(x, k, 'edge'), w/w.sum(), 'valid')


def _cu_chi(th, ten, ben, cam=None):
    """Chỗ đặt tay của một cử chỉ cho bên ben: hàm (the, khép) -> (vị trí điểm bám, ma trận bàn tay, bam). Nhớ lại trên th."""
    nho = th.__dict__.setdefault('_cu_chi', {})
    if (ten, ben, cam) in nho: return nho[ten, ben, cam]
    if ten == 'khoanh_tay' and th.dai_tay < 1.25*(nua_vai(th)+bung_truoc(th)): ten_ = 'chong_hong'      # người tròn tay ngắn không khoanh được tay: chống hông
    else: ten_ = ten
    c = CU_CHI[ten_]; ds = c.get(ben, c.get('ca')); g = 1 if ben == 'T' else -1; L = th.dai_tay; lat = lambda v: A_(g*v[0], v[1], v[2]); ra = None; dg0 = {k: quay(*v) for k, v in (CAM_XUC[cam]['than'] if cam else {}).items()}; the0 = th.the(dg0, th.P['hong'], I3); S = th.P[f'vai_{ben}']
    if ds:
        ung = []
        for q in ds:
            if q[0] == 'da':
                p, n = th.ra_mat(q[1], th.dau_c if q[1] == 'dau' else th._tam(q[1]), don(lat(q[2]))); b = th.bam[f'{q[4]}_{ben}']
                if q[4] == 'ngon': b = th.f0[ben]*(np.linalg.norm(th.f0[ben]*(b @ th.f0[ben]))-th._dn*.45*c['nam'])+th.n0[ben]*th.day_ban*(1.+1.2*c['nam'])
                f = lat(q[3]); f = don(f-(f @ n)*n); R = th.xoay_tay(ben, f, -n); khop, P = q[1], p
            elif q[0] == 'tu':
                f, n = don(lat(q[2])), lat(q[3]); R = th.xoay_tay(ben, f, don(n-(n @ f)*f)); khop, P, b = 'nguc', S-th.P['nguc']+L*A_(g*q[1][0], -q[1][1], q[1][2]), A_(0, 0, 0)
                P[1] = min(P[1], -bung_truoc(th)-th.day_ban*1.6) if q[1][1] > .3 and abs(P[0]) < nua_vai(th)*1.1 else P[1]
            elif q[0] == 'cap':       # hai lòng bàn tay áp vào nhau giữa người
                f, n = don(lat(q[2])*A_(0, 1, 1)), lat(q[3]); n = don(n-(n @ f)*f); R = th.xoay_tay(ben, f, n); khop, P, b = 'nguc', A_(0, min(-L*q[1][1], -bung_truoc(th)-th.dai_ban*.55), S[2]-th.P['nguc'][2]+L*q[1][2]), th.bam[f'long_{ben}']
            else:       # khoanh tay: hai cẳng tay xếp chồng trước ngực
                r = th.khoi[th.theo_khop[f'khuyu_{ben}'][0]][3][0]; f, n = A_(-g, -.05, .12), A_(0, 1, 0); R = th.xoay_tay(ben, don(f), n); khop, b = 'nguc', A_(0, 0, 0); P = A_(-g*nua_vai(th)*.32, -bung_truoc(th)-r*1.94, S[2]-th.P['nguc'][2]-.36*L+r*2.3*q[1])
            o, Ro = the0[khop]; W = o+Ro @ (P-R @ b); xa = np.linalg.norm(W-the0[f'vai_{ben}'][0])/L; ung.append((xa, khop, P, R, b))
        ung = [u for u in ung if .12 < u[0] < .985] or [min(ung, key=lambda u: u[0])]
        tot = None; BO = ('hong', 'lung', 'nguc', 'dau')
        for nn, (_, khop, P, R, b) in enumerate(ung):
            for u, kh in enumerate((c['khuyu'], (1.2, -.2, -.6), (1.3, .2, 0), (.7, -1, -.6), (1, -.7, .1), (1.4, 0, .6), (.2, -1, -1))):       # chỗ đặt và hướng khuỷu ít chạm thân nhất
                dg, T = dict(dg0), dict(the0); o, Ro = T[khop]; dg.update(th.ik(T, dg, 'tay', ben, o+Ro @ (P-R @ b), Ro @ R, T['nguc'][1] @ A_(g*kh[0], kh[1], kh[2]))[0]); th.cap_nhat(T, dg, f'vai_{ben}')
                x = sum(max(0, do_sau(th, T, D, BO)-.004*th.cao) for k, D in mat_ngoai(th, T, [k for k in th.theo_khop if k not in (f'khuyu_{ben}', f'co_tay_{ben}')]))/th.cao+u*.003+nn*.008
                if tot is None or x < tot[0]: tot = (x, khop, P, R, b, kh)
        ra = tot[1:]
    nho[ten, ben, cam] = ra; return ra


def mat(cx, T):
    """Nút mặt từng khung từ mức cảm xúc cx = {tên: mảng}."""
    ra = {k: np.zeros(len(T)) for k in GIOI_HAN}
    for q, w in cx.items():
        for k, v in CAM_XUC[q]['nut'].items(): ra[k] += w*v
        for khop, _, bien, hz, pha, kieu in CAM_XUC[q]['rung']:
            if khop in ra: ra[khop] += w*bien*_song(kieu, hz, pha, T)
    # chớp mắt
    t = 1.3; ds = []
    while t < T[-1]: ds.append(t); t += 2.1+1.7*abs(math.sin(t*7.7))
    for a in ds: x = T-a; ra['nham_mat'] = np.maximum(ra['nham_mat'], np.where((x >= 0) & (x <= .22), np.minimum(x/.08, (.22-x)/.13).clip(0, 1), 0))
    return {k: np.clip(v, *GIOI_HAN[k]) for k, v in ra.items()}


def _doc_moc(dt, th, N):
    """Lấy mẫu động tác hợp đồng tại nhịp bất kỳ, có lặp: hàm b -> (dang, hong, chỗ đứng hoặc None)."""
    m = sorted(dt['moc'], key=lambda q: q[0]); dai = float(dt['dai']); lap = bool(dt.get('lap')); nh = np.array([q[0] for q in m], float); cho_ = np.array(dt['cho'], float) if dt.get('cho') else None
    if cho_ is None and dt.get('di') is not None and np.abs(np.asarray(dt['di'], float)[:2]).max() > 1e-6: cho_ = np.array([(0, 0, 0, 0), (dai, dt['di'][0]*th.dai_chan, dt['di'][1]*th.dai_chan, 0)], float)      # vừa làm vừa đi: di = (x, y) bề dài chân mỗi vòng, tới trước là y âm
    if lap and nh[-1] < dai-1e-6: m = [*m, (dai, m[0][1], m[0][2] if len(m[0]) > 2 else (0, 0, 0))]; nh = np.append(nh, dai)
    day = len(m) > 2 and np.diff(nh).max() < .2      # mốc dày từng khung thì nội suy thẳng, thưa thì vào ra êm
    khop = {k for q in m for k in q[1] if k in th.P}; buong = {} if th.bon_chan else th.buong; Q = [{k: quay(*q[1].get(k, buong.get(k, (0, 0, 0)))) for k in khop} for q in m]; H = [A_(*(q[2] if len(q) > 2 else (0, 0, 0))) for q in m]
    def doc(b):
        vong = math.floor(b/dai) if lap else 0; x = b-vong*dai if lap else min(max(b, 0), dai); i = int(np.clip(np.searchsorted(nh, x, 'right')-1, 0, max(len(m)-2, 0))); j = min(i+1, len(m)-1); k = min(1., max(0., (x-nh[i])/max(nh[j]-nh[i], 1e-9))) if j > i else 0.; k = k if day else muot(k)
        c = None
        if cho_ is not None:
            c = np.array([np.interp(x, cho_[:, 0], cho_[:, u]) for u in (1, 2, 3)]); d = cho_[-1, 1:]-cho_[0, 1:]
            for _ in range(int(vong)): c = np.r_[(quay(0, 0, d[2]) @ A_(c[0]-cho_[0, 1], c[1]-cho_[0, 2], 0))[:2]+cho_[-1, 1:3], c[2]+d[2]]
        return {q: slerp(Q[i][q], Q[j][q], k) for q in khop}, H[i]*(1-k)+H[j]*k, c
    return doc


def _tay_ban(dt, th, B, ds):
    """Tay đang bận tới đâu (0 rảnh .. 1 bận) từng khung: tay giơ xa khỏi dáng buông, hoặc đang chạm vật."""
    ra = {}
    if th.bon_chan: return {b: np.zeros(len(ds)) for b in BEN}
    for b in BEN:
        v = np.zeros(len(ds)); g = 1 if b == 'T' else -1
        for i, (dang, _, _) in enumerate(ds):
            T_ = dang.get(f'vai_{b}', quay(*th.buong[f'vai_{b}'])); u = T_ @ don(th.lech[f'khuyu_{b}']); l = T_ @ dang.get(f'khuyu_{b}', quay(*th.buong[f'khuyu_{b}'])) @ don(th.lech[f'co_tay_{b}']); cao = max(0., (u[2]+.62)/.9)+.5*max(0., (l[2]+.05)/.9); v[i] = min(1., cao*1.3)
        x = B % dt['dai'] if dt.get('lap') else B
        for k, a, e in dt.get('cham', ()):
            if k in (f'co_tay_{b}', f'ban_tay_{b}', f'tay_{b}'): v[(x >= a-.6) & (x <= e+.4)] = 1.
        w = 9; p = np.pad(v, w, 'edge'); ra[b] = np.clip(_em(np.lib.stride_tricks.sliding_window_view(p, 2*w+1).max(1), w), 0, 1)
    return ra


DUNG = dict(ten='đứng', bpm=60, lap=True, dai=4., moc=[(0, {}, (0, 0, 0))], cham=[('co_chan_T', 0, 4.), ('co_chan_P', 0, 4.)], nut={})


def chong(th, dt, cam, giay=None, fps=24, giu_nhip=False, ban=None, tu=0., tay=1.):
    """Chồng cảm xúc lên động tác dt (hợp đồng DOT_2.md). cam: DongCam, tên, hoặc {tên: mức}. giay: dài bao lâu, mặc định hết động tác.
    ban: {'T': 0..1, 'P': 0..1} tay nào không được đụng vào (vd đang cầm lái), bỏ trống thì tự đoán. tay: hệ số cử chỉ tay. tu: giây của cảm xúc ứng với đầu động tác."""
    if not isinstance(cam, DongCam): cam = DongCam(cam)
    bpm = float(dt.get('bpm') or 60); goc = dt['dai']*60/bpm; N = max(1, round((giay or goc)*fps)); T = np.arange(N+1)/fps; cx = {k: v for k, v in cam.day(T+tu).items() if v.max() > 1e-4}; tong = lambda k: sum((w*(CAM_XUC[q][k]-1) for q, w in cx.items()), np.zeros(N+1))
    toc = np.ones(N+1) if giu_nhip else np.clip(1+tong('toc'), .4, 1.7); B = np.r_[0, np.cumsum((toc[1:]+toc[:-1])/2)]/fps*bpm/60
    if not dt.get('lap') and not giay:       # làm chậm thì kéo dài cho trọn động tác
        if B[-1] < dt['dai']-1e-6 and not giu_nhip: return chong(th, dt, cam, goc+(dt['dai']-B[-1])*60/bpm/max(toc[-1], .4)+1/fps, fps, giu_nhip, ban, tu, tay)
    bien, buoc = np.clip(1+tong('bien'), .3, 1.6), np.clip(1+tong('buoc'), .4, 1.3); doc = _doc_moc(dt, th, N); ds = [doc(b) for b in B]; ban_ = _tay_ban(dt, th, B, ds)
    for b in BEN: ban_[b] = np.full(N+1, float(ban[b])) if ban and b in ban else ban_[b]
    # dáng thân, hông, thở
    K = {k: np.zeros((N+1, 3)) for k in ('hong', 'lung', 'nguc', 'co', 'dau')}; H = np.zeros((N+1, 3)); tha = np.zeros((N+1, 3)); ngon = np.zeros(N+1); wt = np.zeros(N+1); tho_n, tho_s = np.zeros(N+1), np.zeros(N+1); cc, chu = {}, {}
    for q, w in cx.items():
        c = CAM_XUC[q]; m = w*w*(3-2*w)*.35+w*.65; wt += w
        for k, v in c['than'].items(): K[k] += m[:, None]*A_(*v)
        H += m[:, None]*A_(*c['hong']); tha += m[:, None]*A_(*c['tha']); ngon += w*c['ngon']; tho_n += w*c['tho'][0]; tho_s += w*c['tho'][1]
        for khop, truc, a, hz, pha, kieu in c['rung']:
            if khop in GIOI_HAN: continue
            x = m*a*_song(kieu, hz, pha, T)
            if khop[:5] == 'hong_': H[:, 'xyz'.index(khop[5])] += x
            else: K[khop][:, truc] += x
        if th.bon_chan: continue
        if c['tay'] and (c['tay'] not in chu or w.max() > cx[chu[c['tay']]].max()): chu[c['tay']] = q
        if c['tay']: cc[c['tay']] = cc.get(c['tay'], 0)+w
    if th.bon_chan: tha *= 0; H *= .5; K['hong'] *= .25; K['lung'] *= .3; K['nguc'] *= .3; K['co'] += K['dau']*.4; K['dau'] *= .7      # bốn chân: diễn bằng đầu, cổ, hông; thân chỉ nhấp nhẹ
    con = np.clip(1-wt, 0, 1); tho_n += con*15; tho_s += con; pha = np.cumsum(tho_n)/60/fps*2*math.pi; tho = np.sin(pha)*tho_s
    K['nguc'][:, 0] -= 1.2*tho; K['lung'][:, 0] += .5*tho; K['dau'][:, 0] += .6*tho; K['co'] += .35*K['dau']; K['dau'] *= .65; H[:, 2] += .0025*tho
    cc = {k: _em(w, 6) for k, w in cc.items()}; tong_cc = {b: sum((w for k, w in cc.items() if b in CU_CHI[k] or 'ca' in CU_CHI[k]), np.zeros(N+1)) for b in BEN}; muc_cc = {b: _em(np.clip((v-.22)/.48, 0, 1), 6) for b, v in tong_cc.items()}      # đổi từ cử chỉ này sang cử chỉ kia thì tay không buông xuống giữa chừng
    # biên độ: co giãn động tác gốc quanh dáng trung bình của nó
    tb = {}
    for k in {k for d, _, _ in ds for k in d}:
        if k.split('_')[0] in ('hang', 'goi', 'co') and k != 'co' and 'tay' not in k: continue
        if k[:4] in ('mui_', 'ngon'): continue
        q0 = np.array([quat(d[k]) for d, _, _ in ds]); q0 *= np.where((q0 @ q0[0]) < 0, -1, 1)[:, None]; tb[k] = ma_tran(don(q0.mean(0)))
    # bàn chân đang chạm: đứng đúng chỗ lúc đặt xuống, không chìm theo hông (động tác chưa nướng IK chỉ ghi khoảng chạm)
    khoa = {b: np.zeros(N+1) for b in BEN}; giu_cho = {b: [None]*(N+1) for b in BEN}; Bv = np.array([b % dt['dai'] if dt.get('lap') else b for b in B])
    for k, a, e in dt.get('cham', ()):
        if k[:-2] not in ('co_chan', 'mui_chan', 'chan'): continue
        b = k[-1]; dau, ho, _ = doc(a+1e-6); th0 = th.the(dau, th.P['hong']+ho*th.dai_chan, dau.get('hong', I3)); p0 = th0[f'co_chan_{b}'][0]; m = np.clip(1-np.maximum(np.maximum(a-Bv, Bv-e), 0)/.12, 0, 1)
        for i in np.flatnonzero(m > khoa[b]): khoa[b][i] = m[i]; giu_cho[b][i] = p0
    moc, truoc, P0, khung_ = [], {}, th.P['hong'], []; cho_moi = []; vt = None; san = {b: th.P[f'co_chan_{b}'] for b in BEN}; s_nut = mat(cx, T); loi_xa = 0.
    for i in range(N+1):
        dang, hong, c = ds[i]; dang = dict(dang); the0 = th.the(dang, P0+hong*th.dai_chan, dang.get('hong', I3)); chan = {b: the0[f'co_chan_{b}'] for b in BEN}; bi, bu = bien[i], buoc[i]
        for b in BEN:
            q, R_ = chan[b]; m = muot(khoa[b][i]); q = q.copy(); thap = float((th._mau[th.theo_khop[f'co_chan_{b}'][0]] @ R_[2]).min())+q[2]
            if m and c is None: R_ = slerp(R_, quay(0, 0, math.degrees(math.atan2(R_[0, 1]*-1, R_[1, 1]))), m); q += m*(A_(*giu_cho[b][i][:2], san[b][2])-q)
            elif thap < 0: q[2] -= thap
            chan[b] = (q, R_)
        for k, M in tb.items(): dang[k] = M @ phan_goc(M.T @ dang[k], bi)
        for k in K: dang[k] = dang.get(k, I3) @ quay(*K[k][i])
        for b in BEN:
            g = 1 if b == 'T' else -1; r = 1-ban_[b][i]; a, f, u = tha[i]*r; v, e = f'vai_{b}', f'khuyu_{b}'; v0, e0 = (I3, I3) if th.bon_chan else (quay(*th.buong[v]), quay(*th.buong[e])); dang[v] = quay(-f, 0, 0) @ quay(0, -g*a, 0) @ dang.get(v, v0); dang[e] = dang.get(e, e0) @ quay(0, 0, -g*u)
            for k, x in th.ngon(b, float(np.clip(ngon[i]+con[i]*.18, 0, 1))).items():
                if k in th.cha and not th.bon_chan: dang[k] = slerp(dang.get(k, quay(*x)), quay(*x), r)
        p = P0+(hong+H[i])*th.dai_chan; Rh = dang['hong']
        # chân: giữ chỗ bàn chân gốc, bước ngắn dài theo cảm xúc; hông tự hạ nếu chân không tới
        dich = {b: (A_(chan[b][0][0], san[b][1]+(chan[b][0][1]-san[b][1])*bu, chan[b][0][2]), chan[b][1]) for b in BEN}; ha = 0.
        for b in BEN: h_ = p+Rh @ (th.P[f'hang_{b}']-P0); Lc = sum(th.chan[b])*.994; d = dich[b][0]-h_; m = -d[2]-math.sqrt(max(0., Lc*Lc-d[0]**2-d[1]**2)); e = .01*Lc; ha = max(ha, (m+math.sqrt(m*m+e*e))/2-e/2)
        p = p-A_(0, 0, max(0, ha)); the = th.the(dang, p, Rh)
        for b in BEN:
            goi = the0[f'goi_{b}'][0]-(the0[f'hang_{b}'][0]+chan[b][0])/2; moi, qua = th.ik(the, dang, 'chan', b, *dich[b], don(goi, (0, -1, 0))*min(1, np.linalg.norm(goi)*20/th.dai_chan)+dich[b][1] @ A_(0, -.5, 0), 0.); dang.update(moi); th.cap_nhat(the, dang, f'hang_{b}')
        if th.bon_chan:      # chân trước cũng giữ chỗ
            for b in BEN:
                C_, E_, S_ = (the0[f'{k}_{b}'][0] for k in ('co_tay', 'khuyu', 'vai')); y0 = th.P[f'co_tay_{b}'][1]; moi, qua = th.ik(the, dang, 'tay', b, A_(C_[0], y0+(C_[1]-y0)*bu, C_[2]), the0[f'co_tay_{b}'][1], don(E_-(S_+C_)/2, (0, 1, 0))+A_(0, .02, 0), 0.); dang.update(moi); th.cap_nhat(the, dang, f'vai_{b}')
        # cử chỉ tay: gộp các đích đang có rồi mới giải IK, để đổi cử chỉ thì bàn tay đi một đường liền
        for b in BEN:
            g = 1 if b == 'T' else -1; gom = []
            for ten, w in cc.items():
                c_ = CU_CHI[ten]; q = _cu_chi(th, ten, b, chu[ten])
                if q is None: continue
                loai = {q_[0] for q_ in c_.get('ca', c_.get('P', c_.get('T')))}; ban_i = max(ban_['T'][i], ban_['P'][i]) if loai & {'cap', 'khoanh'} else ban_[b][i]; m = min(1., float(w[i]/max(tong_cc[b][i], 1e-6)*muc_cc[b][i]*(1-ban_i)*tay)); s0 = float(muc_cc[b][i]); m = m*(s0*(3-2*s0))
                if m < 1e-3: continue
                khop, P, R, bam, kh_ = q; o, Ro = the[khop]; dg = c_.get('dong'); da = {q_[0] for q_ in c_.get(b, c_.get('ca'))} == {'da'}
                if dg:
                    v_ = A_(g*dg[0][0], dg[0][1], dg[0][2])*dg[1]*th.cao*math.sin(2*math.pi*dg[2]*T[i]+(math.pi if b == 'P' and 'cap' in loai else 0))
                    if khop != 'nguc' and da: n_ = R @ th.n0[b]; v_ = v_-(v_ @ n_)*n_
                    P = P+v_
                Rw = Ro @ R; gom.append((m, o+Ro @ P-Rw @ bam, Rw, the['nguc'][1] @ A_(g*kh_[0], kh_[1], kh_[2]), c_['nam'], khop in ('lung', 'hong', 'nguc'), -(Rw @ th.n0[b]) if da else the['nguc'][1] @ A_(0, -1, 0)))
            if not gom: continue
            S_, E_, W_ = (the[f'{k}_{b}'][0] for k in ('vai', 'khuyu', 'co_tay')); tg = sum(u[0] for u in gom); s_ = min(1., tg); lon = max(gom, key=lambda u: u[0]); W = sum(u[0]*u[1] for u in gom)/tg; q0 = quat(gom[0][2]); Q = sum(u[0]*quat(u[2])*(1 if quat(u[2]) @ q0 >= 0 else -1) for u in gom); Rw = ma_tran(don(Q)) if len(gom) > 1 else gom[0][2]
            cuc = sum(u[0]*don(u[3]) for u in gom)/tg; cong = 4*s_*(1-s_)*.16*th.dai_tay; truoc_ = the['nguc'][1] @ A_(g*.5, -1, 0); v0 = W_-S_; cuc0 = (E_-S_)-((E_-S_) @ don(v0))*don(v0); n0_ = np.linalg.norm(cuc0); cuc0 = cuc0/n0_ if n0_ > .02*th.dai_tay else the['nguc'][1] @ A_(g*.4, .8, -.4)
            W = W_+(W-W_)*s_+truoc_*cong; cuc = cuc0*(1-s_)+cuc*s_; Rw = slerp(the[f'co_tay_{b}'][1], Rw, s_); moi, qua = th.ik(the, dang, 'tay', b, W, Rw, cuc)
            if lon[5] and s_ > .6:       # người gập lại làm bụng, ngực phồng ra: đẩy tay ra vừa đủ
                for _ in range(3):
                    d2, t2 = {**dang, **moi}, dict(the); th.cap_nhat(t2, d2, f'vai_{b}'); x = max(do_sau(th, t2, D, ('hong', 'lung', 'nguc')) for k, D in mat_ngoai(th, t2, [k for k in th.theo_khop if k not in (f'khuyu_{b}', f'co_tay_{b}')]))-.003*th.cao
                    if x <= 0: break
                    W = W+lon[6]*x*1.1*muot((s_-.6)/.4); moi, _ = th.ik(the, dang, 'tay', b, W, Rw, cuc)
            loi_xa = max(loi_xa, float(qua)*(s_ > .98)); k_ = muot(s_*5)
            for k, v in moi.items(): dang[k] = slerp(dang[k] if k in dang else I3, v, k_)
            for m, *_, nam, _, _ in gom:
                for k, x in th.ngon(b, nam, xoe=.6 if nam == 0 else 0).items():
                    if k in th.cha: dang[k] = slerp(dang.get(k, I3), quay(*x), m)
            th.cap_nhat(the, dang, f'vai_{b}')
        khung_.append((dang, p, Rh))
        if c is not None:      # đường đi ngắn lại đúng theo bước chân
            if vt is None: vt, c0 = c.copy(), c
            else: vt[:2] += (c[:2]-c0[:2])*bu; vt[2] = c[2]; c0 = c
            cho_moi.append((round(float(T[i]), 5), *(round(float(v), 5) for v in vt)))
    # tay còn quệt thân mình thì dạt ra; phần dạt được làm êm theo thời gian để tay không giật
    if not th.bon_chan:
        for b in BEN:
            v = f'vai_{b}'; Dq = np.tile([1., 0, 0, 0], (N+1, 1))
            for i, (dang, p, Rh) in enumerate(khung_):
                if ban_[b][i] < 1: d2 = dict(dang); the = th.the(d2, p, Rh); th.day_ra(the, d2, b, 1-ban_[b][i]); q = quat(d2[v] @ dang[v].T); Dq[i] = q if q[0] >= 0 else -q
            if np.abs(Dq[:, 1:]).max() < 1e-6: continue
            Dq = np.stack([_em(Dq[:, j], 5) for j in range(4)], 1)
            for i, (dang, _, _) in enumerate(khung_): dang[v] = ma_tran(don(Dq[i])) @ dang[v]
    for i, (dang, p, _) in enumerate(khung_):
        g_ = {}
        for k in dang:
            if k in th.P: e = goc_euler(dang[k], truoc.get(k)); truoc[k] = e; g_[k] = tuple(round(float(v), 3) for v in e)
        moc.append((round(float(T[i]), 5), g_, tuple(round(float(v), 5) for v in (p-P0)/th.dai_chan)))
    # bàn chân, bàn tay chạm: dời sang giờ mới
    cham = []; vong = int(B[-1]//dt['dai'])+1 if dt.get('lap') else 1; gio = lambda b: float(np.interp(b, B, T))
    for k, a, e in dt.get('cham', ()):
        for v in range(vong):
            a_, e_ = a+v*dt['dai'], e+v*dt['dai']
            if a_ < B[-1] and e_ > 0:
                x = (k, round(gio(max(a_, 0)), 4), round(gio(min(e_, B[-1])), 4))
                if cham and cham[-1][0] == k and abs(cham[-1][2]-x[1]) < 1e-3: cham[-1] = (k, cham[-1][1], x[2])
                else: cham.append(x)
    nut = {k: [(round(float(t), 4), round(float(v), 4)) for t, v in zip(T, x)] for k, x in s_nut.items() if x.any()}
    for k, v in (dt.get('nut') or {}).items():       # miệng đang hát, nói của động tác gốc thắng
        if k in ('ham', 'tron') and v: a = np.array(sorted(v), float); x = np.interp(B % dt['dai'] if dt.get('lap') else B, a[:, 0], a[:, 1]); nut[k] = [(round(float(t), 4), round(float(u), 4)) for t, u in zip(T, x)]
    return dict(ten=f"{dt.get('ten', '')} + {' + '.join(CAM_XUC[q]['ten'].lower() for q in cx)}", bpm=60, lap=False, dai=float(T[-1]), moc=moc, cham=cham, nut=nut, **({'cho': cho_moi} if cho_moi else {}), nhip_goc=[round(float(b), 4) for b in B], hut=round(loi_xa, 4))


def dung_im(th, cam, giay=4., **ts): return chong(th, DUNG, cam, giay, **ts)


def nhin(ten, muc=1.):
    """Nét mặt tĩnh của một cảm xúc: {nút: giá trị}, để dùng riêng cho nhân vật chỉ có mặt."""
    return {k: round(float(np.clip(v*muc, *GIOI_HAN[k])), 3) for k, v in CAM_XUC[ten]['nut'].items()}


def tu_the(th, d, i):
    """Tư thế khung i của động tác từng khung: {khớp: (điểm, ma trận)} trong hệ nhân vật."""
    _, g, h = d['moc'][i]; dang = {k: quay(*v) for k, v in g.items()}; return th.the(dang, th.P['hong']+A_(*h)*th.dai_chan, dang.get('hong', I3)), dang


def kiem(th, d, muc=.02):
    """hut: cử chỉ còn thiếu bao xa vì tay ngắn (tay dừng ở hết tầm, không tính là hỏng). Tay lún vào thân, bàn chân chìm đất, giật giữa hai khung."""
    sau, chim, giat, cu = 0., 0., 0., None; luc = ''
    for i in range(0, len(d['moc'])):
        T, dang = tu_the(th, d, i); vt = {k: T[k][0] for k in ('dau', 'co_tay_T', 'co_tay_P', 'hong')}
        if cu: v = {k: vt[k]-cu[0][k] for k in vt}; giat = max(giat, max(float(np.linalg.norm(v[k]-cu[1][k])) for k in v)) if cu[1] else giat; cu = (vt, v)
        else: cu = (vt, None)
        if i % 3: continue
        for k, D in mat_ngoai(th, T):
            if k[:-2] in ('khuyu', 'co_tay') and not th.bon_chan:
                x = do_sau(th, T, D, ('hong', 'lung', 'nguc', 'dau'))
                if x > sau: sau, luc = x, f'{k} giây {d["moc"][i][0]:.2f}'
            elif k[:-2] == 'co_chan': chim = max(chim, -float(D[:, 2].min()))
    return dict(dat=sau < muc*th.cao and chim < .02*th.cao and giat < .05*th.cao, lun=round(sau/th.cao, 4), luc=luc, chim=round(chim/th.cao, 4), giat=round(giat/th.cao, 4), hut=round(d['hut']/th.cao, 4))
