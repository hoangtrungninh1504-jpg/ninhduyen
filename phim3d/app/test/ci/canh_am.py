"""Phim 4 giây để thử tiếng: hai nhân vật nói, nhạc, tiếng nền, một tệp mp3 từ kho và một âm tạo ngay trong cảnh.
claude_am.mjs thay AM_KHO bằng mã âm mà lời nhắc của app ghi cho tên "Kèn của bé"."""
from phim import Phim

KEN, CHUONG = 1.62, 3.55      # giây đặt hai tiếng làm mốc, thu_may.mjs dò lại đúng hai giây này trong phim


def tao():
    p = Phim('rung', giay=4)
    ho = p.them('ho', s=156, lan=1.8, toc_do=6)
    lam = p.them('lam_lam', s=152.5, lan=-1.4, toc_do=6)
    p.tao_am('chuong_la', {'loai': 'tu_do', 'gia_tri': {'dai': .4, 'lop': [{'song': 'sin', 'dai': .4, 'tan_so': 5200, 'tat': .3}]}})
    p.nhac('nhac_vui', to=.3)
    p.nen('rung_chim', to=.35)
    ho.cam_xuc(0, 'cuoi', trong=.1)
    ho.noi(.25, 'Chào bé Lam Lam!')
    p.am('AM_KHO', KEN)
    lam.cam_xuc(1.6, 'cuoi')
    lam.noi(2.15, 'Chào bác Hổ ạ!')
    p.am('chuong_la', CHUONG)
    p.may_theo(ho, lech=(-1.2, -7.6, 1.9), nhin=(-1.5, 0, 1.5), tieu_cu=30, tu=0, den=4)
    return p
