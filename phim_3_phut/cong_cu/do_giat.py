"""Dò khung lạc lõng (nháy, giật, vật nhảy chỗ rồi về) trong khung đã vẽ: python do_giat.py <thư mục khung chương>...
Khung i lạ khi khác cả hai khung bên cạnh nhiều hơn hẳn mức hai khung ấy khác nhau. Cũng báo chỗ đổi đột ngột để đối chiếu với bảng cú."""
import subprocess, sys
import numpy as np
for d in sys.argv[1:]:
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-start_number', '0', '-i', f'{d}/f_%05d.jpg', '-vf', 'scale=192:108', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    F = np.frombuffer(r, 'u1').reshape(-1, 108, 192).astype('f4'); a = np.abs(np.diff(F, axis=0)).mean((1, 2)); b = np.abs(F[2:]-F[:-2]).mean((1, 2))
    la = [(i+1, a[i], a[i+1], b[i]) for i in range(len(b)) if min(a[i], a[i+1]) > 3 and min(a[i], a[i+1]) > 1.25*b[i]]; cat = [i+1 for i in range(1, len(a)-1) if a[i] > 12 and a[i] > 2.2*max(a[i-1], a[i+1])]
    print(d, 'khung lạ:', [f'{k/24:.2f}' for k, *_ in la], '| chỗ cắt:', [f'{k/24:.2f}' for k in cat])
    # khung đầu (hoặc cuối) một cú còn mang tông màu của cú kia: độ rực của nó lệch hẳn khung kế bên trong cùng cú
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-start_number', '0', '-i', f'{d}/f_%05d.jpg', '-vf', 'scale=96:54', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
    C = np.frombuffer(r, 'u1').reshape(-1, 54*96, 3).astype('f4'); ruc = (C.max(2)-C.min(2)).mean(1); sang = C.mean((1, 2))
    print('   lệch màu ở mép cú:', [f'{k/24:.2f}' for c in cat for k in (c, c-2) if 0 <= k < len(ruc)-1 and (abs(ruc[k]-ruc[k+1]) > .12*max(ruc[k], ruc[k+1]) or abs(sang[k]-sang[k+1]) > 6)])
