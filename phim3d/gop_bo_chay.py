"""Tạo thư mục bo_chay/ cho Windows 64-bit: Python, Node, bộ dựng hình Blender (bpy), ffmpeg, bộ giọng đọc.
Dùng: python3.13 gop_bo_chay.py <thư mục đích> [thư mục lưu tạm]   (chạy được trên Linux/macOS/Windows)
      python gop_bo_chay.py --ma_nguon <bo_chay đã tạo> <thư mục đích>   tải mã nguồn GPL đúng bản đang kèm, để đăng cạnh gói cài
      Chỉ cần bộ giọng đọc thì chạy app/tai_giong.py."""
import hashlib, json, os, re, shutil, subprocess, sys, urllib.request, zipfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app'))
from tai_giong import ESPEAK, GIAY_PHEP, MO_HINH, MO_HINH_ANH, gop_giong, tai, tai_dung

PY, GOI = '3.13.9', ['bpy==5.3.1', 'numpy', 'scipy', 'scikit-image', 'pillow', 'imageio-ffmpeg', 'msvc-runtime']


def ban_ffmpeg(exe):
    """Đọc ngay trong tệp ffmpeg.exe: phiên bản, tùy chọn lúc dịch, bản x264 và x265 nằm trong đó."""
    with open(exe, 'rb') as f: d = f.read()
    tim = lambda mau: (re.search(mau, d) or [None, b''])[1].decode('ascii')
    v = dict(day_du=tim(rb'(\d+\.\d+(?:\.\d+)?-[\w.-]*www\.gyan\.dev)'), tuy_chon=tim(rb'(--enable-gpl [ -~]+)'), x264=tim(rb'r\d{4} ([0-9a-f]{7,40})\0'), x265=tim(rb'(\d\.\d+\+\d+-[0-9a-f]{7,})\0')); v['ban'] = v['day_du'].split('-')[0]
    assert v['ban'] and '--enable-version3' in v['tuy_chon'], f'không nhận ra bản ffmpeg đang kèm: {v}'
    return v


def nguon_gpl(dich):
    """Mã nguồn đúng bản của các chương trình GPL trong bộ chạy: tên tệp -> địa chỉ."""
    v = ban_ffmpeg(f'{dich}/ffmpeg/ffmpeg.exe'); b = GOI[0].split('==')[1]
    return {f'ffmpeg-{v["ban"]}.tar.xz': f'https://ffmpeg.org/releases/ffmpeg-{v["ban"]}.tar.xz',
            **({f'x264-{v["x264"]}.tar.gz': f'https://code.videolan.org/videolan/x264/-/archive/{v["x264"]}/x264-{v["x264"]}.tar.gz'} if v['x264'] else {}),
            f'blender-{b}.tar.xz': f'https://download.blender.org/source/blender-{b}.tar.xz',
            f'espeak-ng-{ESPEAK[:7]}.zip': f'https://github.com/rhasspy/espeak-ng/archive/{ESPEAK}.zip'}


def ghi_giay_phep(dich, tam):
    """ffmpeg và Blender theo GPL phiên bản 3: phải kèm giấy phép và nơi lấy mã nguồn."""
    v, ng = ban_ffmpeg(f'{dich}/ffmpeg/ffmpeg.exe'), nguon_gpl(dich); gpl = tai_dung(*GIAY_PHEP['espeak-ng-COPYING.txt'], os.path.join(tam, 'gpl-3.0.txt'))      # nguyên văn GPLv3, trùng COPYING.GPLv3 của ffmpeg
    lay = lambda t: next((u for n, u in ng.items() if n.startswith(t)), 'https://code.videolan.org/videolan/x264')
    ghi = {'ffmpeg/giay_phep': f"""FFMPEG: GHI CÔNG VÀ GIẤY PHÉP

ffmpeg.exe {v['day_du']}, không sửa đổi, do www.gyan.dev dịch, lấy từ gói Python imageio-ffmpeg.
Giấy phép GNU GPL phiên bản 3 hoặc mới hơn (xem GPL-3.0.txt), vì có x264 và x265.
App gọi ffmpeg như một chương trình riêng. Bạn được phép thay bằng bản khác.

Mã nguồn:
  FFmpeg {v['ban']}: {lay('ffmpeg')}
  x264 {v['x264']}: {lay('x264')}
  x265 {v['x265']}: https://bitbucket.org/multicoreware/x265_git
  Các thư viện khác trong bản dịch này: https://www.gyan.dev/ffmpeg/builds/#libraries
  Trang của bản dịch: https://www.gyan.dev/ffmpeg/builds/

Tùy chọn lúc dịch:
  {v['tuy_chon']}
""", 'python/giay_phep_blender': f"""BLENDER: GHI CÔNG VÀ GIẤY PHÉP

{GOI[0].replace('==', ' ')} (Blender dạng gói Python) của Blender Foundation, giấy phép GNU GPL phiên bản 3 (xem GPL-3.0.txt).
App bỏ các tệp nhân chạy card đồ họa của Cycles, không sửa mã.
Trang chủ: https://www.blender.org
Mã nguồn: {lay('blender')}
Giấy phép của các phần khác nằm trong python/Lib/site-packages/bpy.
"""}
    for t, chu in ghi.items():
        os.makedirs(f'{dich}/{t}', exist_ok=True)
        with open(f'{dich}/{t}/GPL-3.0.txt', 'wb') as f: f.write(gpl)
        with open(f'{dich}/{t}/DOC_GIAY_PHEP.txt', 'wb') as f: f.write(chu.replace('\n', '\r\n').encode('utf-8-sig'))


def main(dich, tam):
    os.makedirs(tam, exist_ok=True); os.makedirs(dich, exist_ok=True)
    # Node LTS mới nhất, đối chiếu mã SHA-256 do nodejs.org công bố
    ds = json.load(urllib.request.urlopen('https://nodejs.org/dist/index.json', timeout=60))
    v = next(d['version'] for d in ds if d['lts'] and 'win-x64-zip' in d['files']); ten = f'node-{v}-win-x64.zip'
    z = tai(f'https://nodejs.org/dist/{v}/{ten}', os.path.join(tam, ten))
    tong = urllib.request.urlopen(f'https://nodejs.org/dist/{v}/SHASUMS256.txt', timeout=60).read().decode()
    assert hashlib.sha256(open(z, 'rb').read()).hexdigest() == next(l.split()[0] for l in tong.splitlines() if l.endswith(ten)), 'Node sai mã kiểm tra'
    os.makedirs(f'{dich}/node', exist_ok=True)
    with zipfile.ZipFile(z) as f:
        for n in ('node.exe', 'LICENSE'): open(f'{dich}/node/{n}', 'wb').write(f.read(f'{ten[:-4]}/{n}'))
    # Python nhúng + các gói
    z = tai(f'https://www.python.org/ftp/python/{PY}/python-{PY}-embed-amd64.zip', os.path.join(tam, f'py-{PY}.zip'))
    p = f'{dich}/python'; zipfile.ZipFile(z).extractall(p)
    open(f'{p}/python313._pth', 'w').write('python313.zip\n.\nLib/site-packages\nimport site\n')
    wh = os.path.join(tam, 'wheels')
    subprocess.run([sys.executable, '-m', 'pip', 'download', '-q', '--only-binary=:all:', '--platform', 'win_amd64', '--python-version', '3.13',
                    '--implementation', 'cp', '-d', wh, *GOI], check=True)      # pip tự đối chiếu mã băm của PyPI
    sp = f'{p}/Lib/site-packages'; shutil.rmtree(sp, ignore_errors=True); os.makedirs(sp)
    for w in sorted(os.listdir(wh)):
        with zipfile.ZipFile(os.path.join(wh, w)) as f:
            for n in f.namelist():
                q = n.split('/')
                if '.data' in q[0]:
                    if q[1] not in ('purelib', 'platlib'): continue
                    q = q[2:]
                if n.endswith('/') or not q: continue
                d = os.path.join(sp, *q); os.makedirs(os.path.dirname(d), exist_ok=True)
                with f.open(n) as a, open(d, 'wb') as b: shutil.copyfileobj(a, b)
    # Nhân GPU của Cycles: app chỉ dùng Cycles trên CPU (chung.py đặt device = 'CPU') và EEVEE trên card đồ họa.
    lib = f'{sp}/bpy/5.3/scripts/addons_core/cycles/lib'
    for n in os.listdir(lib):
        if n.startswith('kernel_'): os.remove(f'{lib}/{n}')
    # thư viện chạy của Microsoft phải nằm cạnh python.exe để mọi module tìm thấy
    w = next(x for x in os.listdir(wh) if x.lower().startswith('msvc_runtime'))
    with zipfile.ZipFile(os.path.join(wh, w)) as f:
        for n in f.namelist():
            if n.lower().endswith('.dll'): open(os.path.join(p, os.path.basename(n)), 'wb').write(f.read(n))
    for n in ('msvcp140.dll', 'msvcp140_2.dll', 'msvcp140_atomic_wait.dll', 'vcruntime140.dll'):
        assert os.path.exists(os.path.join(p, n)), 'thiếu ' + n
    # ffmpeg.exe đặt riêng để đưa vào PATH
    os.makedirs(f'{dich}/ffmpeg', exist_ok=True); b = f'{sp}/imageio_ffmpeg/binaries'
    exe = next(x for x in os.listdir(b) if x.endswith('.exe')); shutil.move(f'{b}/{exe}', f'{dich}/ffmpeg/ffmpeg.exe')
    ghi_giay_phep(dich, tam)
    gop_giong(f'{dich}/giong', tam, 'windows', p, ('vi', 'en'))
    json.dump({'node': v, 'python': PY, 'giong': 'piper 2023.11.14-2, '+MO_HINH[:-5]+', '+MO_HINH_ANH[:-5], 'goi': sorted(os.listdir(wh))}, open(f'{dich}/phien_ban.json', 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == '--ma_nguon':
        os.makedirs(sys.argv[3], exist_ok=True)
        ng = nguon_gpl(sys.argv[2])
        for n in os.listdir(sys.argv[3]):      # thư mục có thể lấy từ lượt trước: bỏ tệp của bản khác
            if n not in ng: os.remove(os.path.join(sys.argv[3], n))
        for n, u in ng.items():      # tệp đã có thì tai() bỏ qua
            for lan in range(6):      # máy chủ mã nguồn có lúc từ chối tạm thời
                try: print('Đã có', tai(u, os.path.join(sys.argv[3], n)), flush=True); break
                except OSError as e:
                    if lan == 5: raise
                    print(f'Chưa tải được {n}: {e}, thử lại', flush=True); time.sleep(30*(lan+1))
        sys.exit()
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(sys.argv[1], '..', 'tam'))
