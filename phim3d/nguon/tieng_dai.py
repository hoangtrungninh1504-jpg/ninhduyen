"""Trộn tiếng cho phim nhiều chương. Mỗi chương để lại ke_hoach.json (số liệu âm, không phải tiếng); ở đây trộn lần lượt từng chương rồi rót
thẳng vào ffmpeg, nên phim dài mấy tiếng cũng chỉ tốn bộ nhớ của một chương. Nhạc và tiếng nền cùng tên ở hai chương liền nhau chạy tiếp
đúng chỗ đang phát; tiếng kêu dở vang nốt sang chương sau."""
import json, os, subprocess
import numpy as np
import phim
from phim import HZ, KHUNG_GIAY, TRAN, W_TRAN

VANG = 5.      # giây: tiếng kêu ở cuối chương được vang tối đa ngần này sang chương sau
SAT = .6       # nhạc bắt đầu trong ngần này giây đầu chương thì coi là chạy tiếp từ chương trước
CHEO = .15     # nối thẳng mà cùng một xe: tiếng máy hai chương hòa vào nhau trong ngần này giây
LIEN = ('nhac', 'nen')


def doc(c):
    """Kế hoạch âm của một chương; chương chưa có tiếng thì rỗng. Nhạc trong dàn ý chỉ dùng khi cảnh không tự đặt nhạc."""
    try:
        with open(os.path.join(c['thu_muc'], 'ke_hoach.json'), encoding='utf-8') as f: kh = json.load(f)
    except (OSError, ValueError): kh = dict(lop=[], tao={}, mon={}, ten={})
    kh['giay'] = c['khung']/KHUNG_GIAY; m = c.get('nhac')
    if m and not any(l['kieu'] == 'nhac' for l in kh['lop']):
        kh['lop'].append(dict(kieu='nhac', ten=m['ma'], t=0., den=kh['giay'], mo=True, to=.3)); kh['ten'].setdefault(m['ma'], m.get('ten') or m['ma'])
        if m.get('tep'): kh['mon'][m['ma']] = m['tep']
    return kh


def noi_may(a, b):
    """Chương b cắt thẳng từ chương a: xe nào có mặt ở cả hai thì tiếng máy chạy qua ranh giới, không tắt rồi nổi lại."""
    may = lambda ds, dat: {(l['ai'], l['ten']): l for l in ds if l['kieu'] == 'dong_co' and 'ai' in l and dat(l)}
    x, y = may(a['lop'], lambda l: l.get('den', a['giay']) >= a['giay']-.01), may(b['lop'], lambda l: l['t'] < .01)
    for k in x.keys() & y.keys():
        l = x[k]; l['lo'] = y[k]['tiep'] = CHEO
        if 'v' in l: l['v'] = l['v']+l['v'][-1:]*(int(CHEO*KHUNG_GIAY)+2)


def _lien(l): return l['kieu'] in LIEN and 'g' not in l


def tim_mach(ds):
    """Những bản nhạc, tiếng nền chạy liền qua các chương: [{kieu, ten, t0, t1, to, tao, mon}], giây tính theo cả phim."""
    ra, mo, T = [], {}, 0.
    for c in ds:
        kh = doc(c); D = kh['giay']; moi = {}
        for l in sorted((l for l in kh['lop'] if _lien(l)), key=lambda l: l['t']):
            ten = l['ten']; goc = json.dumps(kh['tao'].get(ten) or kh['mon'].get(ten), sort_keys=True); k = l['kieu'], ten, goc; den = min(D, l.get('den') or D); m = mo.pop(k, None) if l['t'] <= SAT else None
            if m: m['t1'] = T+den
            else: m = dict(kieu=l['kieu'], ten=ten, t0=T+l['t'], t1=T+den, to=l['to'], tao=kh['tao'].get(ten), mon=kh['mon'].get(ten), thu_muc=c['thu_muc']); ra.append(m)
            if den >= D-.01: moi[k] = m
        mo = moi; T += D
    return ra


class _Song:
    """Tiếng của một mạch, tạo một lần rồi phát tiếp ở mọi chương nó đi qua."""
    def __init__(s, m, goc): s.m, s.goc, s.a = m, goc, None
    def __call__(s):
        if s.a is None:
            A, m, dai = phim._am_thanh(), s.m, s.m['t1']-s.m['t0']
            if m['mon']: a = phim._doc_tep(phim.tim_am(m['mon'], [m['thu_muc'], s.goc])); san = False
            else:
                ct = m['tao'] or A.CO_SAN[m['ten']]; gon = phim.nhac_gon(ct, dai) if m['kieu'] == 'nhac' else None
                a = np.asarray(A.tao(ct, HZ) if gon is None else gon, 'f4'); san = A.lap_duoc(ct) or gon is not None
            if a.ndim != 2 or len(a) < 100 or not np.isfinite(a).all(): raise ValueError('âm tạo ra bị hỏng')
            s.a = a if san or len(a) >= dai*HZ else A.lap_muot(a, HZ, .8 if m['kieu'] == 'nen' else .03)
        return s.a


class _Ra:
    """Chống vỡ theo dòng: giữ lại một khúc ngắn cuối cùng để nhìn trước, nên ranh giới chương không nghe thấy."""
    def __init__(s, ghi): s.ghi, s.cu, s.cho = ghi, np.zeros((0, 2), 'f4'), np.zeros((0, 2), 'f4')
    def them(s, x, het=False):
        q = np.concatenate([s.cu, s.cho, x]); a, b = len(s.cu), len(q)-(0 if het else W_TRAN)
        if b <= a: s.cho = q[a:]; return
        y = np.clip(q*phim.chong_vo(q), -TRAN, TRAN)[a:b]; s.ghi((np.round(y*32767)).astype('<i2').tobytes())
        s.cu, s.cho = q[max(0, b-W_TRAN):b], q[b:]


def tron(ds, goc, tep, bao=lambda k: None):
    """ds: [{thu_muc, khung, cat: cắt thẳng từ chương trước, nhac: {ma, ten, tep} hoặc None}] theo thứ tự. goc: thư mục phim, nơi cất tệp âm lấy từ kho. Trả về { co, nhac_am, am_kho, thieu_tieng }."""
    mach = tim_mach(ds); song = [_Song(m, goc) for m in mach]; nhac_am, hu, dung, thieu = [], set(), set(), [False]; co = [False]
    ff = subprocess.Popen([phim.tim_ffmpeg(), '-y', '-nostdin', '-loglevel', 'error', '-f', 's16le', '-ar', str(HZ), '-ac', '2', '-i', 'pipe:0', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.abspath(tep)], stdin=subprocess.PIPE, stderr=subprocess.PIPE, **phim._an())
    try:
        ra, T, duoi, truoc, nay = _Ra(ff.stdin.write), 0., np.zeros((0, 2), 'f4'), None, doc(ds[0])
        for i, c in enumerate(ds):
            sau = doc(ds[i+1]) if i+1 < len(ds) else None; D = nay['giay']
            if sau and ds[i+1].get('cat'): noi_may(nay, sau)
            lop = [l for l in nay['lop'] if not _lien(l)]
            def hong(l, loi, e, dau=T):
                hu.add(l.get('ten') or tep_mon.get(os.path.basename(l['tep']))); thieu[0] |= not isinstance(e, ValueError); print('CHI TIẾT ÂM THANH:', loi, '|', repr(e)[:600], flush=True)
                loi = loi.rsplit(' ở giây ', 1)[0]+f' ở giây {dau+l["t"]:.0f}'
                if loi not in nhac_am: nhac_am.append(loi)
            for m, s in zip(mach, song):
                if m['t1'] <= T+.001 or m['t0'] >= T+D-.001:
                    if m['t1'] <= T+.001: s.a = None      # đã phát xong: trả bộ nhớ
                    continue
                lop.append(dict(kieu=m['kieu'], ten=m['ten'], t=max(0., m['t0']-T), den=min(D, m['t1']-T), to=m['to'], lech=max(0., T-m['t0']), tong=m['t1']-m['t0'], het=m['t1'] <= T+D+.01, song=s))
            tep_mon = {os.path.basename(x): k for k, x in nay['mon'].items()}; dung |= {l['ten'] for l in lop if l.get('ten') in nay['mon']} | {tep_mon[os.path.basename(l['tep'])] for l in lop if os.path.basename(l.get('tep', '')) in tep_mon}
            co[0] |= bool(lop); ngoai = [{**l, 't': l['t']-truoc['giay'], 'den': (l.get('den') or l['t']+1)-truoc['giay']} for l in truoc['lop'] if l['t'] > truoc['giay']-20] if truoc else []
            ngoai += [{**l, 't': l['t']+D, 'den': (l.get('den') or l['t']+1)+D} for l in sau['lop'] if l['t'] < 1.5] if sau else []
            x = phim.tron_lop({**nay, 'lop': lop}, [c['thu_muc'], goc], hong, VANG, ngoai); x[:len(duoi)] += duoi; n = round(D*HZ); duoi = x[n:]; x = x[:n]
            if sau is None: k = min(n, int(.12*HZ)); x[n-k:] *= np.linspace(1, 0, k, dtype='f4')[:, None]
            ra.them(x, sau is None); T += D; truoc, nay = nay, sau; bao((i+1)/len(ds))
        ff.stdin.close(); loi = ff.stderr.read().decode('utf8', 'replace')
        if ff.wait(): raise RuntimeError('ghép tiếng thất bại: '+loi[-300:])
    except BaseException as e:
        ff.kill(); ff.wait()
        if isinstance(e, (BrokenPipeError, OSError)): raise RuntimeError('ghép tiếng thất bại: '+ff.stderr.read().decode('utf8', 'replace')[-300:]) from e
        raise
    if not co[0] and os.path.exists(tep): os.remove(tep)
    return dict(co=co[0], nhac_am=nhac_am, am_kho=sorted(dung-hu), thieu_tieng=thieu[0])
