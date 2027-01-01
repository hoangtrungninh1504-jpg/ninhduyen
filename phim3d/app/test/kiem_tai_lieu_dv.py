"""Mọi tên Claude đọc trong app/DIEN_VIEN.md phải có thật trong kho: nhân vật, động tác, dáng đi, cảm xúc, điệu nhảy, tương tác.
    python kiem_tai_lieu_dv.py      -> dòng cuối là JSON {"loi": [...], "so": {...}}"""
import json, os, re, sys, unicodedata
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(G, 'nguon'))
import kho_nv, dong_tac, nhay_mua, tuong_tac, cam_xuc_than, net_mat, dong_tac_chay, doi_thuong

d = unicodedata.normalize('NFC', open(os.path.join(G, 'app', 'DIEN_VIEN.md'), encoding='utf-8').read()); loi, so = [], {}
def thu(nhom, ds, f):
    so[nhom] = len(ds)
    for x in ds:
        try:
            if not f(x): loi.append(f'{nhom}: {x}')
        except Exception as e: loi.append(f'{nhom}: {x}: {e}')
ma = lambda s: re.findall(r'`([^`]+)`', s)
muc = {m[0]: m[1] for m in re.findall(r'^## (\d)\. .*?\n(.*?)(?=^## |\Z)', d, re.S | re.M)}
m1 = muc['1'].split('**Người dùng tự tạo**')[0].split('**Người**')[1]
thu('nhân vật mã', ma(m1), kho_nv.tim)
ten = [x.strip() for dong in re.findall(r'\*\*[^*]+\*\*: ([^\n]+)', m1) for doan in dong.split(' · ') for x in re.sub(r'\*\*[^*]+\*\*:?', '', doan).split(',') if '`' not in x and x.strip()]
thu('nhân vật tên', ten, kho_nv.tim)
_k = {dong_tac.chuan(x) for v in dong_tac.TEN.values() for x in v} | set(dong_tac._KHAC); co = lambda x: dong_tac.chuan(x) in _k or any(dong_tac.chuan(x) in v for v in dong_tac._TT.values())
thu('dáng đi', [x.strip("'") for x in ma(re.search(r'- `kieu`: (.*)', muc['2'])[1])], lambda x: x in dong_tac_chay.DANG_DI or co(x))
c = re.search(r'- Có sẵn: (.*)', muc['3'])[1]; thu('động tác', [x.strip() for x in re.split(r'[,.]', re.sub(r'`[^`]+`|Bốn chân:|Chim:', ' ', c)) if x.strip()]+ma(c), co)
v = muc['3'].split('**Việc đời thường')[1].split('\n- **')[0]; cc = muc['3'].split('**Cử chỉ bàn tay**')[1].split('Ví dụ')[0]; thu('cử chỉ', ma(cc), co); thu('việc đời thường', [x for x in ma(v) if '(' not in x and '=' not in x and '.' not in x], lambda x: doi_thuong.tim(x))
loi += [f'DIEN_VIEN.md thiếu việc: {x}' for x in doi_thuong.TEN if f'`{x}`' not in v]
m4 = muc['4'].split('\n'); thu('cảm xúc', re.search(r': `([a-z_ ]+)`', m4[0])[1].split(), lambda x: net_mat.mat_cua(x) is not None)
thu('diễn', re.search(r': `([a-z_ ]+)`', m4[1])[1].split(), lambda x: x in cam_xuc_than.CAM_XUC)
dieu = re.search(r'- Điệu: `([a-z_ ]+)`.*?`(\w+)`', muc['5']); thu('điệu', dieu[1].split()+[dieu[2]], lambda x: x in nhay_mua.DIEU)
thu('tương tác', ma(re.search(r'- Hai người: (.*)', muc['5'])[1]), lambda x: x in tuong_tac.TUONG_TAC)
thu('đội hình', re.search(r"# (hang_ngang[a-z_ ]*)", muc['5'])[1].split(), lambda x: len(nhay_mua.doi_hinh(5, x, 1.4)) == 5)
_b = kho_nv.bang()['loai']; _chon = lambda loai, o: next([c['ma'] for c in t['chon']] for t in _b[loai]['truong'] if t['ma'] == o)
for o, loai, mau in (('toc', 'nguoi', r'`toc` \(([^)]+)\)'), ('ao', 'nguoi', r'`ao` \(([^)]+)\)'), ('trang_phuc', 'hai_chan', r'`trang_phuc`: (`[^`]+`)')):      # tả áo, tóc theo lời kể
    c = re.search(mau, d); x = ' '.join(ma(c[1])).split() if c else ['chưa chỉ cách đổi']; thu(o, x, lambda v, o=o, loai=loai: v in _chon(loai, o))
if json.load(open(os.path.join(G, 'nguon', 'tuy_chon_dv.json'), encoding='utf-8')) != json.loads(json.dumps(kho_nv.bang())): loi.append('tuy_chon_dv.json cũ: chạy lại python nguon/kho_nv.py')
print(json.dumps(dict(loi=loi, so=so), ensure_ascii=False))
