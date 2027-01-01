"""Chấm lời app tự hát rõ tới đâu: hát các câu thử rồi nhờ máy nhận tiếng nói Whisper chép lại, đếm tỉ lệ chữ cái sai.
Chỉ dùng khi phát triển, không đóng gói cùng app. Cần bộ giọng (NTV_GIONG) và:  pip install faster-whisper   (MIT; mô hình Whisper của OpenAI, MIT)

    python cham_loi_hat.py hat <thư mục> [chinh|cham] [giọng ...]      # bằng Python có numpy, scipy: ghi các câu hát
    python cham_loi_hat.py cham <thư mục> [small]                      # bằng Python có faster-whisper: in tỉ lệ sai

Bộ `chinh` để thử nghiệm, chỉnh số. Bộ `cham` chỉ để báo kết quả cuối: đừng chỉnh theo nó, nếu đã lỡ thì viết bộ câu mới."""
import json, os, re, sys, unicodedata
import numpy as np

CAU = {'chinh': [['Buổi sáng em đến trường', 'Cô giáo cười thật hiền', 'Bạn bè ngồi quanh lớp', 'Cùng học bài chăm ngoan'], ['Con cá vàng bơi lội', 'Trong hồ nước trong xanh', 'Chiếc đuôi dài mềm mại', 'Lấp lánh dưới nắng vàng'], ['Mẹ nấu cơm trong bếp', 'Bố tưới cây ngoài vườn', 'Em lau bàn sạch sẽ', 'Cả nhà mình vui ghê']],
       'cham': [['Chiếc thuyền nhỏ ra khơi', 'Gió thổi căng cánh buồm', 'Đàn chim bay theo sóng', 'Hát vang lời biển xanh'], ['Ông trăng tròn trên cao', 'Soi sáng khắp xóm làng', 'Chúng em cầm đèn lồng', 'Nhảy múa quanh gốc đa'], ['Đoàn tàu chạy xình xịch', 'Chở hành khách về quê', 'Qua cánh đồng lúa chín', 'Qua dòng sông hiền hòa']]}


def hat(d, bo='cham', *giong):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
    import hat as H, giong_noi as G
    from scipy.signal import resample_poly
    os.makedirs(d, exist_ok=True); ra, chu = {}, {}; ghi = lambda k, x, c, a, b: (ra.__setitem__(k, resample_poly(x, a, b).astype('f4')), chu.__setitem__(k, c))
    with G._khoa: doc = G._goi_piper([c+'.' for b in CAU[bo] for c in b])
    for i, (x, c) in enumerate(zip(doc, (c for b in CAU[bo] for c in b))): ghi(f'doc_thuong/{i}', x, c, 320, 441)
    for g in giong or ('nu', 'nam', 'be', 'ho'):
        for j, loi in enumerate(CAU[bo]):
            b = H.soan_bai(loi); x, t = H.tieng_hat(b, g); k = H.tu_hat(b, g)['tieng'].mean(1)
            for c in range(4):
                i = [n for n, q in enumerate(b['not']) if q[4] == c]; u, v = int((t['cao'][i[0]][0]-.25)*48000), int((t['cao'][i[-1]][1]+.15)*48000); ghi(f'hat_{g}/{j*4+c}', x[u:v], loi[c], 1, 3); ghi(f'co_nhac_{g}/{j*4+c}', k[u:v], loi[c], 1, 3)
    np.savez(os.path.join(d, 'cau.npz'), **{k.replace('/', '__'): v for k, v in ra.items()}); json.dump(chu, open(os.path.join(d, 'chu.json'), 'w', encoding='utf-8'), ensure_ascii=False)


def sai(a, b):
    d = list(range(len(b)+1))
    for i, x in enumerate(a):
        p, d[0] = d[0], i+1
        for j, y in enumerate(b): p, d[j+1] = d[j+1], min(d[j+1]+1, d[j]+1, p+(x != y))
    return min(1., d[-1]/len(a))


def cham(d, mo='small'):
    from faster_whisper import WhisperModel
    m = WhisperModel(mo, device='cpu', compute_type='int8'); z = np.load(os.path.join(d, 'cau.npz')); chu = json.load(open(os.path.join(d, 'chu.json'), encoding='utf-8')); kq = {}
    gon = lambda s: re.sub(r'[^\w ]', '', unicodedata.normalize('NFC', s.lower())).strip(); ko = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s.replace('đ', 'd')) if not unicodedata.combining(c))
    for k, c in chu.items():
        x = z[k.replace('/', '__')]; s, _ = m.transcribe(np.pad(x/np.abs(x).max()*.5, 5000), language='vi', beam_size=1, temperature=0, condition_on_previous_text=False, without_timestamps=True, max_new_tokens=40); s = gon(' '.join(q.text for q in s)); c = gon(c); kq.setdefault(k.split('/')[0], []).append((sai(ko(c), ko(s)), sai(c, s)))
    for k, v in kq.items(): print(f'{k:14} sai {np.mean(v, 0)[0]:.1%} chữ cái không tính dấu, {np.mean(v, 0)[1]:.1%} tính cả dấu ({len(v)} câu)', flush=True)


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('hat', 'cham'): sys.exit(__doc__)
    {'hat': hat, 'cham': cham}[sys.argv[1]](*sys.argv[2:])
