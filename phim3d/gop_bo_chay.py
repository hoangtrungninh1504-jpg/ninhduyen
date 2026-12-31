"""Tạo thư mục bo_chay/ cho Windows 64-bit: Python, Node, bộ dựng hình Blender (bpy), ffmpeg.
Dùng: python3.13 gop_bo_chay.py <thư mục đích> [thư mục lưu tạm]   (chạy được trên Linux/macOS/Windows)"""
import hashlib, io, json, os, shutil, subprocess, sys, urllib.request, zipfile

PY, GOI = '3.13.9', ['bpy==5.3.1', 'numpy', 'scipy', 'scikit-image', 'pillow', 'imageio-ffmpeg', 'msvc-runtime']


def tai(url, tep):
    if not os.path.exists(tep):
        with urllib.request.urlopen(url, timeout=120) as r, open(tep + '.dang_tai', 'wb') as f: shutil.copyfileobj(r, f)
        os.replace(tep + '.dang_tai', tep)
    return tep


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
    json.dump({'node': v, 'python': PY, 'goi': sorted(os.listdir(wh))}, open(f'{dich}/phien_ban.json', 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(sys.argv[1], '..', 'tam'))
