"""Tạo video mẫu có đáp án để thử phần Cover: ghép ảnh do app vẽ, máy chuyển động đã biết, cắt đúng khung đã biết, nhạc 120 nhịp.

    python tao_mau_cover.py <ffmpeg> <thư mục ra> [lời.wav ...]  -> mau.mp4, dap_an.json
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image

ANH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anh_cover'); FPS, R, C = 24, 640, 360      # ảnh riêng, cố định: đổi hình trong app không làm lệch đáp án
# ảnh, số khung, máy, cách vào cú
CU = [('ho', 47, 'day', 'cat'), ('pho_1', 36, 'phai', 'cat'), ('te', 29, 'yen', 'cat'), ('rung_1', 54, 'keo', 'cat'), ('gio', 40, 'trai', 'hoa'), ('soi', 34, 'len', 'cat')]
MAY = {'day': 'đẩy vào', 'keo': 'kéo ra', 'phai': 'lia sang phải', 'trai': 'lia sang trái', 'len': 'ngẩng lên', 'yen': 'đứng yên'}


def khung(im, may, t, giay):
    """Cắt một ô của ảnh rồi phóng về cỡ phim; t là giây trong cú."""
    W, H = im.size; k = .72; x = y = .5
    if may == 'day': k = .8/(1+.12*t)
    if may == 'keo': k = .55*(1+.12*t)
    if may in ('phai', 'trai'): x = .5+(.14*(t-giay/2))*(1 if may == 'phai' else -1)
    if may == 'len': y = .5-.13*(t-giay/2)
    w, h = W*k, H*k; a, b = np.clip(x*W-w/2, 0, W-w), np.clip(y*H-h/2, 0, H-h)
    return np.asarray(im.resize((R, C), Image.BILINEAR, box=(a, b, a+w, b+h)), np.float32)


def main(ffmpeg, ra, *loi):
    os.makedirs(ra, exist_ok=True); ds, moc, n = [], [], 0; rng = np.random.default_rng(7)
    for ten, dai, may, vao in CU:
        im = Image.open(os.path.join(ANH, ten+'.png')).convert('RGB'); k = [khung(im, may, i/FPS, dai/FPS) for i in range(dai)]
        if vao == 'hoa':                                   # 12 khung hòa mờ, tâm nằm đúng chỗ nối
            for i in range(6): w = (i+.5)/12; ds[-6+i] = ds[-6+i]*(1-w)+k[0]*w
            for i in range(6): w = (i+6.5)/12; k[i] = truoc*(1-w)+k[i]*w
        moc.append(n); n += dai; truoc = k[-1]; ds += k
    ds[60] = ds[60]*.2+255*.8                              # chớp sáng giữa cú 2, không được tính là cắt
    hz = 44100; N = int(n/FPS*hz); t = np.arange(N)/hz; a = .05*sum(np.sin(2*np.pi*f*t) for f in (220, 277.2, 329.6))
    phach = np.arange(.25, n/FPS-.1, .5)
    for i, p in enumerate(phach):
        j = int(p*hz); L = min(6000, N-j); e = np.exp(-np.arange(L)/1200); a[j:j+L] += .45*e*np.sin(2*np.pi*(55+60*np.exp(-np.arange(L)/500))*np.arange(L)/hz)
        if i % 2: L = min(3000, N-j); a[j:j+L] += .2*rng.standard_normal(L)*np.exp(-np.arange(L)/500)
    a = np.stack([a, a], 1); cau = []; t0 = .6
    for tep in loi:
        with wave.open(tep, 'rb') as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32)/32768; z = w.getframerate()
        m = int(len(x)*hz/z); x = np.interp(np.arange(m)*z/hz, np.arange(len(x)), x); j = int(t0*hz); m = min(m, N-j)
        if m <= 0: break
        a[j:j+m] += x[:m, None]*.9; cau.append([round(t0, 2), round(t0+m/hz, 2)]); t0 += m/hz+.5
    with wave.open(os.path.join(ra, 'tieng.wav'), 'wb') as w: w.setparams((2, 2, hz, 0, 'NONE', '')); w.writeframes((np.clip(a, -1, 1)*32767).astype('<i2').tobytes())
    p = subprocess.Popen([ffmpeg, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{R}x{C}', '-r', str(FPS), '-i', '-', '-i', os.path.join(ra, 'tieng.wav'), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', os.path.join(ra, 'mau.mp4')], stdin=subprocess.PIPE)
    for k in ds: p.stdin.write(np.clip(k, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait() == 0
    with open(os.path.join(ra, 'dap_an.json'), 'w', encoding='utf-8') as f: json.dump(dict(khung=n, cat=moc, may=[MAY[c[2]] for c in CU], phach=phach.tolist(), nhip=120, cau=cau), f, ensure_ascii=False)


if __name__ == '__main__': main(*sys.argv[1:])
