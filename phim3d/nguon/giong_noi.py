"""Đọc lời thoại tiếng Việt thành tiếng, chạy ngay trên máy, mỗi nhân vật một giọng.

    noi('Chào cả nhà!', giong='ho', ra='loi.wav')  -> số giây
    noi_nhieu([{'chu': ..., 'giong': ..., 'ra': ...}, ...])  -> danh sách số giây
    python giong_noi.py "Chào cả nhà!" ho loi.wav

Giọng gốc là một giọng nữ của Piper (bo_chay/giong/, hoặc thư mục trong biến NTV_GIONG). Từ giọng đó, mã này đổi riêng rẽ
cao độ (dây thanh rung nhanh chậm) và âm sắc (cổ họng dài ngắn) theo từng chu kỳ tiếng, nên giọng trầm không bị ồm ồm.
Đường cong lên xuống của sáu thanh giữ nguyên, chỉ dời cả câu. Tệp ra: WAV 16 bit, một kênh, 48 kHz.
Phim nói tiếng Anh: thêm ngon_ngu='en', giọng gốc là một giọng nữ tiếng Anh cũng của Piper, đổi giọng y như trên.
"""
import atexit, hashlib, json, os, queue, re, shutil, stat, subprocess, sys, tempfile, threading, time, unicodedata
from fractions import Fraction
import numpy as np

HZ, HZ_GOC, PHIEN_BAN = 48000, 22050, 1
O_DAY = os.path.dirname(os.path.abspath(__file__))
MO_HINH, CHAY = 'vi_VN-vais1000-medium.onnx', 'piper.exe' if os.name == 'nt' else 'piper'
with open(os.path.join(O_DAY, 'giong_can.json'), encoding='utf-8') as _f: _can = json.load(_f)      # app/moi_truong.mjs đọc cùng danh sách này
CAN_CO = (*_can['windows' if os.name == 'nt' else 'linux'], *_can['chung'])
MO_HINH_ANH = _can['anh'][0]
CAN_TIENG = {'vi': CAN_CO, 'en': (*(t for t in CAN_CO if not t.startswith(MO_HINH)), *_can['anh'])}      # giọng tiếng Anh dùng chung Piper, chỉ khác mô hình


class LoiGiong(RuntimeError): pass


# ---------------------------------------------------------------- giọng của từng nhân vật
# f0: cao độ giữa câu (Hz) | co: cỡ cổ họng, dưới 1 là to và trầm, trên 1 là bé và trong | len: lên xuống nhiều hay ít
# toc: nhanh chậm | gam: gầm gừ | hoi: hơi thì thào | run: run giọng già | tram, sang: dB dải thấp, dải cao | nghi: giây nghỉ giữa hai câu
GOC = dict(f0=230., co=1., len=1., toc=1., gam=0., hoi=0., run=0., tram=0., sang=0., nghi=.24)
GIONG = {k: {**GOC, **v} for k, v in {
    # bốn thú
    'ho': dict(ten='Hổ Vằn Lửa', f0=142, co=.83, len=1.15, toc=1.0, gam=.17, tram=2, sang=3, nghi=.2),
    'soi': dict(ten='Sói Khói', f0=212, co=.94, len=1.22, toc=1.12, sang=2, nghi=.18),
    'te': dict(ten='Tê Đá Tảng', f0=100, co=.78, len=.88, toc=.84, tram=3, sang=3, nghi=.36),
    'sau': dict(ten='Sấu Đầm Lầy', f0=164, co=.87, len=1.05, toc=.82, hoi=.34, gam=.06, nghi=.38),
    # sáu xe biết nói
    'dom_dom': dict(ten='Đom Đóm', f0=345, co=1.2, len=1.12, toc=1.14, nghi=.16),
    'lam_lam': dict(ten='Lam Lam', f0=288, co=1.09, len=1.2, toc=1.12, sang=1, nghi=.15),
    'bac_buyt': dict(ten='Bác Buýt', f0=119, co=.87, len=.95, toc=.88, run=.018, tram=3, sang=1, nghi=.32),
    'cuu_hoa': dict(ten='Lửa Nhỏ', f0=264, co=.99, len=1.15, toc=1.08, tram=1, sang=3, nghi=.17),
    'ben_ut': dict(ten='Bến Út', f0=182, co=.95, len=.78, toc=1.02, gam=.14, tram=1, nghi=.22),
    'gio': dict(ten='Gió', f0=236, co=1.04, len=1.15, toc=1.0, hoi=.12, sang=1, nghi=.24),
    'xe_may': dict(ten='Bé Ga', f0=302, co=1.12, len=1.18, toc=1.1, sang=1, nghi=.16),
    'xe_dap': dict(ten='Cút Kít', f0=330, co=1.16, len=1.05, toc=.98, hoi=.08, nghi=.22),
    'canh_sat': dict(ten='Chú Tuần Tra', f0=150, co=.92, len=1.0, toc=1.04, tram=1, sang=3, nghi=.2),
    'cuu_thuong': dict(ten='Cô Cứu Thương', f0=242, co=1.0, len=1.1, toc=1.12, sang=2, nghi=.15),
    'may_xuc': dict(ten='Bác Máy Xúc', f0=112, co=.82, len=.9, toc=.9, gam=.09, tram=3, sang=2, nghi=.3),
    'quai_thu': dict(ten='Quái Lửa', f0=98, co=.78, len=1.0, toc=.96, gam=.12, tram=4, sang=3, nghi=.26),
    'quai_buyt': dict(ten='Buýt Ác Mộng', f0=84, co=.74, len=1.08, toc=.9, gam=.2, hoi=.06, tram=5, sang=3, nghi=.3),
    'quai_ham_doc': dict(ten='Hàm Độc', f0=132, co=.80, len=1.2, toc=1.06, gam=.22, hoi=.2, tram=3, sang=4, nghi=.18),
    'quai_cop': dict(ten='Võ Sĩ Cọp', f0=90, co=.72, len=.82, toc=.8, gam=.1, tram=5, sang=1, nghi=.4),
    'quai_bac_do': dict(ten='Bác Đỏ', f0=116, co=.84, len=.92, toc=.9, gam=.07, run=.022, hoi=.08, tram=3, sang=2, nghi=.3),
    'tau_hoa': dict(ten='Xình Xịch', f0=124, co=.86, len=1.05, toc=.94, tram=3, sang=2, nghi=.28),
    'may_bay': dict(ten='Bồng Bềnh', f0=276, co=1.07, len=1.2, toc=1.1, sang=2, nghi=.17),
    'thuyen': dict(ten='Lướt Sóng', f0=186, co=.95, len=1.0, toc=.88, hoi=.14, tram=1, nghi=.3),
    # giọng chung, cho nhân vật tự tạo
    'nu': dict(ten='Cô gái'),
    'nam': dict(ten='Chàng trai', f0=130, co=.88, sang=2),
    'be': dict(ten='Em bé', f0=315, co=1.15, len=1.1, toc=1.02),
    'ong': dict(ten='Ông già', f0=128, co=.9, toc=.86, run=.024, hoi=.15, nghi=.32),
    'ba': dict(ten='Bà già', f0=208, co=.97, toc=.86, run=.026, hoi=.15, nghi=.32),
    'khong_lo': dict(ten='Khổng lồ', f0=92, co=.75, len=.95, toc=.85, gam=.1, tram=3, sang=3, nghi=.34),
    'ti_hon': dict(ten='Tí hon', f0=375, co=1.26, len=1.08, toc=1.12, nghi=.16),
}.items()}


def _mon(ma):
    """Công thức của nhân vật tự tạo, cùng chỗ với phim.py; không có thì {}."""
    try:
        with open(os.path.join(os.environ.get('NTV_TU_TAO') or os.path.join(O_DAY, '..', 'tu_tao'), ma, 'cong_thuc.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


# giọng con vật, đồ vật: bậc 0 rất trầm tới 4 rất cao; (độ cao Hz, cỡ cổ họng, thêm)
BAC_GIONG = ((118, .82, dict(tram=3, sang=2, gam=.08, len=.95, toc=.92)), (160, .91, dict(tram=1, sang=1)), (226, 1., {}), (290, 1.1, dict(len=1.1, toc=1.03)), (345, 1.19, dict(len=1.12, toc=1.08)))
LOAI_BAC = {k: b for b, t in {      # tên loài -> bậc; tên dài xét trước ("cá voi" trước "voi", "chuột túi" trước "chuột")
    0: 'hổ|sư tử|gấu|voi|hà mã|tê giác|tê đá|tê|trâu|cá sấu|sấu|cá voi|cá mập|khủng long|rồng|khỉ đột|đại bàng', 1: 'sói|bò|ngựa|lạc đà|hươu cao cổ|đà điểu|lợn rừng|hải cẩu|rùa|cóc|cú|báo|ngỗng|bạch tuộc',
    2: 'chó|cún|dê|hươu|nai|cáo|khỉ|chuột túi|ngựa vằn|kỳ lân|lợn|heo|cừu|gấu trúc|gà trống|gà mái|công|cò|thiên nga|rắn|hổ mang|ếch|tắc kè|nhện|cua|cá heo|ốc|cá ngựa|mực',
    3: 'mèo|thỏ|nhím|vịt|vẹt|bồ câu|cánh cụt|dơi|cá|tôm|sứa|sao biển|châu chấu|dế|còng|hamster', 4: 'chuột|sóc|chim|chim sẻ|gà con|ong|bướm|kiến|bọ|bọ rùa|sâu|chuồn chuồn'}.items() for k in t.split('|')}
LOAI_TEN = re.compile(r'(?<!\w)('+'|'.join(sorted(LOAI_BAC, key=len, reverse=True))+r')(?!\w)')


def _giong_con(ct, v, h):
    """Giọng theo loài, cỡ và cách gọi trong tên: mèo, thỏ cao; hổ, gấu, voi trầm; "con", "nhí", "non" thì cao hơn. Cùng loài vẫn lệch nhau chút ít."""
    ten = unicodedata.normalize('NFC', str(ct.get('ten') or '')).lower(); loai = ct.get('loai'); co = lambda s: re.search(rf'(?<!\w)(?:{s})(?!\w)', ten); cao = v.get('cao')
    xung = 'ong' if re.match(r'(ông|cụ)\s', ten) else 'ba' if co('bà nội|bà ngoại') or ten.startswith('bà ') else 'nu' if re.match(r'(cô|chị|dì|mẹ)\s', ten) else 'nam' if re.match(r'(anh|chú|bác|cậu|thầy|lính)\s', ten) else None
    mau = unicodedata.normalize('NFC', str(ct.get('ten_mau') or '')).lower(); m = LOAI_TEN.search(ten)
    if mau and (m or not xung): m = LOAI_TEN.search(mau) or m      # lấy mẫu có sẵn rồi đổi tên: loài theo mẫu
    m = m or LOAI_TEN.search({'ho': 'hổ', 'soi': 'sói', 'te': 'tê', 'sau': 'sấu'}.get(v.get('dau_rieng'), ''))
    if xung and not m: g = dict(GIONG[xung])
    else:
        if m: b = LOAI_BAC[m[1]]
        else:
            b = {'robot': 2, 'quai_vat': 1, 'ngoai_hanh_tinh': 3, 'chim': 3, 'ca': 3, 'ech': 2, 'con_trung': 4, 'con_trung_bo': 4, 'do_vat': 2+(h[3] & 1)}.get(loai, 2)
            if isinstance(cao, (int, float)) and loai == 'hai_chan': b = 3 if cao < 1.3 else 2 if cao < 1.6 else 1
        for x in (ten, mau):      # tên đang gọi xét trước, không nói gì về cỡ thì theo tên mẫu
            co = lambda q: re.search(rf'(?<!\w)(?:{q})(?!\w)', x)
            if co('nhí|non|tí hon|bé|baby') or re.search(r'(?<!bế )(?<!mẹ )(?<!gà )con$', x): b = min(4, b+2); break
            if co('bự|khổng lồ|to lớn|già'): b = max(0, b-1); break
        f, c, them = BAC_GIONG[b]; g = {**GOC, **them, 'f0': f, 'co': c, 'ten': ct.get('ten') or ''}
    g['f0'] = g['f0']*2**((h[1]/255*2-1)*1.3/12); g['co'] = g['co']*(1+(h[2]/255*2-1)*.025); return g


def giong_hop(ct, ma=''):
    """Giọng của diễn viên có tay chân: người thì theo tuổi và giới, mỗi người lệch nhau một chút; con khác thì suy từ công thức, mã."""
    ct = ct if isinstance(ct, dict) else {}; v = {**ct, **(ct.get('gia_tri') or {})}; h = hashlib.sha256(str(ma or ct.get('ma') or ct.get('ten')).encode()).digest()
    if isinstance(v.get('giong'), str) and v['giong'] in GIONG: return GIONG[v['giong']]
    if ct.get('loai') not in (None, 'nguoi') or not v:      # không ghi loại thì là người, giống kho_nv.dung
        return _giong_con(ct, v, h) if ct.get('loai') else chon_giong(ma or ct)
    try: tuoi = float(v.get('tuoi', 25))
    except (TypeError, ValueError): tuoi = 25.
    ten = unicodedata.normalize('NFC', str(ct.get('ten') or '')).lower(); gioi = re.sub(r'[^a-z]', '', unicodedata.normalize('NFD', str(v.get('gioi') or '')).lower())
    nu = gioi in ('nu', 'gai', 'female', 'f') if gioi else bool(re.search(r'(?<!\w)(chị|cô|bà|mẹ|má|dì|mợ|thím|nàng|gái|nữ|công chúa|hoàng hậu|cô dâu)(?!\w)', ten)) or str(v.get('ao')) in ('vay_lien', 'dam_cong_chua', 'ca_si_nu', 'dam_cuoi') or str(v.get('quan') or '').startswith('vay') or str(v.get('toc')) in ('hai_bim', 'hai_chum', 'duoi_ngua', 'bob', 'dai_thang', 'dai_xoan', 'dai_re_giua', 'bui_thap', 'bui_cao')      # quên ghi giới thì đoán theo cách gọi, áo, tóc
    g = dict(GIONG['ti_hon' if tuoi < 3 else 'be' if tuoi < 13 else ('ba' if nu else 'ong') if tuoi >= 60 else 'nu' if nu else 'nam'])
    if 13 <= tuoi < 18: g['f0'] *= 1.1; g['co'] *= 1.03
    if tuoi < 13 and not nu: g['f0'] *= .93; g['co'] *= .98
    if 18 <= tuoi < 60: g['f0'] *= (1.09 if tuoi < 26 else 1. if tuoi < 40 else .92); g['co'] *= (1.02 if tuoi < 26 else 1. if tuoi < 40 else .97)
    rong = 1.9 if 18 <= tuoi else .9; g['f0'] *= 2**((h[1]/255*2-1)*rong/12); g['co'] *= 1+(h[2]/255*2-1)*(.035 if 18 <= tuoi else .02); return g      # người lớn lệch nhau nhiều hơn, cùng cảnh mới phân biệt được


def chon_giong(ma, ct=None):
    """Thông số giọng của một mã nhân vật. Nhân vật tự tạo: trường giong của công thức; thiếu thì suy từ mã, lần nào cũng ra một giọng."""
    if isinstance(ma, dict) and ('ma' in ma or 'gia_tri' in ma): ma, ct = ma.get('ma') or json.dumps(ma, sort_keys=True), ma      # cả công thức
    if isinstance(ma, dict): return {**GOC, **{k: v for k, v in ma.items() if k in GOC}}                                       # thông số tự đặt
    if ma in GIONG: return GIONG[ma]
    ma = str(ma)
    if ct is None and re.fullmatch(r'nv_\w+', ma): ct = _mon(ma)
    ct = ct or {}; g = ct.get('giong') or (ct.get('gia_tri') or {}).get('giong')
    if isinstance(g, str) and g in GIONG: return GIONG[g]
    h = hashlib.sha256(ma.encode()).digest(); goc = (ct.get('gia_tri') or {}).get('kieu')
    if goc not in GIONG: goc = ('nu', 'nam', 'be', 'soi', 'lam_lam', 'khong_lo', 'ti_hon', 'ong', 'ho', 'cuu_hoa')[h[0] % 10]
    g = dict(GIONG[goc]); g['f0'] *= 2**((h[1]/255*2-1)*1.5/12); g['co'] *= 1+(h[2]/255*2-1)*.03; g['toc'] *= 1+(h[3]/255*2-1)*.04
    return g


# ---------------------------------------------------------------- chữ viết -> chữ đọc được
CHU_SO = 'không một hai ba bốn năm sáu bảy tám chín'.split()
VAN = set('''a ac ach ai am an ang anh ao ap at au ay ăc ăm ăn ăng ăp ăt âc âm ân âng âp ât âu ây e ec em en eng eo ep et ê êch êm ên ênh êp êt êu
i ia ich iêc iêm iên iêng iêp iêt iêu im in inh ip it iu o oa oac oach oai oam oan oang oanh oao oap oat oay oăc oăm oăn oăng oăt oc oe oen oeo oet oi om on ong
oong ooc op ot ô ôc ôi ôm ôn ông ôp ôt ơ ơi ơm ơn ơp ơt u ua uân uâng uât uây uê uêch uênh uôc uôi uôm uôn uông uôt uơ uy uya uych uyên uyêt uynh uyt uyu
ui um un ung up ut uc ư ưa ưc ưi ưng ưt ưu ươc ươi ươm ươn ương ươp ươt ươu ưm ưn y yêm yên yêng yêt yêu ynh yt ym'''.split())
AM_DAU = re.compile(r'(ngh|ng|nh|gh|gi|kh|ph|qu|th|tr|ch|[bcdđghklmnprstvx])?(.*)', re.S)
DAU_THANH = '\u0300\u0301\u0303\u0309\u0323'
TEN_CHU = dict(zip('abcdđefghijklmnopqrstuvwxyz', 'a bê xê đê đê e ép giê hát i gi ca lờ em en o pê quy rờ ét tê u vê vê-kép ích i dét'.replace('-', '_').split()))
VIET_TAT = {'tphcm': 'thành phố hồ chí minh', 'tp': 'thành phố', 'hcm': 'hồ chí minh', 'hn': 'hà nội', 'vn': 'việt nam',
            'ko': 'không', 'k': 'không', 'hok': 'không', 'kg': 'ki lô gam', 'km': 'ki lô mét', 'dc': 'được', 'đc': 'được', 'vs': 'với', 'mn': 'mọi người', 'ntn': 'như thế nào', 'bt': 'bình thường',
            'j': 'gì', 'vv': 'vân vân', 'ok': 'ô kê', 'okay': 'ô kê', 'oke': 'ô kê', 'hello': 'hê lô', 'bye': 'bai', 'wow': 'oao',
            'video': 'vi đê ô', 'robot': 'rô bốt', 'tv': 'ti vi', 'tivi': 'ti vi', 'game': 'ghêm', 'super': 'su pơ', 'taxi': 'tắc xi', 'yeah': 'dê', 'yes': 'dét', 'go': 'gô', 'stop': 'sờ tốp',
            'hmm': 'hừm', 'hm': 'hừm', 'zzz': 'khò khò', 'grr': 'gừ', 'grrr': 'gừ', 'gr': 'gừ', 'brr': 'bừ', 'brrr': 'bừ', 'shh': 'suỵt', 'suỵt': 'suỵt', 'ps': 'pê ét', 'ntv': 'en tê vê'}
DON_VI = {'km/h': 'ki lô mét một giờ', 'm/s': 'mét một giây', 'km': 'ki lô mét', 'cm': 'xăng ti mét', 'mm': 'mi li mét', 'm': 'mét', 'kg': 'ki lô gam', 'g': 'gam', '%': 'phần trăm', '°c': 'độ xê', '°': 'độ',
          'đ': 'đồng', 'vnđ': 'đồng', 'k': 'nghìn', 'h': 'giờ', 's': 'giây', 'tr': 'triệu', 'l': 'lít', '$': 'đô la'}


def _ba(n, du):
    """Đọc một nhóm ba chữ số; du: có nhóm đứng trước nên phải đọc đủ "không trăm"."""
    t, c, d = n//100, n//10 % 10, n % 10; r = []
    if t or du: r += [CHU_SO[t], 'trăm']
    if c > 1: r += [CHU_SO[c], 'mươi']
    elif c == 1: r.append('mười')
    elif d and r: r.append('linh')
    if d: r.append('mốt' if d == 1 and c > 1 else 'lăm' if d == 5 and c else CHU_SO[d])
    return r


def doc_so(n):
    """Số nguyên không âm thành chữ: 1205 -> "một nghìn hai trăm linh năm"."""
    n = int(n)
    if n == 0: return 'không'
    if n >= 10**9:
        ty, du = divmod(n, 10**9); return doc_so(ty)+' tỷ'+(' '+doc_so(du) if du else '')
    r = []
    for k, ten in ((10**6, 'triệu'), (10**3, 'nghìn'), (1, '')):
        x = n//k % 1000
        if x: r += _ba(x, bool(r)) + ([ten] if ten else [])
    return ' '.join(r)


def _so_chu(s):
    """Một con số như người Việt viết: 1.000.000 | 3,5 | 2.5 | 007."""
    if re.fullmatch(r'\d{1,3}(?:\.\d{3})+(?:,\d+)?', s): s = s.replace('.', '')
    elif re.fullmatch(r'\d{1,3}(?:,\d{3}){2,}', s): s = s.replace(',', '')
    m = re.fullmatch(r'(\d+)(?:[.,](\d+))?', s)
    if not m: return ' '.join(_tung(s))
    nguyen = ' '.join(_tung(m[1])) if (len(m[1]) > 1 and m[1][0] == '0') or len(m[1]) > 12 else doc_so(m[1])
    return nguyen+(' phẩy '+(doc_so(m[2]) if len(m[2]) < 3 and m[2][0] != '0' else ' '.join(_tung(m[2]))) if m[2] else '')


def _tung(s): return [CHU_SO[int(c)] for c in s if c.isdigit()]


def _tach_thanh(tu):
    d = unicodedata.normalize('NFD', tu); return unicodedata.normalize('NFC', ''.join(c for c in d if c not in DAU_THANH)), [c for c in d if c in DAU_THANH]


def la_tieng_viet(tu):
    """Có phải một tiếng Việt đọc được không ("nghiêng" có, "grừ" không)."""
    k, thanh = _tach_thanh(tu)
    if len(thanh) > 1: return False
    m = AM_DAU.fullmatch(k); dau, van = m[1] or '', m[2]
    return van in VAN or (dau == 'gi' and (van in ('', 'n') or 'i'+van in VAN)) or (dau == 'qu' and 'u'+van in VAN)


def _mot_tu(tu):
    """Một từ chữ thường -> chữ đọc được."""
    if tu in VIET_TAT: return VIET_TAT[tu]
    if la_tieng_viet(tu): return tu
    m = re.fullmatch(r'(\w{2,4}?)\1+', tu)                                # hahaha, hihi, bíp bíp viết liền
    if m and la_tieng_viet(m[1]): return ' '.join([m[1]]*(len(tu)//len(m[1])))
    t = re.sub(r'(\w)\1+', r'\1', tu)                                     # vèoooo, aaaa
    if t != tu and la_tieng_viet(t): return t
    k, thanh = _tach_thanh(t); g, t = t,  unicodedata.normalize('NFC', re.sub(r'(\w)\1+', r'\1', k))
    if thanh:                                                             # "khôôộng": bỏ chữ lặp rồi đặt lại dấu
        for i in range(len(t)-1, -1, -1):
            if t[i] in 'aăâeêioôơuưy':
                u = unicodedata.normalize('NFC', t[:i+1]+thanh[0]+t[i+1:])
                if g != tu and la_tieng_viet(u): return u
    if t in VIET_TAT: return VIET_TAT[t]
    if not re.search(r'[aeiouyăâêôơưđ]', _tach_thanh(tu)[0]):             # toàn phụ âm: đọc tên từng chữ
        return ' '.join(TEN_CHU.get(c, '').replace('_', ' ') for c in tu)
    u = g
    for a, b in (('gr', 'g'), ('br', 'b'), ('vr', 'v'), ('kr', 'c'), ('cr', 'c'), ('pr', 'p'), ('dr', 'đ'), ('bl', 'b'), ('pl', 'p'), ('f', 'ph'), ('z', 'd'), ('j', 'gi'), ('w', 'qu')):
        if u.startswith(a): u = b+u[len(a):]; break
    return u if la_tieng_viet(u) else tu


def chuan_chu(chu):
    """Chuẩn hóa lời thoại thành danh sách (câu chỉ gồm chữ và dấu phẩy, dấu kết: '.', '!' hoặc '?')."""
    s = unicodedata.normalize('NFC', str(chu)).replace('\u200b', '')
    s = re.sub(r'https?://\S+', ' ', s); s = re.sub(r'[\u2018\u2019\u201c\u201d"\'`*_~#]', ' ', s)
    s = re.sub(r'(?i)\bv\.v\.*', ' vân vân.', s); s = re.sub(r'(?i)\btp\.?\s*hcm\b', ' thành phố hồ chí minh ', s); s = re.sub(r'(?i)\btp\.\s*', ' thành phố ', s)
    def ngay(m): return f' {m[1] or ""} {doc_so(m[2])} tháng {doc_so(m[3])}'+(f' năm {doc_so(m[4])}' if m[4] else '')+' '
    s = re.sub(r'(?i)\b(ngày|mùng|hôm)\s+(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?!\d)', ngay, s); s = re.sub(r'\b()(\d{1,2})/(\d{1,2})/(\d{4})\b', lambda m: ' ngày'+ngay(m), s)
    def gio(m): return f' {doc_so(m[1])} giờ '+(f'{doc_so(m[2])} ' if m[2] and int(m[2]) else '')
    s = re.sub(r'\b([01]?\d|2[0-4])\s?[hH]([0-5]\d)?\b', gio, s); s = re.sub(r'\b([01]?\d|2[0-3]):([0-5]\d)\b', gio, s)
    s = re.sub(r'(\d)\s*/\s*(\d)', r'\1 phần \2', s); s = re.sub(r'(\d)\s*[-–]\s*(\d)', r'\1 đến \2', s); s = re.sub(r'(?<![\w.,])-(\d)', r' âm \1', s)
    s = re.sub(r'\$\s*(\d[\d.,]*\d|\d)', r'\1$', s)
    dv = '|'.join(re.escape(k) for k in sorted(DON_VI, key=len, reverse=True))
    s = re.sub(rf'(?i)(\d[\d.,]*\d|\d)\s?({dv})(?!\w)', lambda m: f' {_so_chu(m[1])} {DON_VI[m[2].lower()]} ', s)
    s = re.sub(r'\d[\d.,]*\d|\d', lambda m: f' {_so_chu(m[0])} ', s)
    s = re.sub(r'(?i)\b(nghìn|triệu|tỷ|tỉ)\s+đ\b', r'\1 đồng', s)
    s = s.replace('&', ' và ').replace('+', ' cộng ').replace('=', ' bằng ').replace('@', ' a còng ').replace('%', ' phần trăm ').replace('°', ' độ ')
    s = re.sub(r'\.{2,}|…', ' … ', s); s = re.sub(r'[;:()\[\]{}–—|\n\r]+|\s-+\s|-{2,}', ' , ', s); s = re.sub(r'[-/\\]', ' ', s)
    cau, tu = [], []
    def het(d):
        while tu and tu[-1] == ',': tu.pop()
        if tu: cau.append((' '.join(tu).replace(' ,', ','), d)); tu.clear()
    def phay():
        if tu and tu[-1] != ',': tu.append(',')
    for m in re.finditer(r'[^\W\d]+|[.!?]+|,|…', s):
        x = m[0]
        if x == ',': phay()
        elif x == '…': phay() if re.match(r'\s*[^\W\d]', s[m.end():]) and not re.match(r'\s*[A-ZĐÀ-Ỹ][^\W\d_]', s[m.end():]) else het('.')
        elif x[0] in '.!?': het('?' if '?' in x else '!' if '!' in x else '.')
        else:
            t = x.lower()
            if x.isupper() and 2 <= len(x) <= 5 and t not in VIET_TAT and x.isascii() and _mot_tu(t) == t and not la_tieng_viet(t): t = ' '.join(TEN_CHU.get(c, '') for c in t).replace('_', ' ')
            else: t = _mot_tu(t)
            if t.strip(): tu.append(t.strip())
    het('.')
    return cau


# ---------------------------------------------------------------- tiếng Anh
CHU_VIET = re.compile('[àáâãèéêìíòóôõùúýăđĩũơưạ-ỹ]')
LA_VIET = re.compile(r'[fjwz]|(?<![cn])h$|(?<!n)g$|[bdklqrsvx]$|[aeiouy][^aeiouy]+[aeiouy]')      # từ không dấu mà tiếng Việt không viết như vậy
KEU_ANH = {'grr': 'gerr', 'gr': 'gerr', 'hmm': 'hum', 'hm': 'hum', 'mmm': 'hum', 'mm': 'hum', 'shh': 'shush', 'sh': 'shush', 'brr': 'burr', 'zz': 'zizz', 'psst': 'pist', 'pst': 'pist', 'pff': 'puff', 'tsk': 'tisk'}
GIU_HOA = {'TV', 'OK', 'USA', 'US', 'UK', 'UFO', 'DJ', 'VIP', 'NTV', 'ABC', 'AI', 'FBI', 'CEO', 'ID', 'PC', 'SUV', 'GPS'}


def cau_viet(chu):
    """Câu này viết bằng tiếng Việt có dấu: từ hai phần năm số từ trở lên có chữ riêng của tiếng Việt, nhiều hơn từ nước ngoài. Câu người dùng tự gõ trong phim tiếng Anh vẫn được đọc đúng giọng Việt. Sửa thì sửa cả laCauViet trong app/kho.mjs."""
    tu = re.findall(r'[^\W\d_]+', unicodedata.normalize('NFC', str(chu)).lower()); v = [t for t in tu if CHU_VIET.search(t)]
    return bool(v) and len(v)*5 >= len(tu)*2 and len(v) > sum(bool(LA_VIET.search(t)) for t in tu if t not in v)


def tieng_anh(tu):
    """Một từ tiếng Anh -> các tiếng của nó: "beautiful!" -> ["beau", "ti", "ful!"]. Chữ e câm cuối từ bỏ đi, mỗi chữ số một tiếng. Sửa thì sửa cả tiengAnh trong app/kho.mjs."""
    k = unicodedata.normalize('NFD', tu.lower().replace('đ', 'd')); duoi = re.search(r'[,.!?…:;]?$', k)[0]; ra = []
    for m in re.findall(r'[a-z]+|\d', re.sub(r"[^a-z\d\s-]", '', k)):
        m = re.sub(r'(?<![tscx])ia|(?<![tscxgl])io|^lio', lambda x: x[0][:-1]+'h'+x[0][-1], re.sub(r'^(some|every)(?=.)', lambda x: {'some': 'som', 'every': 'evry'}[x[0]], m))      # li-on, gi-ant: hai nguyên âm liền nhau mà hai tiếng
        if len(re.findall('[aeiouy]+', m)) > 1: m = re.sub(r'(?<=[^aeiouyl])e$|(?<=[aeiouy]l)e$|(?<=[^aeiouytd])e(?=d$)|(?<=[^aeiouysxzcgh])e(?=s$)', '', m)
        ra += re.findall(r'[^aeiouy]*[aeiouy]+(?:[^aeiouy]+$|[^aeiouy]*(?=[^aeiouy][aeiouy]))?', m) or [m]
    if ra: ra[-1] += duoi
    return ra or [tu]


def chuan_chu_anh(chu):
    """Lời thoại tiếng Anh -> danh sách (câu, dấu kết), như chuan_chu. Số, tiền, giờ thì espeak-ng trong Piper tự đọc."""
    s = unicodedata.normalize('NFC', str(chu)); s = re.sub(r'https?://\S+', ' ', s); s = re.sub('[\u2018\u2019\u02bc`]', "'", s)
    s = ''.join(c for c in unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D')) if not unicodedata.combining(c)).replace('…', ' ... ').replace('&', ' and ')
    s = re.sub(r'\b(Mr|Mrs|Ms|Dr|St|Prof)\.', r'\1', s); s = re.sub(r'[;:](?!\d)|[()\[\]{}–—|\n\r]+|\s-+\s|-{2,}|\.{2,}(?=\s*[a-z])', ' , ', s); s = re.sub(r"[^A-Za-z0-9\s.,!?:'$%€£/-]|(?<![A-Za-z])'|'(?![A-Za-z])", ' ', s)
    def tu(m):
        t = m[0]
        if t.isupper() and len(t) > 1 and t not in GIU_HOA and re.search('[AEIOUY]', t): t = t.lower()
        t = re.sub(r'([ezrfml])\1{2,}', r'\1\1', re.sub(r'([^ezrfml])\1{2,}', r'\1', t, flags=re.I), flags=re.I); return KEU_ANH.get(t.lower(), t)      # Nooooo, Grrrr
    cau = []
    for m in re.finditer(r'(.+?)([.!?]+(?=\s|$)|$)', re.sub(r'[A-Za-z]+', tu, s), re.S):
        c = re.sub(r'\s*,[\s,]*', ', ', re.sub(r'\s+', ' ', m[1])).strip(" ,.!?-/:"); d = m[2]
        if re.search('[A-Za-z0-9]', c): cau.append((c, '?' if '?' in d else '!' if '!' in d else '.'))
    return cau


# ---------------------------------------------------------------- Piper
def _du(d, nn='vi'):
    try: return all(os.path.getsize(os.path.join(d, t)) > 0 for t in CAN_TIENG[nn])
    except OSError: return False


def _thu_muc(nn='vi'):
    ds = [nn == 'en' and os.environ.get('NTV_GIONG_ANH'), os.environ.get('NTV_GIONG'), os.path.join(O_DAY, '..', 'bo_chay', 'giong')]
    return next((os.path.abspath(d) for d in ds if d and _du(d, nn)), None)


def co_giong(nn='vi'):
    """Máy có sẵn bộ giọng đọc hay không. nn: 'vi' hoặc 'en'."""
    return _thu_muc(nn) is not None


class _Piper:
    """Một tiến trình Piper sống suốt phiên: nạp giọng một lần, sau đó mỗi câu chỉ tốn thời gian đọc.
    Piper và espeak-ng mở tệp bằng bảng mã cũ của Windows nên hỏng khi đường dẫn có dấu. Vì vậy: đứng ngay trong thư mục giọng,
    mọi đường dẫn đưa cho Piper đều tương đối và không dấu, chữ gửi đi viết dạng \\uXXXX."""
    def __init__(s, d, mo_hinh=MO_HINH):
        s.d, s.n, s.loi = d, 0, []
        chay = os.path.join(d, CHAY); k = {}
        if os.name == 'nt': k['creationflags'] = 0x08000000                # không bật cửa sổ đen
        elif not os.access(chay, os.X_OK): os.chmod(chay, os.stat(chay).st_mode | stat.S_IXUSR)
        _don_tam(d)
        thu = os.path.join(d, f'tam_{os.getpid()}_thu'); open(thu, 'wb').close(); os.remove(thu)      # thư mục chỉ đọc thì báo ngay
        s.p = subprocess.Popen([chay, '--model', mo_hinh, '--config', mo_hinh+'.json', '--espeak_data', 'espeak-ng-data', '--json-input', '--sentence_silence', '0',
                                '--noise_scale', '0.4', '--noise_w', '0.333', '--output_dir', '.'], cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **k)
        s.q = queue.Queue()
        threading.Thread(target=s._nghe, daemon=True).start(); threading.Thread(target=s._ghi_loi, daemon=True).start()

    def _nghe(s):
        for l in s.p.stdout: s.q.put(l.strip())
        s.q.put(None)

    def _ghi_loi(s):
        for l in s.p.stderr: s.loi = (s.loi+[l.decode('utf-8', 'replace').strip()])[-4:]

    def doc(s, cac_cau):
        """Gửi cả loạt rồi nhận dần, để Piper không phải chờ."""
        ten = []
        for c in cac_cau: s.n += 1; ten.append(f'tam_{os.getpid()}_{id(s) & 0xffff}_{s.n}.wav')
        try:
            for i, (c, t) in enumerate(zip(cac_cau, ten)):
                s.p.stdin.write(json.dumps({'text': c, 'output_file': t}).encode('ascii')+b'\n')
            s.p.stdin.flush(); ra = []; han = time.time()+60
            for t in ten:
                while True:
                    l = s.q.get(timeout=max(1., han-time.time()))
                    if l is None: raise LoiGiong('bộ đọc dừng giữa chừng: '+' | '.join(s.loi[-2:]))
                    if l.endswith(t.encode()): break
                han = time.time()+60; ra.append(_doc_wav(os.path.join(s.d, t)))
            return ra
        except (OSError, queue.Empty) as e: raise LoiGiong(f'bộ đọc không trả lời ({e!r}) '+' | '.join(s.loi[-2:]))
        finally:
            for t in ten:
                try: os.remove(os.path.join(s.d, t))
                except OSError: pass

    def song(s): return s.p.poll() is None

    def dong(s):
        try: s.p.kill(); s.p.wait(5)
        except (OSError, subprocess.SubprocessError): pass


_may, _khoa = {}, threading.Lock()      # _may: mỗi thứ tiếng một tiến trình Piper


def _doc_wav(tep):
    with open(tep, 'rb') as f: d = f.read()
    i = d.find(b'data')
    if d[:4] != b'RIFF' or i < 0: raise LoiGiong('bộ đọc trả về tệp hỏng')
    b = d[i+8:]; return np.frombuffer(b[:len(b)//2*2], '<i2').astype(np.float64)/32768


def _don_tam(d, gio=1.):
    """Bị dừng giữa lúc đọc thì các câu đang đọc dở nằm lại; tệp mới thì có thể là của một lần chạy khác."""
    try: ds = [e for e in os.scandir(d) if e.name.startswith('tam_')]
    except OSError: return
    for e in ds:
        try:
            if time.time()-e.stat().st_mtime > gio*3600: os.remove(e.path)
        except OSError: pass


def _ban_sao(d, mo_hinh=MO_HINH):
    """Chép bộ giọng ra một thư mục tên không dấu mà ghi được, dùng khi thư mục app không cho ghi hoặc Piper vẫn không mở được."""
    for g in (tempfile.gettempdir(), os.environ.get('ProgramData'), os.environ.get('PUBLIC')):
        if not g or not g.isascii(): continue
        m = os.path.join(g, 'ntv_giong_'+hashlib.sha256((d+str(os.path.getmtime(os.path.join(d, mo_hinh)))).encode()).hexdigest()[:10])
        try:
            if not os.path.isfile(os.path.join(m, 'xong')):
                for t in os.listdir(g):      # bản sao của bộ giọng cũ, đã lâu không ai dùng
                    x = os.path.join(g, t)
                    if re.fullmatch(r'ntv_giong_[0-9a-f]{10}', t) and x != m and time.time()-os.path.getmtime(x) > 3600: shutil.rmtree(x, ignore_errors=True)
                shutil.rmtree(m, ignore_errors=True); shutil.copytree(d, m, ignore=shutil.ignore_patterns('tam_*', *(t+'*' for t in (MO_HINH, MO_HINH_ANH) if t != mo_hinh))); open(os.path.join(m, 'xong'), 'w').close()
            os.utime(m); return m
        except OSError: pass
    raise LoiGiong('không có chỗ để chạy bộ đọc')


def _goi_piper(cac_cau, nn='vi'):
    d = _thu_muc(nn); mh = MO_HINH_ANH if nn == 'en' else MO_HINH
    if not d: raise LoiGiong('Chưa có bộ giọng đọc tiếng Anh' if nn == 'en' else 'Chưa có bộ giọng đọc (thư mục bo_chay/giong)')
    loi = sao = None
    for lan in range(3):                                    # 1: tại chỗ; 2: mở lại; 3: bản sao ở thư mục tên không dấu
        try:
            if nn not in _may or not _may[nn].song():
                _dong(nn)
                if lan == 2: sao = _ban_sao(d, mh)
                _may[nn] = _Piper(sao or d, mh)
            return _may[nn].doc(cac_cau)
        except (LoiGiong, OSError) as e: loi = e; _dong(nn)
    if sao: shutil.rmtree(sao, ignore_errors=True)          # bản sao cũng không chạy được thì đừng để lại 84 MB
    raise LoiGiong(f'Không đọc được lời thoại: {loi}')


def _dong(nn=None):
    for k in [nn] if nn else list(_may):
        m = _may.pop(k, None)
        if m: m.dong()


atexit.register(_dong)


# ---------------------------------------------------------------- đổi giọng
def _cao_do(x, hz, thap=100., cao=480., buoc=.005):
    """Cao độ từng 5 ms (Hz) và chỗ nào có thanh. Tự tương quan chuẩn hóa, rồi tìm đường đi trơn nhất để không nhảy quãng tám."""
    b, w = int(hz*buoc), 1024; n = max(1, len(x)//b); L0, L1 = int(hz/cao), int(hz/thap)
    k = np.lib.stride_tricks.sliding_window_view(np.pad(x, (w//2, w+b)), w)[::b][:n]; k = k-k.mean(1, keepdims=True); h = np.hanning(w)
    f = np.fft.rfft(k*h, 2*w); r = np.fft.irfft(np.abs(f)**2)[:, :L1+2]; rw = np.fft.irfft(np.abs(np.fft.rfft(h, 2*w))**2)[:L1+2]
    r = r/(r[:, :1]+1e-9)/(rw/rw[0]); lag = np.arange(L0, L1+1); s = r[:, L0:L1+1]-.12*np.log2(lag/L0)/np.log2(L1/L0)
    phat = 1.6*np.abs(np.log2(lag[:, None]/lag[None])); d = s[0].copy(); ve = np.zeros((n, len(lag)), np.int32)
    for i in range(1, n): q = d[None]-phat; ve[i] = q.argmax(1); d = q[np.arange(len(lag)), ve[i]]+s[i]
    j = int(d.argmax()); duong = np.empty(n, int)
    for i in range(n-1, -1, -1): duong[i] = j; j = ve[i, j]
    a = r[np.arange(n), lag[duong]-1]; c = r[np.arange(n), lag[duong]]; e = r[np.arange(n), lag[duong]+1]
    tinh = np.clip((a-e)/(2*(a-2*c+e)-1e-9), -.5, .5); f0 = hz/(lag[duong]+tinh)
    nl = np.sqrt((k**2).mean(1)); co = (c > .5) & (nl > .03*np.percentile(nl, 95))
    co = np.convolve(co, np.ones(5), 'same') >= 3
    return f0, co


def _moc_chu_ky(y, hz, f0, co, buoc):
    """Vị trí từng chu kỳ rung trong đoạn có thanh, cách đều 5 ms ở đoạn không thanh. Trả về (mốc, có thanh)."""
    n = len(y); M, V = [], []; T = lambda p: hz/f0[min(len(f0)-1, max(0, int(p/buoc)))]
    d = np.diff(np.concatenate([[0], co.astype(int), [0]])); doan = list(zip(np.flatnonzero(d > 0), np.flatnonzero(d < 0))); truoc = 0
    def khong(a, b):
        k = int((b-a)//(hz*.005))
        if k > 0: q = a+(np.arange(k)+.5)*(b-a)/k; M.extend(q); V.extend([False]*k)
    dau = 1 if (y**3).sum() >= 0 else -1
    for a, b in doan:
        a, b = int(a*buoc), min(n-1, int(b*buoc))
        if b-a < hz*.02: continue
        g = a+int(np.argmax(np.abs(y[a:b]))); t = T(g); lo, hi = max(0, int(g-t/2)), min(n, int(g+t/2)); g = lo+int(np.argmax(dau*y[lo:hi])); ds = [g]
        for chieu in (1, -1):
            p = g
            while True:
                t = T(p); w = int(t*.6); c = int(p+chieu*t); r = int(t*.18)
                if c-w-r < 0 or c+w+r >= n or p-w < 0 or p+w >= n or not a-t*.3 <= c <= b+t*.3: break
                mau = y[p-w:p+w]; v = np.correlate(y[c-r-w:c+r+w], mau, 'valid'); q = np.abs(np.arange(len(v))-r)/max(1, r)
                p = c-r+int(np.argmax(v*(1-.15*q*np.sign(v)))); ds.append(p)
        ds = sorted(set(ds)); khong(truoc, ds[0]); M.extend(ds); V.extend([True]*len(ds)); truoc = ds[-1]
    khong(truoc, n-1)
    return np.array(M, float), np.array(V, bool)


def _ke(x, hz, tan, db, thap):
    """Bộ lọc kệ bậc hai: nâng hạ dải thấp hoặc dải cao db decibel quanh tần số tan."""
    from scipy.signal import lfilter
    if abs(db) < .05: return x
    A = 10**(db/40); w = 2*np.pi*tan/hz; c = np.cos(w); al = np.sin(w)/2*np.sqrt(2); q = 2*np.sqrt(A)*al; k = 1 if thap else -1
    b = [A*((A+1)-k*(A-1)*c+q), k*2*A*((A-1)-k*(A+1)*c), A*((A+1)-k*(A-1)*c-q)]; a = [(A+1)+k*(A-1)*c+q, -k*2*((A-1)+k*(A+1)*c), (A+1)+k*(A-1)*c-q]
    return lfilter(np.array(b)/a[0], np.array(a)/a[0], x)


def doi_giong(x, g, cao=0., toc=1., ket='.', tieng=9):
    """x: một câu 22050 Hz của giọng gốc -> cùng câu 48 kHz theo thông số giọng g. Cao độ, âm sắc và tốc độ đổi độc lập.
    tieng: số tiếng trong câu; câu một hai tiếng được giọng gốc đọc cụt ngủn nên phải ngân thêm ở chỗ có thanh."""
    from scipy.signal import resample_poly, butter, sosfilt
    f0, co = _cao_do(x, HZ_GOC); giua = float(np.exp(np.median(np.log(f0[co])))) if co.any() else 230.
    ti = Fraction(HZ/HZ_GOC/g['co']).limit_denominator(320); y = resample_poly(x, ti.numerator, ti.denominator); r = float(ti)/(HZ/HZ_GOC)   # r > 1: cổ họng to
    f1 = f0/r; buoc = len(y)/max(1, len(f0)); M, V = _moc_chu_ky(y, HZ, f1, co, buoc)
    if len(M) < 3: return _ke(y, HZ, 3500, g['sang'], False)
    muc = g['f0']*2**(cao/12); dich = muc*(f0/giua)**g['len']; dai = max(1e-3, r*max(.4, min(2.5, g['toc']*toc)));    # y dài gấp r nên phải rút lại
    can = {1: .32, 2: .54, 3: .7}.get(tieng, 0)*HZ_GOC-len(x); keo = 1+min(1.3, max(0., can/(HZ_GOC*.005*max(8, co.sum()))))
    moc_ra = np.concatenate([[0], np.cumsum(np.where(co, keo, 1.)*buoc/dai)]); moc_vao = np.arange(len(moc_ra))*buoc; het = float(moc_ra[-1])
    if ket == '?' and co.any():                                                           # câu hỏi: cuối câu nhấc nhẹ
        cuoi = int(np.flatnonzero(co)[-1]); k = 55; i = np.arange(len(f0)); dich = dich*2**(np.clip((i-cuoi+k)/k, 0, 1)*2.2/12)
    dich = np.clip(dich, 55, 700); rng = np.random.default_rng(7); pha = 0; t = 0.; P, I, W, TT = [], [], [], []
    khoang = np.diff(M); trai = np.concatenate([[khoang[0]], khoang]); phai = np.concatenate([khoang, [khoang[-1]]]); giua_moc = (M[1:]+M[:-1])/2
    while t < het:
        q = float(np.interp(t, moc_ra, moc_vao)); i = int(np.searchsorted(giua_moc, q)); k = min(len(f0)-1, int(q/buoc))
        if V[i]:
            T = HZ/dich[k]
            if g['run']: T /= 1+g['run']*np.sin(2*np.pi*5.4*t/HZ)
            if g['gam']: T *= 1+.05*g['gam']*rng.standard_normal()
            Tv = min(trai[i], phai[i]) if max(trai[i], phai[i]) > 1.6*min(trai[i], phai[i]) else (trai[i]+phai[i])/2
            w = min(1.25, max(.75, (T/Tv)**.5)); pha ^= 1
            if g['gam']: w *= 1+g['gam']*(1 if pha else -1)
        else: T = HZ*.005; w = 1.; Tv = None
        P.append(t); I.append(i); W.append(w); t += T
    ra = np.zeros(int(het)+HZ//10); n = len(y); goc = HZ//40; ra = np.concatenate([np.zeros(goc), ra])
    for p, i, w in zip(P, I, W):
        m = M[i]; a, b = trai[i], phai[i]
        if V[i]:                                                                         # ở rìa đoạn, khoảng bên không thanh ngắn quá thì mượn bên kia
            if a > 1.6*b or b > 1.6*a: a = b = max(a, b) if max(a, b) < HZ/90 else min(a, b)
        a, b = int(min(a, HZ*.018)), int(min(b, HZ*.018)); c = int(m); d0 = p+goc; e = int(d0); le = d0-e
        if c-a < 0 or c+b+1 >= n or a < 2 or b < 2 or e-a < 0 or e+b+1 >= len(ra): continue
        s = y[c-a-1 if c-a else 0:c+b] if le and c-a-1 >= 0 else None
        o = y[c-a:c+b]
        if s is not None: o = o*(1-le)+s[:-1]*le                                         # dời lẻ mẫu để cao độ không rung
        cua = np.concatenate([.5-.5*np.cos(np.pi*np.arange(a)/a), .5+.5*np.cos(np.pi*np.arange(b)/b)])
        ra[e-a:e+b] += o*cua*w
    ra = ra[goc:goc+int(het)+1]
    if g['hoi']:                                                                         # hơi thở: tiếng xì đi theo độ to của dải cao
        nh = rng.standard_normal(len(ra)); sx = butter(2, [1400, 7000], 'band', fs=HZ, output='sos'); xi = sosfilt(sx, nh)
        be = np.sqrt(np.maximum(0, sosfilt(butter(2, 30, fs=HZ, output='sos'), ra**2))); xi *= be/(np.sqrt((xi**2).mean())+1e-9)
        ra = ra*(1-.35*g['hoi'])+xi*.26*g['hoi']
    ra = _ke(_ke(ra, HZ, 220, g['tram'], True), HZ, 2800, g['sang'], False)
    return sosfilt(butter(2, max(45, muc*.5), 'high', fs=HZ, output='sos'), ra)


def _cat_lang(x, hz, dau=.03, duoi=.07):
    """Cắt khoảng lặng đầu và cuối, chừa một chút cho tự nhiên, vuốt mép để không kêu tách."""
    b = hz//200; n = len(x)//b
    if n < 4: return x
    e = np.sqrt((x[:n*b].reshape(n, b)**2).mean(1)); k = np.flatnonzero(e > max(1e-4, e.max()*.012))
    if not len(k): return x
    x = x[max(0, k[0]*b-int(dau*hz)):min(len(x), (k[-1]+1)*b+int(duoi*hz))].copy(); m = min(len(x)//2, int(.006*hz)); v = np.linspace(0, 1, m)
    x[:m] *= v; x[-m:] *= v[::-1]
    return x


def _deu(x, dich=-19.):
    """Đưa mọi giọng về cùng độ to nghe được, ép êm các đỉnh để không vỡ tiếng."""
    b = HZ//50; n = len(x)//b
    if not n: return x
    e = np.sqrt((x[:n*b].reshape(n, b)**2).mean(1)); e = e[e > e.max()*.1]; x = x*10**(dich/20)/max(1e-6, float(np.sqrt((e**2).mean())))
    a = np.abs(x); n0 = .6; return np.where(a > n0, np.sign(x)*(n0+(.88-n0)*np.tanh((a-n0)/(.88-n0))), x)


# ---------------------------------------------------------------- gọi từ ngoài
def _kho():
    d = os.environ.get('NTV_KHO_DEM', '')
    return None if d.lower() in ('tat', '0') else os.path.join(os.path.abspath(d or os.path.join(O_DAY, '..', '.kho_dem')), 'giong')


def _don(d, toi_da=300):
    """Kho đệm đầy thì bỏ các câu lâu không dùng."""
    try:
        ds = sorted((e for e in os.scandir(d) if e.name.endswith('.wav')), key=lambda e: e.stat().st_mtime)
        for e in ds[:max(0, len(ds)-toi_da)]: os.remove(e.path)
    except OSError: pass


def _ghi(tep, x):
    import wave
    tep = os.path.abspath(tep); os.makedirs(os.path.dirname(tep), exist_ok=True); tam = f'{tep}.{os.getpid()}.tam'
    with open(tam, 'wb') as f, wave.open(f, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ); w.writeframes((np.clip(x, -1, 1)*32767).round().astype('<i2').tobytes())
    os.replace(tam, tep)


def _so(v, ten, a, b):
    try: v = float(v)
    except (TypeError, ValueError): raise ValueError(f'{ten} phải là số')
    if not np.isfinite(v): raise ValueError(f'{ten} phải là số')
    return min(b, max(a, v))


def noi_nhieu(viec):
    """Đọc cả loạt lời thoại một lượt. viec: danh sách {chu, giong, toc, cao, ra, ngon_ngu}. Trả về số giây từng câu."""
    ket, can, kho = [None]*len(viec), [], _kho()
    for i, v in enumerate(viec):
        g = chon_giong(v.get('giong') or 'nu'); toc = _so(v.get('toc', 1.), 'toc', .5, 2.); cao = _so(v.get('cao', 0.), 'cao', -12., 12.); nn = 'en' if v.get('ngon_ngu') == 'en' else 'vi'; cau = (chuan_chu_anh if nn == 'en' else chuan_chu)(v['chu'])
        ma = hashlib.sha256(json.dumps([*(['en'] if nn == 'en' else []), PHIEN_BAN, cau, {k: g[k] for k in GOC}, toc, cao], sort_keys=True).encode()).hexdigest()[:24]
        q = kho and os.path.join(kho, ma+'.wav')
        if q and os.path.isfile(q):
            try:
                x = _doc_wav(q); os.utime(q); os.makedirs(os.path.dirname(os.path.abspath(v['ra'])), exist_ok=True); shutil.copyfile(q, v['ra']); ket[i] = len(x)/HZ; continue
            except (OSError, LoiGiong): pass
        can.append((i, v['ra'], g, toc, cao, cau, q, nn))
    if not can: return ket
    gui = {'vi': [c.capitalize()+'.' for *_, cau, _, nn in can if nn == 'vi' for c, _ in cau], 'en': [c+d for *_, cau, _, nn in can if nn == 'en' for c, d in cau]}      # giọng tiếng Anh tự lên giọng theo dấu ! và ?
    with _khoa: tho = {nn: iter(_goi_piper(ds, nn) if ds else ()) for nn, ds in gui.items()}
    moi = False
    for i, ra, g, toc, cao, cau, q, nn in can:
        khuc = []
        for k, (c, d) in enumerate(cau):
            if k: khuc.append(np.zeros(int(g['nghi']/toc*HZ)))
            khuc.append(_cat_lang(doi_giong(_cat_lang(next(tho[nn]), HZ_GOC), g, cao, toc, *((d, len(c.split())) if nn == 'vi' else ('.', sum(len(tieng_anh(w)) for w in c.split())))), HZ))
        x = _deu(np.concatenate(khuc)) if khuc else np.zeros(int(.3*HZ)); _ghi(ra, x); ket[i] = len(x)/HZ      # lời không có chữ nào: một nhịp lặng
        if q:
            try: _ghi(q, x); moi = True
            except OSError: pass
    if moi: _don(kho)
    return ket


def noi(chu, giong='nu', toc=1., cao=0., ra=None, ngon_ngu='vi'):
    """Đọc chu bằng giọng của nhân vật ra tệp WAV, trả về số giây. toc: nhân tốc độ riêng của nhân vật (1.2 nhanh hơn);
    cao: cộng thêm nửa cung (2 là cao hơn một chút, -2 là trầm hơn). Chưa có bộ giọng thì báo LoiGiong.
    ngon_ngu: 'vi' hoặc 'en'."""
    if not ra: raise ValueError('thiếu tên tệp ra')
    return noi_nhieu([dict(chu=chu, giong=giong, toc=toc, cao=cao, ra=ra, ngon_ngu=ngon_ngu)])[0]


if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit('Dùng: python giong_noi.py "lời thoại" <giọng> <ra.wav>\nGiọng: '+', '.join(GIONG))
    try: print(f'{noi(sys.argv[1], sys.argv[2], ra=sys.argv[3]):.2f} giây')
    except (LoiGiong, ValueError) as e: sys.exit(str(e))
