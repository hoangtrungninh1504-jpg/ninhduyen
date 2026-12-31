"""Bộ giọng đọc tiếng Việt (Piper): tải về, đối chiếu SHA-256, xếp vào một thư mục. Chỉ cần Python, không cần gói nào.
Dùng: python tai_giong.py linux|windows <thư mục đích> [thư mục lưu tạm]
App gọi khi bấm Cài đặt ở bản nhẹ; gop_bo_chay.py gọi khi làm bản đầy đủ."""
import hashlib, io, json, os, shutil, sys, tarfile, urllib.request, zipfile


def tai(url, tep):
    if not os.path.exists(tep):
        with urllib.request.urlopen(url, timeout=120) as r, open(tep + '.dang_tai', 'wb') as f: shutil.copyfileobj(r, f)
        os.replace(tep + '.dang_tai', tep)
    return tep


# Bộ giọng đọc: mọi tệp tải về đều phải khớp SHA-256 ghi ở đây, nên trang nguồn có đổi thì gói cũng không đổi theo.
GH = 'https://raw.githubusercontent.com'
PIPER = 'https://github.com/rhasspy/piper/releases/download/2023.11.14-2/'
GIONG = 'https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/vi/vi_VN/vais1000/medium/'
MO_HINH = 'vi_VN-vais1000-medium.onnx'
ESPEAK = '0f65aa301e0d6bae5e172cc74197d32a6182200f'          # đúng bản espeak-ng đã dịch vào Piper 2023.11.14-2 (CMakeLists.txt của piper-phonemize)
GIONG_TAI = {
    'windows': (PIPER+'piper_windows_amd64.zip', 'f3c58906402b24f3a96d92145f58acba6d86c9b5db896d207f78dc80811efcea'),
    'linux': (PIPER+'piper_linux_x86_64.tar.gz', 'a50cb45f355b7af1f6d758c1b360717877ba0a398cc8cbe6d2a7a3a26e225992'),
    MO_HINH: (GIONG+MO_HINH, '0567643f67b8329a46b3f0b549befc58e1e7e21ef558677768068d23a41d8471'),
    MO_HINH+'.json': (GIONG+MO_HINH+'.json', '19240ab1eb13e5eb9c7dd00f9d1de5db08ff88d591c5008cbd24f1a25f51e13a'),
    'MODEL_CARD': (GIONG+'MODEL_CARD', '30ddb0c918c28fea1af865c7b2e0b23b77a938734e5db8e667dc50b3b80e9993')}
GIAY_PHEP = {
    'piper.txt': (f'{GH}/rhasspy/piper/2023.11.14-2/LICENSE.md', '4cd71dece7037f1d6d93cce7570c57ab75ea9ac566fd4990be2f3ab08d15b47f'),
    'piper-phonemize.txt': (f'{GH}/rhasspy/piper-phonemize/ba3cc06c5248215928821f1393b2b854a936991a/LICENSE.md', '13746d509d74e55ea2265fbef204bb7cdbf84a8315b0207e988326cb54387028'),
    'onnxruntime.txt': (f'{GH}/microsoft/onnxruntime/v1.14.1/LICENSE', '2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c'),
    'onnxruntime-ThirdPartyNotices.txt': (f'{GH}/microsoft/onnxruntime/v1.14.1/ThirdPartyNotices.txt', 'cc63920441c5681cfb1663caf1de1858349b517fc1bed9ca669a85bc526cd13e'),
    'espeak-ng-COPYING.txt': (f'{GH}/rhasspy/espeak-ng/{ESPEAK}/COPYING', '8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903'),
    'espeak-ng-COPYING.APACHE.txt': (f'{GH}/rhasspy/espeak-ng/{ESPEAK}/COPYING.APACHE', 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'),
    'espeak-ng-COPYING.BSD2.txt': (f'{GH}/rhasspy/espeak-ng/{ESPEAK}/COPYING.BSD2', 'a8b0c1c7d7af6c0415c068be8cf373799d1a42b0707b79dc4ccfcaf593cd902d'),
    'espeak-ng-COPYING.UCD.txt': (f'{GH}/rhasspy/espeak-ng/{ESPEAK}/COPYING.UCD', 'be029c50df83105a810e391778b6edcb522d6cb4b4e142332aca54437a499bf7'),
    'spdlog.txt': (f'{GH}/gabime/spdlog/v1.12.0/LICENSE', 'a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f'),
    'fmt.txt': (f'{GH}/fmtlib/fmt/10.0.0/LICENSE.rst', '07580f2a3b35709ce703d523f447b242f6dfec7582a8c0df102c7fa2849375f8'),
    'nlohmann-json.txt': (f'{GH}/nlohmann/json/v3.11.2/LICENSE.MIT', '86b998c792894ccb911a1cb7994f7a9652894e7a094c0b5e45be2f553f45cf14')}
# espeak-ng chỉ cần bảng âm, tiếng Việt, và tiếng Anh cho từ mượn; piper không cần phần tiếng Ả Rập (libtashkeel)
GIONG_GIU = {'espeak-ng-data/'+t for t in ('phontab', 'phondata', 'phonindex', 'intonations', 'vi_dict', 'en_dict', 'lang/aav/vi', 'lang/gmw/en', 'lang/gmw/en-US')}
GIONG_CHAY = {'windows': {'piper.exe': 'piper.exe', 'espeak-ng.dll': 'espeak-ng.dll', 'onnxruntime.dll': 'onnxruntime.dll', 'piper_phonemize.dll': 'piper_phonemize.dll'},
              'linux': {'piper': 'piper', 'libespeak-ng.so.1.52.0.1': 'libespeak-ng.so.1', 'libonnxruntime.so.1.14.1': 'libonnxruntime.so.1.14.1', 'libpiper_phonemize.so.1.2.0': 'libpiper_phonemize.so.1'}}
GHI_CONG = f"""BỘ GIỌNG ĐỌC: GHI CÔNG VÀ GIẤY PHÉP

Giọng đọc: vi_VN-vais1000-medium của dự án Piper voices, theo giấy phép CC BY 4.0
  https://huggingface.co/rhasspy/piper-voices
  https://creativecommons.org/licenses/by/4.0/
  Dữ liệu huấn luyện: "VAIS-1000: a Vietnamese speech synthesis corpus" (Truong Do), CC BY 4.0
    https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus
  Mô hình nền: "Hi-Fi Multi-Speaker English TTS Dataset" (Bakhturina, Lavrukhin, Ginsburg, Zhang, 2021), CC BY 4.0
    https://www.openslr.org/109/
  Đã thay đổi: bỏ năm mục không dùng trong {MO_HINH}.json để chạy được với Piper 2023.11.14-2;
  app đổi cao độ, âm sắc và tốc độ của tiếng đọc ra để làm giọng từng nhân vật.

Piper 2023.11.14-2, giấy phép MIT: https://github.com/rhasspy/piper
piper-phonemize, giấy phép MIT: https://github.com/rhasspy/piper-phonemize
ONNX Runtime 1.14.1 của Microsoft, giấy phép MIT: https://github.com/microsoft/onnxruntime
spdlog, fmt, nlohmann/json, giấy phép MIT, nằm trong Piper

espeak-ng, giấy phép GNU GPL phiên bản 3 hoặc mới hơn (xem espeak-ng-COPYING.txt), không sửa đổi.
  Mã nguồn đầy đủ của đúng bản này:
  https://github.com/rhasspy/espeak-ng/archive/{ESPEAK}.zip
  App gọi Piper và espeak-ng như một chương trình riêng. Bạn được phép thay chúng bằng bản tự dịch từ mã nguồn trên.
"""


def tai_dung(url, ma, tep):
    """Tải một tệp và bắt buộc đúng SHA-256; tệp lưu tạm bị hỏng thì tải lại một lần."""
    for lan in range(2):
        tai(url, tep)
        with open(tep, 'rb') as f: d = f.read()
        if hashlib.sha256(d).hexdigest() == ma: return d
        os.remove(tep)
    raise SystemExit(f'Sai mã kiểm tra SHA-256: {url}')


def gop_giong(dich, tam, he='windows', dll=None):
    """Bộ giọng đọc vào dich. dll: thư mục có thư viện chạy của Microsoft, để piper.exe mở được trên máy chưa cài gì."""
    kho = os.path.join(tam, 'giong'); os.makedirs(kho, exist_ok=True); shutil.rmtree(dich, ignore_errors=True); os.makedirs(f'{dich}/giay_phep')
    lay = lambda t: tai_dung(*GIONG_TAI[t], os.path.join(kho, os.path.basename(GIONG_TAI[t][0])))
    def ghi(ten, d):
        p = os.path.join(dich, *ten.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(d)
    goi = io.BytesIO(lay(he)); chay = GIONG_CHAY[he]; can = GIONG_GIU | set(chay)
    if he == 'windows': z = zipfile.ZipFile(goi); co = {n.removeprefix('piper/'): z.read(n) for n in z.namelist() if n.removeprefix('piper/') in can}
    else: z = tarfile.open(fileobj=goi); co = {m.name.removeprefix('piper/'): z.extractfile(m).read() for m in z.getmembers() if m.isfile() and m.name.removeprefix('piper/') in can}
    assert set(co) == can, f'gói Piper thiếu {can-set(co)}'
    for n, d in co.items(): ghi(chay.get(n, n), d)
    ghi(MO_HINH, lay(MO_HINH)); ghi('MODEL_CARD', lay('MODEL_CARD'))
    # Bản Piper này chỉ nhận ký hiệu một chữ. Năm ký hiệu đôi (aɪ, aʊ...) không có trong tiếng Việt, để lại thì Piper không mở được giọng.
    c = json.loads(lay(MO_HINH+'.json')); c['phoneme_id_map'] = {k: v for k, v in c['phoneme_id_map'].items() if len(k) == 1}
    ghi(MO_HINH+'.json', json.dumps(c, ensure_ascii=False, indent=1).encode('utf-8'))
    for n, (url, ma) in GIAY_PHEP.items(): ghi('giay_phep/'+n, tai_dung(url, ma, os.path.join(kho, 'gp_'+n)))
    ghi('giay_phep/DOC_GIAY_PHEP.txt', (GHI_CONG.replace('\n', '\r\n') if he == 'windows' else GHI_CONG).encode('utf-8-sig' if he == 'windows' else 'utf-8'))
    if he == 'linux': os.chmod(f'{dich}/piper', 0o755)
    elif dll:
        for n in ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'): shutil.copyfile(os.path.join(dll, n), os.path.join(dich, n))
    else: print('Lưu ý: chưa kèm msvcp140.dll, vcruntime140.dll, vcruntime140_1.dll cạnh piper.exe')
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'nguon', 'giong_can.json'), encoding='utf-8') as f: c = json.load(f)
    thieu = [t for t in c['chung']+c[he] if not os.path.isfile(os.path.join(dich, *t.split('/')))]
    if thieu: raise SystemExit(f'Bộ giọng thiếu tệp: {", ".join(thieu)}')


if __name__ == '__main__':
    he, dich = sys.argv[1:3]; tam = sys.argv[3] if len(sys.argv) > 3 else dich.rstrip('/\\')+'.tai'
    # Làm xong hẳn ở chỗ tạm rồi mới đổi tên, để tải dở không thành bộ giọng cụt.
    gop_giong(dich+'.dang', tam, he); shutil.rmtree(dich, ignore_errors=True); os.replace(dich+'.dang', dich)
    if len(sys.argv) <= 3: shutil.rmtree(tam, ignore_errors=True)
