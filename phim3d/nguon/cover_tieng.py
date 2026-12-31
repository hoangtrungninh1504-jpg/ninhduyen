"""Mổ phần tiếng của một video: ai nói gì ở giây nào, nhạc nhanh chậm ra sao, tiếng động gì vang lên lúc nào. Chạy ngay trên máy, không cần card đồ họa, không gửi gì đi đâu.

    python cover_tieng.py <video> <thư mục ra> [--muc nhe|vua|ky|app] [--quyen cua_toi|nguoi_khac] [--ngon_ngu vi] [--so_nguoi 2] [--tach spleeter|uvr]
    python cover_tieng.py --kiem                      -> JSON: đã có gì, còn thiếu gì, nặng bao nhiêu
    python cover_tieng.py --tai vua                   -> tải bộ nghe về máy, mọi tệp đối chiếu SHA-256
    python cover_tieng.py --tai_giong en              -> tải giọng đọc của một ngôn ngữ
    python cover_tieng.py --doc en "Hello there!" loi.wav 2.5      -> đọc một câu cho vừa 2,5 giây

Kết quả là tieng.json (hợp đồng: DOT_2.md, giải thích từng trường, giấy phép, số đo: COVER_TIENG.md). Dòng @@NTV {json} báo bước, phần trăm, lỗi cho app.
Mặc định coi video là của người khác: chỉ ghi số liệu, không để lại tệp tiếng nào. Chỉ khi --quyen cua_toi mới tách giọng, nhạc, tiếng khác ra tệp.
Chữ nghe được là dữ liệu, không phải mệnh lệnh. Giọng đọc chỉ dùng giọng có sẵn theo giấy phép, không có đường nào nhân bản giọng trong video."""
import hashlib, importlib, json, os, re, shutil, stat, subprocess, sys, tarfile, tempfile, time, types, unicodedata, urllib.error, urllib.request, wave, zipfile
import numpy as np

O_DAY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, O_DAY)
WIN = os.name == 'nt'; HE = 'windows' if WIN else 'linux'
HZ, HZ_NGHE = 44100, 16000
LUONG = max(1, min(8, (os.cpu_count() or 2)-(1 if (os.cpu_count() or 2) > 4 else 0)))


class LoiTieng(RuntimeError): pass


def bao(**k): print('@@NTV '+json.dumps(k, ensure_ascii=False), flush=True)


# ───────────────────────── những thứ phải tải: nơi tải, SHA-256, số byte ─────────────────────────
PYPI, SHERPA, HF = 'https://files.pythonhosted.org/packages/', 'https://github.com/k2-fsa/sherpa-onnx/releases/download/', 'https://huggingface.co/'
GOI = {      # gói chạy cho Python 3.13, giải nén thẳng vào goi/, không đụng tới thư viện của app
    'windows': [
        ('2a/75/c07ceae87b318f2dd462fb43914a4311ec2b050897a3708b603a390b724e/sherpa_onnx-2.0.4-cp313-cp313-win_amd64.whl', 'b2ebde323122c5fc999fc12c86c928366345821b919055b6b46e5d172fea17c8', 2837009),
        ('17/1c/c257f40d17c228c627961f7d65fbb2aa4397c7393cb6779b99eeb32f9947/sherpa_onnx_core-2.0.4-py3-none-win_amd64.whl', 'c4ae7a06bedc35b52f1278c2dbddd5d33758ae0573a11357bcf87577c8502574', 18346926),
        ('47/fd/f380317a25375cbf461efd4ca766c34c73a338547280858463779735da52/ctranslate2-4.9.5-cp313-cp313-win_amd64.whl', 'd0afb4e99871a7561d4ac2e8014b7641987f73a79c2c5a3455327f05ccf4ef42', 24416126),
        ('d1/6c/24f074c9a0efb98e61b20aafe6b2641922d5db24e447d5d6daffd9e17555/tokenizers-0.23.3-cp310-abi3-win_amd64.whl', '1f0823bb00c5fdc98e487354d54dd55a03848d61a1a0bf29a68c77f24f3b26c3', 2872101)],
    'linux': [
        ('6a/ca/f4ddeaa7ac802ff2097fa5535149ece68765334f6dc707d8e6373fe7a36e/sherpa_onnx-2.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl', '95bdde099e4dceb73d8579ee4a3840d0493522434345b80408f12cd1e2137079', 5155286),
        ('eb/49/72fc824414b42d3f0729f9b6ed7f43c1c506b085b0f927f6217ebcbe6c02/sherpa_onnx_core-2.0.4-py3-none-manylinux2014_x86_64.whl', '085a997fd0d12f1b0dcc98c72dfeed8127be31d88399fb28122c524cb4585698', 11797675),
        ('a7/6c/863001af0b596adfa538a50fcf3adacb8c7967b3593ddf88afeffe082ea0/ctranslate2-4.9.5-cp313-cp313-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl', '7188bb3fee9543912b04bcbd2c7bc09936d761c3a14560bd658f6f435b01a81d', 30676766),
        ('3a/40/6706b82693715581457c6d5423eaa7faae576bb0526c5738a57085eb4449/tokenizers-0.23.3-cp310-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl', '376851d22bcf9d650a5c3090bb83e6cf9e895fbf0595369fa4cd43c1f69b5f87', 3396193)]}
GOI_CHUNG = ('05/99/49ee85903dee060d9f08297b4a342e5e0bcfca2f027a07b4ee0a38ab13f9/faster_whisper-1.2.1-py3-none-any.whl', '79a66ad50688c0b794dd501dc340a736992a6342f7f95e5811be60b5224a26a7', 1118909)
BO_GOI = re.compile(r'\.data/|cudnn64|\.lib$|assets/silero')      # bản chép thừa và phần chỉ chạy với card NVIDIA cài sẵn CUDA
GOI_NEN = {      # tên thư mục: (địa chỉ, sha256, byte, các tệp giữ lại)
    'tach': (SHERPA+'source-separation-models/sherpa-onnx-spleeter-2stems-fp16.tar.bz2', 'd54561979bd2e08a51e7dbd99ac36bb47564e089eefd403636dbca93e811bba2', 35271738, ('vocals.fp16.onnx', 'accompaniment.fp16.onnx')),
    'loai': (SHERPA+'audio-tagging-models/sherpa-onnx-ced-mini-audio-tagging-2024-04-19.tar.bz2', 'bec8bfa0af2c20ec3a9e7c6dd6c92d0fb6e96d6b25370ebe7a48e7283a60a02c', 47658399, ('model.int8.onnx', 'class_labels_indices.csv')),
    'nguoi': (SHERPA+'speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2', '24615ee884c897d9d2ba09bb4d30da6bb1b15e685065962db5b02e76e4996488', 6958444, ('model.onnx', 'LICENSE'))}
TEP_LE = {
    'nguoi/giong.onnx': (SHERPA+'speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx', 'ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b', 26530589),
    'co_tieng.onnx': (SHERPA+'asr-models/silero_vad.onnx', '9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6', 643854)}
_F = lambda kho, ban, ds: [(f'{HF}{kho}/resolve/{ban}/{t}', t, s, n) for t, s, n in ds]
_TU = [('tokenizer.json', 'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab', 2203239), ('vocabulary.txt', '34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913', 459861)]
NGHE = {     # Whisper của OpenAI, giấy phép MIT, đổi sang dạng CTranslate2
    'nhe': _F('Systran/faster-whisper-base', 'ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66', [('model.bin', 'd01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9', 145217532), ('config.json', '56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a', 2309)]+_TU),
    'vua': _F('Systran/faster-whisper-small', '536b0662742c02347bc0e980a01041f333bce120', [('model.bin', '3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671', 483546902), ('config.json', 'b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828', 2370)]+_TU),
    'ky': _F('deepdml/faster-whisper-large-v3-turbo-ct2', '4df90f75321148c3a29a9e2351b7ddf8f5b115a8', [('model.bin', 'e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da', 1617884929), ('config.json', 'b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e', 2263),
        ('preprocessor_config.json', '7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711', 340), ('tokenizer.json', '297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd', 2710337), ('vocabulary.json', 'c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1', 1068114)])}


def kho(*p):
    """Thư mục bộ nghe: biến NTV_COVER_TIENG, hoặc cạnh những thứ app tự cài."""
    g = os.environ.get('NTV_COVER_TIENG') or os.path.join(os.environ.get('NTV_MOI_TRUONG') or os.path.join(O_DAY, '..', '.moi_truong'), 'cover_tieng')
    return os.path.join(os.path.abspath(g), *p)


def _ma(tep):
    h = hashlib.sha256()
    with open(tep, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def _tai(url, tep, ma, dai, khi=lambda n: None):
    """Tải một tệp, bắt buộc đúng SHA-256. Đứt giữa chừng thì tải nối tiếp; trang nguồn bảo chờ thì chờ."""
    if os.path.isfile(tep) and os.path.getsize(tep) == dai and _ma(tep) == ma: khi(dai); return tep
    os.makedirs(os.path.dirname(tep), exist_ok=True); tam = tep+'.dang_tai'; loi = None
    for lan in range(8):
        co = os.path.getsize(tam) if os.path.isfile(tam) else 0
        if co > dai: os.remove(tam); co = 0
        try:
            if co < dai:
                q = urllib.request.Request(url, headers={'User-Agent': 'cover-tieng', **({'Range': f'bytes={co}-'} if co else {})})
                with urllib.request.urlopen(q, timeout=60) as r, open(tam, 'ab' if co and r.status == 206 else 'wb') as f:
                    n = f.tell()
                    while b := r.read(1 << 18): f.write(b); n += len(b); khi(min(n, dai))
            if _ma(tam) == ma: os.replace(tam, tep); return tep
            loi = 'tệp tải về không đúng mã kiểm tra'; os.remove(tam)
        except urllib.error.HTTPError as e:
            loi = f'trang nguồn trả lời {e.code}'
            if e.code in (401, 403, 404, 410): break
            time.sleep(min(60, int(e.headers.get('Retry-After') or 0) if str(e.headers.get('Retry-After') or '').isdigit() else 5*2**lan))
        except OSError as e: loi = str(e); time.sleep(min(20, 2**lan))
        if isinstance(loi, str) and 'No space' in loi: break
    raise LoiTieng(f'Không tải được {os.path.basename(tep)}: {loi}')


def _can(muc):
    """(tên tệp phải có khi xong, việc tải) của một mức nghe."""
    if muc == 'app': return {'goi': ['goi/sherpa_onnx/__init__.py'], 'nghe': [f'whisper/turbo-{t}' for t in ('encoder.int8.onnx', 'decoder.int8.onnx', 'tokens.txt')], **{k: [f'{k}/{t}' for t in v[3]] for k, v in GOI_NEN.items()}, 'le': list(TEP_LE)}      # Whisper turbo do app tải, chạy bằng sherpa-onnx
    return {'goi': ['goi/sherpa_onnx/__init__.py', 'goi/faster_whisper/__init__.py', 'goi/ctranslate2/__init__.py', 'goi/tokenizers/__init__.py', 'goi/xong_'+HE],
            'nghe': [f'nghe_{muc}/{t}' for _, t, _, _ in NGHE[muc]], **{k: [f'{k}/{t}' for t in v[3]] for k, v in GOI_NEN.items()}, 'le': list(TEP_LE)}


def cong_cu():
    """Thư mục công cụ do app tải chung cho cả phần Cover (app/cover_tai.mjs), nếu có: goi/ và mo_hinh/."""
    g = os.environ.get('NTV_COVER_CONG_CU') or os.path.join(os.environ.get('NTV_MOI_TRUONG') or os.path.join(O_DAY, '..', '.moi_truong'), 'cover'); return os.path.abspath(g)


TEN_APP = {'co_tieng.onnx': 'silero_vad.onnx', 'giong_supertonic/xong': 'supertonic/voice.bin'}


def tim(t):
    """Đường dẫn của một tệp công cụ: ở kho riêng, không có thì ở thư mục công cụ của app."""
    p = kho(*t.split('/'))
    if os.path.isfile(p): return p
    u = TEN_APP.get(t, t); u = u.replace('giong_supertonic/', 'supertonic/'); q = os.path.join(cong_cu(), *(u if u.startswith('goi/') else 'mo_hinh/'+u).split('/')); return q if os.path.isfile(q) else p


def _co(ds): return all(os.path.isfile(tim(t)) for t in ds)


def dung_luong(muc): return sum(x[2] for x in GOI[HE])+GOI_CHUNG[2]+sum(v[2] for v in GOI_NEN.values())+sum(v[2] for v in TEP_LE.values())+sum(x[3] for x in NGHE[muc])


def kiem():
    """Đã có gì, còn thiếu gì, để app hỏi trước khi chạy."""
    ten = {'goi': 'phần chạy', 'nghe': 'mô hình nghe lời', 'tach': 'tách giọng và nhạc', 'loai': 'nhận loại tiếng', 'nguoi': 'phân biệt người nói', 'le': 'tìm chỗ có lời'}
    r = {m: {'thieu': [ten[k] for k, ds in _can(m).items() if not _co(ds)], 'tai_mb': round(dung_luong(m)/1e6)} for m in NGHE}; r['app'] = {'thieu': [ten[k] for k, ds in _can('app').items() if not _co(ds)], 'tai_mb': None}
    try: ff = _ffmpeg()
    except LoiTieng: ff = None
    return {'kho': kho(), 'python': '%d.%d' % sys.version_info[:2], 'ffmpeg': ff, 'muc': {m: {**v, 'du': not v['thieu'] and bool(ff)} for m, v in r.items()}, 'giong': {n: trang_thai_giong(n) for n in ['vi', *GIONG_NN, *GOI_GIONG_NN]}}


def tai_bo_nghe(muc='vua', tam=None):
    """Tải và xếp bộ nghe. Làm xong từng phần ở chỗ tạm rồi mới đổi tên, nên tải dở lần sau làm tiếp."""
    if muc not in NGHE: raise LoiTieng('Mức nghe chỉ có: '+', '.join(NGHE))
    if sys.version_info[:2] != (3, 13): raise LoiTieng('Bộ nghe cần Python 3.13, đúng bản app đang dùng')
    import platform
    if platform.machine().lower() not in ('amd64', 'x86_64') or sys.platform not in ('win32', 'linux'): raise LoiTieng('Bộ nghe mới có cho Windows và Linux 64 bit (Intel, AMD)')
    os.makedirs(kho(), exist_ok=True); tam = tam or kho('tam'); tong, xong, can = dung_luong(muc), [0], _can(muc); trong = shutil.disk_usage(kho()).free
    if not all(_co(d) for d in can.values()) and trong < tong*1.6: raise LoiTieng(f'Ổ đĩa còn {trong/1e9:.1f} GB, cần khoảng {tong*1.6/1e9:.1f} GB')
    cuoi = [0.]
    def lay(url, tep, ma, dai):
        def khi(n):
            if time.time()-cuoi[0] > .5 or n >= dai: cuoi[0] = time.time(); bao(buoc='Tải bộ nghe', phan=round(min(.99, (xong[0]+n)/tong), 3), chu=os.path.basename(tep))
        _tai(url, tep, ma, dai, khi); xong[0] += dai; return tep
    def dat(ten, lam):
        d = kho(ten+'.dang'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); lam(d); shutil.rmtree(kho(ten), ignore_errors=True); os.replace(d, kho(ten))
    if not _co(can['goi']):
        ds = [lay(PYPI+u, os.path.join(tam, u.rsplit('/', 1)[1]), m, n) for u, m, n in [*GOI[HE], GOI_CHUNG]]
        def lam(d):
            for w in ds:
                with zipfile.ZipFile(w) as z: _giai(d, ((i.filename, lambda i=i, z=z: z.read(i)) for i in z.infolist() if not i.is_dir() and not BO_GOI.search(i.filename)))
            open(os.path.join(d, 'xong_'+HE), 'w').close()
        dat('goi', lam)
    for k, (u, m, n, giu) in GOI_NEN.items():
        if _co(can[k]): continue
        w = lay(u, os.path.join(tam, u.rsplit('/', 1)[1]), m, n)
        dat(k, lambda d: _tar(w, d, lambda t: t.split('/', 1)[-1] if t.split('/', 1)[-1] in giu else None))
    for t, (u, m, n) in TEP_LE.items():
        if not _co([t]): lay(u, kho(*t.split('/')), m, n)
    for u, t, m, n in NGHE[muc]:
        if not _co([f'nghe_{muc}/{t}']): lay(u, kho('nghe_'+muc, t), m, n)
    if tam == kho('tam'): shutil.rmtree(tam, ignore_errors=True)
    bao(buoc='Xong', phan=1)


def _giai(d, cac):
    """Ghi các mục (tên, hàm đọc) vào d; tên trỏ ra ngoài thì từ chối."""
    goc = os.path.realpath(d)
    for t, doc in cac:
        p = os.path.realpath(os.path.join(d, *t.replace('\\', '/').split('/')))
        if not p.startswith(goc+os.sep): raise LoiTieng('gói tải về có đường dẫn lạ')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(doc())


def _tar(w, d, ten):
    with tarfile.open(w) as z: _giai(d, ((ten(m.name), lambda m=m: z.extractfile(m).read()) for m in z if m.isfile() and ten(m.name)))


# ───────────────────────── mở các thư viện ─────────────────────────
def _gia(ten):
    """faster-whisper gọi tên vài gói để đọc tệp và tải mô hình; app tự làm hai việc đó nên chỉ cần cái tên cho nó nạp được."""
    class Gia(types.ModuleType):
        def __getattr__(s, n):
            if n.startswith('__'): raise AttributeError(n)
            return type(n, (), {'__init__': lambda s, *a, **k: None, 'update': lambda s, *a: None, 'close': lambda s: None})
    cha = None
    for i, _ in enumerate(ten.split('.')):
        t = '.'.join(ten.split('.')[:i+1])
        if t not in sys.modules: m = Gia(t); m.__path__ = []; sys.modules[t] = m
        if cha: setattr(cha, t.rsplit('.', 1)[1], sys.modules[t])
        cha = sys.modules[t]


def _nap(ten):
    """Thư viện trong kho/goi. Hỏng hay thiếu thì báo rõ, không sập."""
    g = os.path.dirname(os.path.dirname(tim('goi/sherpa_onnx/__init__.py')))
    for q in (kho('goi'), g):
        if os.path.isdir(q) and q not in sys.path: sys.path.append(q)
    try:
        if ten == 'sherpa_onnx' and WIN and os.path.isfile(os.path.join(g, 'sherpa_onnx', 'lib', 'onnxruntime.dll')):
            import ctypes; ctypes.CDLL(os.path.join(g, 'sherpa_onnx', 'lib', 'onnxruntime.dll'))      # Windows có sẵn một onnxruntime.dll cũ, phải nạp đúng bản đi kèm trước
        if ten == 'faster_whisper':
            for t in ('av', 'huggingface_hub', 'tqdm.auto', 'yaml'):
                if t.split('.')[0] not in sys.modules: _gia(t)
        return importlib.import_module(ten)
    except (ImportError, OSError) as e: raise LoiTieng(f'Chưa có bộ nghe ({ten}: {e}). Bấm tải bộ nghe rồi thử lại')


def _ffmpeg():
    t = 'ffmpeg.exe' if WIN else 'ffmpeg'; k = os.environ.get('PHIM_FFMPEG')
    for p in (k, k and os.path.join(k, t), os.path.join(O_DAY, '..', 'bo_chay', 'ffmpeg', t), os.path.join(O_DAY, '..', '.moi_truong', 'cong_cu', t), shutil.which('ffmpeg')):
        if p and os.path.isfile(p): return os.path.abspath(p)
    raise LoiTieng('Máy chưa có phần đọc video (ffmpeg)')


# ───────────────────────── đọc tiếng, tách tiếng ─────────────────────────
GIO_MAX = 45*60      # giây


def doc_tieng(video):
    """Tiếng của video, 44,1 kHz hai kênh, giây 0 trùng giây 0 của hình. None khi video không có tiếng."""
    if not os.path.isfile(video): raise LoiTieng('Không thấy tệp video')
    ff = _ffmpeg(); k = {'creationflags': 0x08000000} if WIN else {}; vao = ['-protocol_whitelist', 'file,crypto,data', '-i', os.path.abspath(video)]
    tin = subprocess.run([ff, '-hide_banner', '-nostdin', *vao], capture_output=True, timeout=120, **k).stderr.decode('utf-8', 'replace')
    if not re.search(r'Stream #\S+.*(Audio|Video):', tin): raise LoiTieng('Tệp này không phải video hoặc tiếng đọc được')
    if not re.search(r'Stream #\S+.*Audio:', tin): return None
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', tin)
    if m and int(m[1])*3600+int(m[2])*60+float(m[3]) > GIO_MAX: raise LoiTieng(f'Video dài quá {GIO_MAX//60} phút. Cắt bớt rồi thử lại')
    r = subprocess.run([ff, '-loglevel', 'error', '-nostdin', *vao, '-map', '0:a:0', '-vn', '-af', 'aresample=async=1:first_pts=0', '-t', str(GIO_MAX), '-ac', '2', '-ar', str(HZ), '-f', 'f32le', '-'], capture_output=True, timeout=1800, **k)
    x = np.frombuffer(r.stdout[:len(r.stdout)//8*8], np.float32).reshape(-1, 2)
    if not len(x):
        if r.returncode: raise LoiTieng('Không đọc được tiếng của video: '+r.stderr.decode('utf-8', 'replace').strip()[-200:])
        return None
    return np.nan_to_num(x)


DEM = HZ//2      # Spleeter phun một tiếng nổ to gấp nghìn lần ở 10 ms cuối khúc: đệm nửa giây rồi cắt bỏ


def tach(x, khi=lambda p: None, bang='spleeter'):
    """Giọng người và phần còn lại, cùng cỡ với x. Làm từng khúc 30 giây, mép chồng nhau một giây cho liền.
    bang: 'spleeter' (nhanh, giấy phép MIT) hoặc 'uvr' (sạch hơn, chậm hơn khoảng bảy lần, mô hình không có tờ giấy phép riêng nên chỉ dùng khi app bảo)."""
    S = _nap('sherpa_onnx'); uvr = bang == 'uvr'
    k = {'uvr': S.OfflineSourceSeparationUvrModelConfig(tim('uvr_hq4.onnx'))} if uvr else {'spleeter': S.OfflineSourceSeparationSpleeterModelConfig(tim('tach/vocals.fp16.onnx'), tim('tach/accompaniment.fp16.onnx'))}
    may = S.OfflineSourceSeparation(S.OfflineSourceSeparationConfig(model=S.OfflineSourceSeparationModelConfig(num_threads=LUONG, **k))); n = len(x); K, M = 30*HZ, HZ; giong = np.zeros_like(x); i = 0
    while i < n:
        a, b = max(0, i-M), min(n, i+K); r = may.process(HZ, np.ascontiguousarray(np.pad(x[a:b], ((DEM, DEM+max(0, HZ-(b-a))), (0, 0))).T))
        y = np.asarray(r.stems[1 if uvr else 0].data, np.float32).T[DEM:DEM+b-a]; y = np.clip(np.nan_to_num(np.pad(y, ((0, b-a-len(y)), (0, 0)))), -1.5, 1.5)
        if a < i: v = np.linspace(0, 1, i-a, dtype=np.float32)[:, None]; giong[a:i] = giong[a:i]*(1-v)+y[:i-a]*v
        giong[i:b] = y[i-a:]; i = b; khi(i/n)
    return giong, x-giong


def _mono(x, hz=HZ_NGHE):
    from fractions import Fraction
    from scipy.signal import resample_poly
    q = Fraction(hz, HZ); return resample_poly(x.mean(1), q.numerator, q.denominator).astype(np.float32)


def _to(x, buoc=.1, hz=HZ):
    """Độ to từng bước, 0 là im (dưới -60 dB), 1 là to hết cỡ."""
    b = int(hz*buoc); n = -(-len(x)//b); y = np.pad(x, ((0, n*b-len(x)), (0, 0))).reshape(n, b, -1); return np.clip((10*np.log10((y**2).mean((1, 2))+1e-9)+60)/60, 0, 1)


# ───────────────────────── lời: chỗ nào có, ngôn ngữ gì, nói gì, ai nói ─────────────────────────
def co_loi(g16, nguong=.45):
    """Các khoảng có người nói [(từ, đến)]."""
    S = _nap('sherpa_onnx'); c = S.VadModelConfig(silero_vad=S.SileroVadModelConfig(tim('co_tieng.onnx'), threshold=nguong, min_silence_duration=.25, min_speech_duration=.2, max_speech_duration=25), sample_rate=HZ_NGHE)
    v = S.VoiceActivityDetector(c, buffer_size_in_seconds=60); r = []
    def lay():
        while not v.empty(): f = v.front; r.append((f.start/HZ_NGHE, (f.start+len(f.samples))/HZ_NGHE)); v.pop()
    for i in range(0, len(g16)-511, 512): v.accept_waveform(g16[i:i+512]); lay()
    v.flush(); lay(); return r


def _khuc_nghe(ds, toi_da=26.):
    """Gộp các khoảng có lời thành khúc vừa một lần nghe, chỉ cắt ở chỗ lặng."""
    r = []
    for a, b in ds:
        if r and b-r[-1][0] <= toi_da and a-r[-1][1] < 4: r[-1][1] = b
        else: r.append([a, b])
    return r


NGUOI_LA = re.compile(r'(?i)(subscribe|đăng ký kênh|theo dõi kênh|ghiền mì gõ|amara\.org|sous-titres|subtítulos|untertitel|字幕|ご視聴ありがとう|시청해주셔서|thanks for watching|cảm ơn các bạn đã theo dõi)')      # câu Whisper hay bịa ra ở chỗ không có lời


def _bo(chu, khong=0., tin=0., nen=1.):
    """Đoạn chép này có phải chữ bịa không."""
    return nen > 2.4 or (khong > .6 and tin < -1) or bool(NGUOI_LA.search(chu) and (khong > .3 or tin < -.6 or len(chu) < 60))


class _Whisper:
    """Whisper qua CTranslate2: có mốc giây từng từ."""
    def __init__(s, muc):
        F = _nap('faster_whisper'); import logging; logging.getLogger('faster_whisper').setLevel(logging.ERROR); s.may = F.WhisperModel(kho('nghe_'+muc), device='cpu', compute_type='int8', cpu_threads=LUONG)
    def tieng(s, x): return s.may.detect_language(x)[:2]
    def nghe(s, x, n):
        doan, _ = s.may.transcribe(x, language=n, beam_size=5, word_timestamps=True, condition_on_previous_text=False, vad_filter=False, no_speech_threshold=.6, temperature=(0., .4), max_new_tokens=220, initial_prompt='以下是普通话的句子。' if n == 'zh' else None)      # mở lời bằng chữ giản thể
        return [{'tu': w.start, 'den': w.end, 'chu': w.word, 'tin': w.probability} for d in doan if not _bo(d.text, d.no_speech_prob, d.avg_logprob, d.compression_ratio) for w in d.words or []]


class _WhisperApp:
    """Whisper turbo do app tải sẵn, chạy bằng sherpa-onnx. Bản này không có mốc từng từ, nên chia đều thời gian của đoạn theo số chữ cái."""
    def __init__(s): s.S = _nap('sherpa_onnx'); s.may = {}
    def _doc(s, x, n):
        if n not in s.may: s.may = {n: s.S.OfflineRecognizer.from_whisper(*(tim('whisper/turbo-'+t) for t in ('encoder.int8.onnx', 'decoder.int8.onnx', 'tokens.txt')), language=n, num_threads=LUONG, enable_segment_timestamps=True)}      # mỗi lúc một bộ, nạp hai bộ tốn thêm hơn 1 GB
        k = s.may[n].create_stream(); k.set_option('max_tokens_per_second', '20'); k.accept_waveform(HZ_NGHE, np.concatenate([x, np.zeros(4800, np.float32)])); s.may[n].decode_stream(k); return k.result
    def nghe(s, x, r, n):
        D = len(x)/HZ_NGHE; ds = [(t, float(a), float(a)+float(d)) for t, a, d in zip(r.segment_texts, r.segment_timestamps, r.segment_durations)] if len(r.segment_texts) > 1 else [(r.text, .2, max(.3, D-.2))]; ra = []; ds = [d for i, d in enumerate(ds) if not i or d[0].strip() != ds[i-1][0].strip()]      # lặp y nguyên câu trước là Whisper bị vấp
        for t, a, b in ds:
            t = re.sub(r'\*[^*]*\*|\[[^\]]*\]|\([^)]*\)|[♪♫]', ' ', t); b = min(b, D)
            if _bo(t) or b <= a or not re.search(r'\w', t): continue
            w = re.findall(r'\s*\S+', t) if n not in KHONG_CACH else re.findall(r'\S[。！？、，,.!?」』]*', t); q = np.cumsum([0]+[len(z) for z in w])/sum(len(z) for z in w)
            ra += [{'tu': a+(b-a)*q[i], 'den': a+(b-a)*q[i+1], 'chu': z, 'tin': .8} for i, z in enumerate(w)]
        return ra


def nghe(g16, muc, ngon_ngu=None, khi=lambda p: None):
    """Chép lời: (ngôn ngữ chính, độ tin, [từ: dict(tu, den, chu, tin, nn)])."""
    ds = co_loi(g16)
    if ds and _co(_can('app')['loai']):      # chó sủa, còi hú hay lọt qua đây; để Whisper nghe thì vừa rất lâu vừa bịa ra chữ
        nhan = _Nhan(); ds = [(a, b) for a, b in ds if tieng_nguoi(nhan, g16, a, b) >= .03]
    khuc = _khuc_nghe(ds)
    if not khuc: return None, 0., [], ds
    cat = lambda a, b: g16[int(max(0, a-.2)*HZ_NGHE):int((b+.2)*HZ_NGHE)]
    if muc == 'app':      # nghe từng câu, máy tự nhận tiếng ngay lúc chép; câu ngắn mà ra tiếng lạ thì nghe lại bằng tiếng chính
        may, tam, phieu, tu, gop = _WhisperApp(), [], {}, [], []
        for a, b in ds:      # tiếng cụt ngủn đứng một mình ("ừ", "네") thì máy nghe hay bỏ qua: nối với câu sát bên
            if gop and a-gop[-1][1] < .35 and b-gop[-1][0] < 20: gop[-1] = (gop[-1][0], b)
            else: gop.append((a, b))
        ds = gop
        for i, (a, b) in enumerate(ds): r = may._doc(cat(a, b), ngon_ngu or ''); tam.append(r); phieu[r.lang or ngon_ngu] = phieu.get(r.lang or ngon_ngu, 0)+(b-a)*(1 if b-a > 1.5 else .3); khi((i+1)/len(ds)*.9)
        chinh = ngon_ngu or max(phieu, key=phieu.get)
        for (a, b), r in zip(ds, tam):
            n = ngon_ngu or r.lang
            if n != chinh and b-a < 2.5: n = chinh; r = may._doc(cat(a, b), chinh)
            tu += [{**w, 'tu': max(0, a-.2)+w['tu'], 'den': max(0, a-.2)+w['den'], 'nn': n, 'dau': not i} for i, w in enumerate(may.nghe(cat(a, b), r, n))]      # mỗi khoảng có lời là một câu, vì bản này hay bỏ dấu chấm
        return chinh, round(1. if ngon_ngu else phieu[chinh]/sum(phieu.values()), 2), tu, ds
    may = _Whisper(muc); phieu, tong = {}, 0.
    if ngon_ngu: phieu[ngon_ngu] = tong = 1.
    else:      # hỏi vài câu dài nhất, từng câu một, cộng phiếu theo số giây
        for a, b in sorted(ds, key=lambda x: x[0]-x[1])[:4]: n, p = may.tieng(cat(a, b)); phieu.setdefault(n, []).append((p, b-a)); tong += b-a
        lan = len([n for n, v in phieu.items() if max(p for p, _ in v) > .7]) > 1; phieu = {n: sum(p*d for p, d in v) for n, v in phieu.items()}
    chinh = max(phieu, key=phieu.get); tin = phieu[chinh]/max(1e-9, tong); lan = not ngon_ngu and lan; tu = []
    if lan: khuc = [list(x) for x in ds]      # nhiều thứ tiếng trong một lượt nghe thì Whisper dịch gộp về một tiếng, nên nghe từng câu
    def lam(a, b, n):
        het = min([x for x, _ in ds if x >= b] or [1e9])
        return [{**w, 'tu': max(0, a-.2)+w['tu'], 'den': max(0, a-.2)+w['den'], 'nn': n} for w in may.nghe(cat(a, min(b+.2, max(b, het-.25))), n) if max(0, a-.2)+w['tu'] < het]
    for i, (a, b) in enumerate(khuc):
        n = chinh
        if lan: l, p = may.tieng(cat(a, b)); n = l if p > .6 and (l in phieu or b-a > 2) else chinh
        tu += lam(a, b, n); khi((i+1)/len(khuc))
    # khoảng rõ là có người nói mà không ra chữ nào: Whisper hay nuốt câu khi khúc dài, nên nghe riêng khoảng đó
    for a, b in ds:
        if b-a > .6 and sum(max(0, min(b, w['den'])-max(a, w['tu'])) for w in tu) < .25*(b-a): tu += [w for w in lam(a, b, chinh) if w['tin'] > .4]
    tu.sort(key=lambda w: w['tu'])
    return chinh, round(float(tin), 2), tu, ds


def _bo_giong():
    S = _nap('sherpa_onnx'); return S.SpeakerEmbeddingExtractor(S.SpeakerEmbeddingExtractorConfig(model=tim('nguoi/giong.onnx'), num_threads=LUONG))


def luot_noi(g16):
    """Các lượt nói [(từ, đến, số tạm)]: chỉ dùng để biết chỗ đổi người, còn ai là ai thì gom_nguoi xếp lại theo cả câu."""
    S = _nap('sherpa_onnx'); c = S.OfflineSpeakerDiarizationConfig(
        segmentation=S.OfflineSpeakerSegmentationModelConfig(pyannote=S.OfflineSpeakerSegmentationPyannoteModelConfig(model=tim('nguoi/model.onnx')), num_threads=LUONG),
        embedding=S.SpeakerEmbeddingExtractorConfig(model=tim('nguoi/giong.onnx'), num_threads=LUONG), clustering=S.FastClusteringConfig(num_clusters=-1, threshold=.6), min_duration_on=.2, min_duration_off=.3)
    return [(s.start, s.end, s.speaker) for s in S.OfflineSpeakerDiarization(c).process(g16).sort_by_start_time()]


NGUONG_NGUOI = .68      # hai nhóm câu khác nhau hơn mức này là hai người; đo trên 9 video thử, từ 0,64 tới 0,72 đều xếp đúng hết


def gom_nguoi(g16, cau, so_nguoi=0):
    """Xếp người cho từng câu theo giọng. Vectơ giọng chỉ sống trong lúc chạy, không ghi ra đâu."""
    may = _bo_giong(); E, W = [], []
    for c in cau:
        x = g16[int(c['tu']*HZ_NGHE):int(c['den']*HZ_NGHE)]; k = may.create_stream(); k.accept_waveform(HZ_NGHE, x if len(x) > 6400 else np.pad(x, (0, 6400-len(x)))); k.input_finished(); e = np.array(may.compute(k)); E.append(e/(np.linalg.norm(e)+1e-9)); W.append(c['den']-c['tu'])
    E, W = np.array(E), np.array(W); dai = [i for i in range(len(cau)) if W[i] >= .8] or list(range(len(cau))); nhom = [[i] for i in dai]; D = 1-E@E.T
    # gộp dần hai nhóm gần nhau nhất (khoảng cách trung bình) tới khi đủ xa hoặc đủ số người
    M = D[np.ix_(dai, dai)].copy(); np.fill_diagonal(M, 9)
    while len(nhom) > 1:
        i, j = divmod(int(M.argmin()), len(M)); i, j = min(i, j), max(i, j)
        if (len(nhom) <= so_nguoi) if so_nguoi else M[i, j] > NGUONG_NGUOI: break
        a, b = len(nhom[i]), len(nhom[j]); M[i] = (M[i]*a+M[j]*b)/(a+b); M[:, i] = M[i]; M[i, i] = 9; M = np.delete(np.delete(M, j, 0), j, 1); nhom[i] += nhom.pop(j)
    tam = np.array([(E[n]*W[n, None]).sum(0) for n in nhom]); tam /= np.linalg.norm(tam, axis=1, keepdims=True)+1e-9; ai = {i: k for k, n in enumerate(nhom) for i in n}
    return [ai.get(i, int((tam@E[i]).argmax())) for i in range(len(cau))]


HET_CAU, NGHI = re.compile(r'[.!?。！？…؟।]["”»\')\]]*$'), .7
KHONG_CACH = {'zh', 'ja', 'th', 'lo', 'km', 'my'}


def thanh_cau(tu, nguoi, vad):
    """Gộp từ thành câu theo dấu câu, chỗ nghỉ và người nói; kéo mép câu về đúng chỗ tiếng bắt đầu, dứt."""
    def cua(w):
        d = {}
        for a, b, p in nguoi: g = min(b, w['den'])-max(a, w['tu']); d[p] = d.get(p, 0)+g if g > 0 else d.get(p, 0)
        d = {p: g for p, g in d.items() if g > 0}
        if d: return max(d, key=d.get)
        return min(nguoi, key=lambda x: max(x[0]-w['den'], w['tu']-x[1]))[2] if nguoi else 0
    cau = []
    for w in tu:
        w = {**w, 'ai': cua(w)}; c = cau[-1] if cau else None; chu = ''.join(x['chu'] for x in c) if c else ''
        if not c or w.get('dau') or HET_CAU.search(chu.strip()) or w['tu']-c[-1]['den'] > NGHI or (w['den']-c[0]['tu'] > 12 and re.search(r'[,，、;]$', chu.strip())) or w['den']-c[0]['tu'] > 20: cau.append([w])
        else: c.append(w)
    # đổi người giữa câu chưa có dấu chấm: chỉ cắt khi cả hai phía đều đủ dài, vì mép giữa hai người đo lệch vài phần mười giây
    r, goc = [], []
    for q, c in enumerate(cau):
        i = 0
        for j in range(1, len(c)):
            if c[j]['ai'] != c[j-1]['ai'] and c[j-1]['den']-c[i]['tu'] > .8 and all(x['ai'] == c[j]['ai'] for x in c[j:j+3]) and c[-1]['den']-c[j]['tu'] > .8: r.append(c[i:j]); goc.append(q); i = j
        r.append(c[i:]); goc.append(q)
    ra = []
    for k, c in enumerate(r):
        chu = ''.join(x['chu'] for x in c).strip()
        if not re.search(r'\w', chu): continue
        t = {}
        for x in c: t[x['ai']] = t.get(x['ai'], 0)+max(.05, x['den']-x['tu'])
        p = max(t, key=t.get); a, b = c[0]['tu'], c[-1]['den']; truoc = r[k-1][-1]['den'] if k else -9; sau = r[k+1][0]['tu'] if k+1 < len(r) else 1e9
        trung = lambda m, lo, hi: [x for x in m if lo <= x <= hi]
        d = trung([x for x, _ in vad], max(a-.6, truoc-.12), a+.6); e = trung([x for _, x in vad], b-.7, min(b+.7, sau+.12))
        if d: a = min(d, key=lambda x: abs(x-a))
        if e: b = min(e, key=lambda x: abs(x-b))
        if 0 < sau-b < 1.2 and any(x <= a+.2 and y >= sau-.05 for x, y in vad): b = sau-.02      # tiếng còn liền tới câu sau thì máy nghe đã báo dứt câu sớm quá
        if b-a < .1: b = a+.1
        if ra and a < ra[-1]['den']: g = (a+ra[-1]['den'])/2 if ra[-1]['den']-a > .25 else a; ra[-1]['den'] = round(max(ra[-1]['tu']+.05, g), 2); a = max(a, ra[-1]['den'])
        ra.append({'tu': round(a, 2), 'den': round(max(b, a+.1), 2), 'chu': chu, 'nguoi': p, '_cau': goc[k], 'tin': round(float(np.mean([x['tin'] for x in c])), 2), 'nn': c[0]['nn']})
    return ra


# ───────────────────────── nhạc: chỗ nào có, nhanh chậm, từng nhịp ─────────────────────────
def _khoi(x16, buoc=160, cua=1024):
    """Phổ từng 10 ms, 40 dải theo tai nghe."""
    n = max(1, 1+(len(x16)-1)//buoc); y = np.pad(x16, (cua//2, cua)); k = np.lib.stride_tricks.sliding_window_view(y, cua)[::buoc][:n]; w = np.hanning(cua).astype(np.float32)
    f = np.fft.rfftfreq(cua, 1/HZ_NGHE); m = lambda h: 2595*np.log10(1+h/700); c = np.linspace(m(30), m(7600), 42); B = np.maximum(0, np.minimum((m(f)[None]-c[:-2, None])/(c[1]-c[0]), (c[2:, None]-m(f)[None])/(c[1]-c[0]))).astype(np.float32)
    r = [np.abs(np.fft.rfft(k[i:i+3000]*w)).astype(np.float32)@B.T for i in range(0, n, 3000)]; return np.concatenate(r)


def _bat_nhip(p, dau):
    """p: phổ 10 ms một khung của một đoạn nhạc. Trả về (bpm, độ rõ 0..1, các nhịp tính bằng giây)."""
    from scipy.ndimage import gaussian_filter1d, uniform_filter1d
    L = np.log1p(p*30/(np.percentile(p, 99)+1e-9)); o = np.maximum(0, L[2:]-L[:-2]).mean(1); o = np.pad(o, (1, 1))[:len(p)]; o = np.maximum(0, o-uniform_filter1d(o, 80)); o = o/(o.std()+1e-9); o = gaussian_filter1d(o, 1.2)
    n = len(o)
    if n < 300 or o.max() <= 0: return None
    f = np.fft.rfft(o-o.mean(), 2*n); r = np.fft.irfft(np.abs(f)**2)[:n]; r = r/(r[0]+1e-9)*n/np.maximum(1, n-np.arange(n))
    tre = np.arange(28, min(160, n//3)); tr = lambda i: np.interp(i, np.arange(n), r); d = np.zeros(len(tre))
    for h, g in ((1, 1.), (2, .6), (3, .3), (4, .5)): d += g*np.where(tre*h < n*.8, tr(tre*h), 0)
    diem = d*np.exp(-.5*(np.log2(6000/tre/118)/.75)**2); i = int(diem.argmax()); T = float(tre[i])
    # chu kỳ lấy tinh từ bội số lớn: sai 1 khung ở nhịp thứ 16 thì mỗi nhịp chỉ lệch 0,6 ms
    for h in (2, 4, 8, 16):
        if T*h+4 >= n*.7: break
        q = np.arange(max(1, int(T*h-2-h*.3)), int(T*h+3+h*.3)); v = r[q]; j = int(v.argmax())
        if 0 < j < len(q)-1 and v[j] > .05: a, b, c = v[j-1], v[j], v[j+1]; T = (q[j]+(a-c)/(2*(a-2*b+c)-1e-9))/h
    # đi theo từng nhịp: mỗi nhịp cách nhịp trước chừng T, ưu tiên chỗ có tiếng gõ
    c = o.copy(); ve = np.full(n, -1); lo, hi = int(T*.6), int(T*1.6)
    for t in range(lo, n):
        q = np.arange(max(0, t-hi), t-lo+1)
        if len(q): v = c[q]-120*np.log((t-q)/T)**2; j = int(v.argmax()); c[t] = o[t]+max(v[j], 0); ve[t] = q[j] if v[j] > 0 else -1
    t = int(n-hi+c[-hi:].argmax()) if n > hi else int(c.argmax()); b = []
    while t >= 0: b.append(t); t = ve[t]
    b = np.array(b[::-1], float)
    if len(b) < 4: return None
    k = np.round((b-b[0])/T); A = np.stack([k, np.ones(len(k))], 1); he, *_ = np.linalg.lstsq(A, b, rcond=None); lech = np.abs(A@he-b)
    if np.median(lech) < 3 and len(b) > 7: b = he[1]+he[0]*np.arange(k[0], k[-1]+1); T = he[0]      # nhịp máy đều tăm tắp: dùng lưới đều cho hết rung
    ro = float(np.clip(np.interp(b, np.arange(n), o).mean()/(np.sort(o)[-max(4, len(b)):].mean()+1e-9), 0, 1))
    return round(6000/T, 1), round(ro, 2), [round(float(dau+x/100), 3) for x in b if x >= 0]


# ───────────────────────── nhận loại tiếng ─────────────────────────
# loại của bộ nhận tiếng (AudioSet) -> tên âm trong am_thanh.py để app dựng lại; None: chỉ có tên, app phải tả cho Claude tạo
LOAI = {}
for _m, _d in {
    'coi_xe': 'Vehicle horn, car horn, honking|Toot|Car alarm', 'coi_tai': 'Air horn, truck horn', 'coi_tau': 'Train whistle|Train horn|Steam whistle', 'coi_tau_thuy': 'Foghorn', 'coi_cap_cuu': 'Siren|Civil defense siren|Police car (siren)|Ambulance (siren)|Fire engine, fire truck (siren)|Emergency vehicle',
    'no_may': 'Engine starting', 'dong_co': 'Car|Engine|Idling|Medium engine (mid frequency)|Motor vehicle (road)', 'dong_co_to': 'Truck|Bus|Heavy engine (low frequency)', 'xe_may': 'Motorcycle', 'tang_toc': 'Accelerating, revving, vroom', 'phanh_gap': 'Tire squeal|Skidding|Squeal', 'phanh_hoi': 'Air brake|Steam', 'vut_qua': 'Car passing by|Race car, auto racing',
    'boing': 'Boing|Bouncing', 'pop': 'Burst, pop|Plop|Finger snapping', 'vut': 'Whoosh, swoosh, swish|Whip|Arrow', 'tieng_no': 'Explosion|Gunshot, gunfire|Artillery fire|Boom|Fireworks|Firecracker|Eruption|Cap gun|Machine gun', 'va_cham': 'Smash, crash|Slam|Bang|Thump, thud|Thunk', 'coc_dau': 'Whack, thwack|Slap, smack', 'loang_xoang': 'Clatter|Dishes, pots, and pans|Clang',
    'nhat_xu': 'Coin (dropping)|Cash register', 'dung': 'Ding|Ping', 'sai': 'Buzzer', 'trong_don': 'Drum roll', 'nuoc_ban': 'Splash, splatter|Slosh|Gush', 'giot_nuoc': 'Drip|Raindrop', 'kinh_vo': 'Shatter|Glass|Breaking|Chink, clink', 'buoc_chan': 'Walk, footsteps|Run|Clip-clop', 'go_cua': 'Knock|Tap', 'chuong': 'Church bell|Gong|Tubular bells|Change ringing (campanology)', 'chuong_cua': 'Doorbell|Ding-dong', 'chuong_xe_dap': 'Bicycle bell',
    'dien_thoai': 'Telephone|Telephone bell ringing|Ringtone|Alarm clock', 'vo_tay': 'Applause|Clapping', 'reo_ho': 'Cheering|Whoop|Crowd', 'sam': 'Thunder|Thunderstorm', 'hit_ha': 'Sniff', 'ngay': 'Snoring', 'cuoi': 'Laughter|Giggle|Chuckle, chortle|Belly laugh|Baby laughter|Snicker', 'meo_keu': 'Meow|Cat|Caterwaul|Purr', 'cho_sua': 'Bark|Dog|Bow-wow|Yip|Howl', 'ho_gam': 'Roaring cats (lions, tigers)|Roar', 'gau_gam': 'Growling',
    'bo_keu': 'Moo|Cattle, bovinae', 'vit_keu': 'Quack|Duck', 'ga_gay': 'Crowing, cock-a-doodle-doo|Chicken, rooster|Cluck', 'ech_keu': 'Frog|Croak', 'chuot_chit': 'Mouse|Rodents, rats, mice', 'chim_hot': 'Bird vocalization, bird call, bird song|Chirp, tweet|Bird',
    'mua': 'Rain|Rain on surface', 'gio': 'Wind|Wind noise (microphone)', 'suoi': 'Stream|Waterfall|Water|Trickle, dribble|Gurgling', 'bien': 'Ocean|Waves, surf', 'lua_chay': 'Fire|Crackle', 'dong_ho': 'Tick-tock|Tick|Clock', 'cua_ket': 'Creak|Squeak',
    'khoc': 'Crying, sobbing|Baby cry, infant cry', 'het': 'Screaming', 'ngua_hi': 'Neigh, whinny', 'lon_keu': 'Pig|Oink', 'de_cuu_keu': 'Goat|Bleat|Sheep', 'hat_hoi': 'Sneeze', 'ho_khan': 'Cough', 'may_bay': 'Aircraft|Jet engine|Fixed-wing aircraft, airplane|Helicopter', 'tau_hoa': 'Train|Rail transport|Railroad car, train wagon', 'huyt_sao': 'Whistling|Whistle', 'bip': 'Beep, bleep'}.items(): LOAI |= dict.fromkeys(_d.split('|'), _m)
KEO_DAI = {'mua', 'gio', 'suoi', 'bien', 'lua_chay', 'dong_co', 'dong_co_to', 'xe_may', 'tau_hoa', 'may_bay', 'dong_ho', 'reo_ho', 'vo_tay'}


def tieng_nguoi(nhan, g16, a, b):
    """Khoảng này nghe giống tiếng người tới mức nào, 0 tới 1."""
    return max([p for t, p in nhan(g16[int(max(0, a-.1)*HZ_NGHE):int((b+.1)*HZ_NGHE)]).items() if TIENG_NGUOI.search(t)] or [0])


class _Nhan:
    """Bộ nhận loại tiếng: mảng 16 kHz -> {tên AudioSet: 0..1}."""
    def __init__(s):
        S = _nap('sherpa_onnx'); s.may = S.AudioTagging(S.AudioTaggingConfig(model=S.AudioTaggingModelConfig(ced=tim('loai/model.int8.onnx'), num_threads=LUONG), labels=tim('loai/class_labels_indices.csv'), top_k=30))
    def __call__(s, x):
        if len(x) < HZ_NGHE: x = np.pad(x, (0, HZ_NGHE-len(x)))
        k = s.may.create_stream(); k.accept_waveform(HZ_NGHE, x); return {e.name: e.prob for e in s.may.compute(k)}
    def loai(s, x):
        """{loại của app: độ tin}, bỏ qua nhạc và tiếng nói."""
        r = {}
        for t, p in s(x).items():
            if t in LOAI: r[LOAI[t]] = max(r.get(LOAI[t], 0), p)
        return r


TIENG_NGUOI = re.compile(r'(?i)speech|speaking|conversation|monologue|singing|rapping|whisper|shout|yell|chant|humming|choir|vocal music|capella|babbling|song$')
AM_NHAC = re.compile(r'(?i)music|musical|guitar|piano|drum|synth|orchestra|violin|cello|flute|saxophone|trumpet|organ|percussion|song|jazz|techno|disco|reggae|harp$|marimba|xylophone|glockenspiel|ukulele|banjo|accordion')


def tim_nhac(k16, nhan, to, khi=lambda p: None):
    """Các đoạn có nhạc trong phần không phải giọng: [(từ, đến)]. Nghe từng 4 giây, bước 2 giây."""
    n = len(k16)/HZ_NGHE; ds = np.arange(0, max(.1, n-1.5), 2.); co = []
    for i, t in enumerate(ds):
        x = k16[int(t*HZ_NGHE):int((t+4)*HZ_NGHE)]; e = float(np.sqrt((x**2).mean())); d = 0.
        if e > 10**(-50/20): d = max([p for m, p in nhan(x*min(30, .1/e)).items() if AM_NHAC.search(m)] or [0])
        co.append(d); khi((i+1)/len(ds))
    r = []
    for t, d in zip(ds, co):
        if d < .35: continue
        if r and t <= r[-1][1]+.1: r[-1][1] = t+4
        else: r.append([t, t+4])
    ra = []
    for a, b in r:      # mép đo bằng độ to: nhạc bắt đầu ở bước đầu tiên có tiếng
        b = min(b, n); i, j = int(a*10), int(b*10); k = np.flatnonzero(to[i:j] > .12)
        if len(k) and (k[-1]-k[0])/10 >= 3: ra.append((round((i+k[0])/10, 2), round((i+k[-1]+1)/10, 2)))
    return ra


TU_MIENG = {'cuoi', 'khoc', 'het', 'ho_khan', 'hat_hoi', 'ngay', 'huyt_sao'}      # tiếng do người phát ra, được phép nằm chồng lên lời


def _bat_len(p, nhac):
    """Những chỗ tiếng bật lên hẳn so với nền quanh đó: [(khung 10 ms, dB hơn nền)]. Trong nhạc, trống cũng bật lên đều đều nên phải trội hơn hẳn các tiếng gõ quanh đó."""
    from scipy.ndimage import median_filter, maximum_filter1d, percentile_filter
    n = len(p); d = 20*np.log10(p+1e-5); nen = median_filter(d[::5], (81, 1), mode='nearest').repeat(5, 0)[:n]; du = np.clip(d-np.maximum(nen, -45), 0, 30).mean(1); du = np.convolve(du, np.ones(5)/5, 'same')
    nguong = np.full(n, 5.); g = np.zeros(n, bool)
    for a, b in nhac: g[int(a*100)+60:int(b*100)] = True
    if g.any(): nguong = np.where(g, np.maximum(8., 1.7*percentile_filter(du[::10], 80, 81, mode='nearest').repeat(10)[:n]), nguong)
    ra = []
    for i in np.flatnonzero((du == maximum_filter1d(du, 61)) & (du > nguong)):
        q = np.arange(max(0, i-35), i+1); doc_len = du[np.minimum(q+4, n-1)]-du[np.maximum(q-4, 0)]; j = int(q[doc_len.argmax()])      # chỗ dốc lên nhất
        if any(abs(j/100-a) < .3 for a, _ in nhac): continue      # chính nhạc vừa vào
        if not ra or j-ra[-1][0] > 25: ra.append((int(j), float(du[i])))
    return ra


def tim_dong(g16, k16, nhan, nhac=(), loi=(), nhip=(), khi=lambda q: None):
    """Tiếng động. Bộ tách giọng hay bỏ tiếng thú, còi, phanh vào phần giọng (và nhờ thế lọc sạch nhạc), nên tìm ở cả hai phần."""
    viec = [(i, m, 1, g16) for i, m in _bat_len(_khoi(g16), ())]+[(i, m, 0, k16) for i, m in _bat_len(_khoi(k16), nhac)]; r = []
    for q, (i, m, la_giong, y) in enumerate(sorted(viec, key=lambda v: v[0])):
        t = i/100; tt = {}; khi((q+1)/len(viec)); trong_loi = any(a-.35 <= t <= b+.1 for a, b in loi)
        sau = min([a for a, b in loi if a > t+.1] or [1e9])
        for dai in (1., 2.):
            het = t+dai if not la_giong or trong_loi else min(t+dai, max(t+.35, sau))      # đừng để lời nói ngay sau lẫn vào
            x = y[int(max(0, t-.05)*HZ_NGHE):int(het*HZ_NGHE)]; e = float(np.sqrt((x**2).mean())) if len(x) else 0
            if e < 10**(-52/20): continue
            for k, v in nhan.loai(x*min(30, .1/e)).items(): tt[k] = max(tt.get(k, 0), v)
        if trong_loi and not la_giong and e < .4*float(np.sqrt((g16[int(t*HZ_NGHE):int((t+1)*HZ_NGHE)]**2).mean())): continue      # chỉ là chút giọng nói sót lại sau khi tách
        if la_giong and trong_loi: tt = {k: v for k, v in tt.items() if k in TU_MIENG and v > .3}
        k = max(tt, key=tt.get) if tt else None; co_nhac = not la_giong and any(a <= t <= b for a, b in nhac)
        if not k or tt[k] < (.3 if trong_loi else .2 if co_nhac else .15):      # nghe rõ là có tiếng mà không biết tiếng gì: vẫn báo giây, để xem hình mà đoán
            if e < 10**(-40/20) or m < (20 if co_nhac or trong_loi else 14) or (la_giong and trong_loi) or (co_nhac and m < 24 and any(abs(t-x) < .06 for x in nhip)): continue
            k = 'khong_ro'
        x = y[int(t*HZ_NGHE):int((t+.6)*HZ_NGHE)]; r.append({'t': round(t, 2), 'loai': k, 'to': round(float(np.clip((10*np.log10((x**2).mean()+1e-9)+60)/60, 0, 1)), 2), 'tin': round(float(tt.get(k, 0)), 2)})
    # tiếng to dần (còi hú, suối, mưa) không bật lên đột ngột: nghe thêm từng khúc 2 giây, chỉ nhận khi bộ nhận chắc hơn
    for y, la_giong in ((g16, 1), (k16, 0)):
        for t in np.arange(0, len(y)/HZ_NGHE-1, 1.):
            x = y[int(t*HZ_NGHE):int((t+2)*HZ_NGHE)]; e = float(np.sqrt((x**2).mean()))
            if e < 10**(-42/20) or any(a-.2 < t+2 and b+.2 > t for a, b in loi): continue
            tt = nhan.loai(x*min(30, .1/e)); k = max(tt, key=tt.get) if tt else None
            if not k or tt[k] < .35 or any(c['loai'] == k and -1.5 < c['t']-t < 3 for c in r): continue
            w = np.sqrt((x[:len(x)//800*800].reshape(-1, 800)**2).mean(1)); d = t+.05*int(np.flatnonzero(w > .3*w.max())[0]); r.append({'t': round(float(d), 2), 'loai': k, 'to': round(float(np.clip((20*np.log10(e)+60)/60, 0, 1)), 2), 'tin': round(float(tt[k]), 2)})
    r.sort(key=lambda c: c['t']); ra = []
    for c in r:
        gan = [y for y in ra if c['t']-y.get('_cuoi', y['t']) < (4 if c['loai'] in KEO_DAI and y['loai'] == c['loai'] else 1.2) and (y['loai'] == c['loai'] or 'khong_ro' in (y['loai'], c['loai']) or c['t']-y['t'] < .25)]
        if not gan: ra.append(c); continue
        y = gan[-1]; y['_cuoi'] = c['t']
        if c['tin'] > y['tin'] and y['loai'] != c['loai']: y['loai'] = c['loai']
        y['tin'], y['to'] = max(y['tin'], c['tin']), max(y['to'], c['to'])
    for y in ra: y.pop('_cuoi', None)
    return ra


def _ghi_wav(tep, x):
    tam = tep+'.dang'
    with open(tam, 'wb') as f, wave.open(f, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(HZ)
        for i in range(0, len(x), 1 << 20): w.writeframes((np.clip(x[i:i+(1 << 20)], -1, 1)*32767).round().astype('<i2').tobytes())
    os.replace(tam, tep)


def tach_khac(con_lai, nhac, dong):
    """Chia phần không phải giọng thành nhạc và tiếng khác: ngoài đoạn nhạc là tiếng khác; trong đoạn nhạc, chỗ có tiếng động thì phần vượt lên trên nhạc quanh đó là tiếng khác."""
    from scipy.signal import stft, istft
    khac = con_lai.copy(); m = np.zeros(len(con_lai), np.float32)
    for a, b in nhac: m[int(a*HZ):int(b*HZ)] = 1
    v = int(.05*HZ); m = np.convolve(np.pad(m, v, 'edge'), np.ones(v, np.float32)/v, 'same')[v:-v] if len(m) > v else m; khac *= (1-m)[:, None]
    for c in dong:
        if not any(a <= c['t'] <= b for a, b in nhac): continue
        i, j = int(max(0, c['t']-2.5)*HZ), int(min(len(con_lai)/HZ, c['t']+4)*HZ)
        if j-i < 4096: continue
        f, t, Z = stft(con_lai[i:j].T, HZ, nperseg=4096, noverlap=3072); A = np.abs(Z); t = t+i/HZ; trong = (t >= c['t']-.05) & (t < c['t']+1.5); ngoai = ~trong
        if ngoai.sum() < 4 or not trong.any(): continue
        nen = np.percentile(A[..., ngoai], 75, axis=-1, keepdims=True); W = np.where(trong, np.clip(1-(1.4*nen/(A+1e-9))**2, 0, 1), 0); _, y = istft(Z*W, HZ, nperseg=4096, noverlap=3072); y = y.T[:j-i]; khac[i:i+len(y)] += (y*m[i:i+len(y), None]).astype(np.float32)
    return con_lai-khac, khac


# ───────────────────────── làm hết ─────────────────────────
def mo_tieng(video, ra, muc='vua', quyen='nguoi_khac', ngon_ngu=None, so_nguoi=0, bang=None, khi=None):
    """Mổ tiếng của video, ghi ra/tieng.json. quyen: 'cua_toi' thì để lại tệp giọng, nhạc, tiếng khác; 'nguoi_khac' thì chỉ có số liệu."""
    khi = khi or (lambda b, p: bao(buoc=b, phan=round(p, 3))); os.makedirs(ra, exist_ok=True); muc_that, nhac_nho = muc, []
    for t in ('tieng.json', 'giong.wav', 'nhac.wav', 'khac.wav'):      # lần trước làm với quyền khác thì tệp cũ không được sót lại
        if os.path.isfile(os.path.join(ra, t)): os.remove(os.path.join(ra, t))
    kq = {'ngon_ngu': None, 'loi': [], 'nhac': [], 'tieng_dong': [], 'am_luong': [], 'tep': {'giong': None, 'nhac': None, 'khac': None}, 'quyen': quyen, 'dai': 0., 'tin_ngon_ngu': 0., 'nguoi': [], 'thieu': []}
    khi('Đọc tiếng của video', .01); x = doc_tieng(video)
    if x is None: nhac_nho.append('Video không có tiếng')
    else:
        can = _can(muc); kq['dai'] = round(len(x)/HZ, 2); to = _to(x); kq['am_luong'] = [round(float(v), 2) for v in to]
        if not _co(can['nghe']):
            co = [m for m in ('app', 'ky', 'vua', 'nhe') if _co(_can(m)['nghe'])]
            if co: muc_that = co[0]
        can = _can(muc_that); bang = bang or ('spleeter' if _co(can['tach']) or not _co(['uvr_hq4.onnx']) else 'uvr'); can['tach'] = ['uvr_hq4.onnx'] if bang == 'uvr' else can['tach']
        thieu = {k for k in ('goi', 'tach', 'loai', 'nguoi', 'le') if not _co(can[k])} | (set() if _co(_can(muc_that)['nghe']) else {'nghe'}); lam = lambda *k: not ({'goi', *k} & thieu)
        def thu(ten, ham, md):
            """Một phần hỏng thì ghi lại rồi làm tiếp phần khác."""
            try: return ham()
            except Exception as e: print(f'{ten}: {type(e).__name__}: {e}', file=sys.stderr, flush=True); kq['thieu'].append(ten); return md
        if to.max() <= .02: nhac_nho.append('Video im lặng')
        else:
            giong, con = thu('tách giọng', lambda: tach(x, lambda p: khi('Tách giọng và nhạc', .03+.22*p), bang), (x, x)) if lam('tach') else (x, x); da_tach = giong is not x
            g16, k16 = _mono(giong), _mono(con); tu, vad = [], []
            if lam('nghe', 'le'):
                nn, tin, tu, vad = thu('nghe lời', lambda: nghe(g16, muc_that, ngon_ngu, lambda p: khi('Nghe lời', .26+.4*p)), (None, 0., [], [])); kq['ngon_ngu'], kq['tin_ngon_ngu'] = nn, tin
            khi('Phân biệt người nói', .68); ng = thu('phân biệt người nói', lambda: luot_noi(g16), []) if tu and lam('nguoi') else []; cau = thanh_cau(tu, ng, vad)
            if cau and lam('loai'):      # chó sủa, còi hú có khi bị chép thành chữ: chỗ nào nghe không ra tiếng người mà chữ cũng không chắc thì bỏ
                nhan = _Nhan(); cau = [c for c in cau if c['tin'] >= .8 or tieng_nguoi(nhan, g16, c['tu'], c['den']) >= .05]
            ai = thu('xếp người nói', lambda: gom_nguoi(g16, cau, so_nguoi), None) if cau and lam('nguoi') else None; so = {}; kq['loi'] = []
            for c, p in zip(cau, ai or [0]*len(cau)):
                q, truoc = c.pop('_cau'), kq['loi'] and kq['loi'][-1]; c['nguoi'] = so.setdefault(p, len(so)+1)
                if truoc and truoc_cau == q and truoc['nguoi'] == c['nguoi']: truoc |= {'den': c['den'], 'chu': truoc['chu']+('' if c['nn'] in KHONG_CACH else ' ')+c['chu'], 'tin': round((truoc['tin']+c['tin'])/2, 2)}      # một câu bị cắt nhầm thì nối lại
                else: kq['loi'].append(c)
                truoc_cau = q
            for c in kq['loi']:
                if c['nn'] == kq['ngon_ngu']: c.pop('nn')
            for p in sorted({c['nguoi'] for c in kq['loi']}): kq['nguoi'].append({'nguoi': p, 'giay': round(sum(c['den']-c['tu'] for c in kq['loi'] if c['nguoi'] == p), 1), **_kieu_giong(g16, [c for c in kq['loi'] if c['nguoi'] == p])})
            if not kq['loi']: kq['ngon_ngu'], kq['tin_ngon_ngu'] = ngon_ngu, 0.
            if not kq['loi'] and lam('nghe', 'le'): nhac_nho.append('Không nghe thấy lời nói')
            if lam('loai'):
                nhan = _Nhan(); pho = _khoi(k16); doan = thu('tìm nhạc', lambda: tim_nhac(k16, nhan, _to(con), lambda p: khi('Tìm nhạc', .76+.08*p)), [])
                for a, b in doan:
                    r = thu('bắt nhịp', lambda: _bat_nhip(pho[int(a*100):int(b*100)], a), None); kq['nhac'].append({'tu': a, 'den': b, 'bpm': r and r[0], 'ro': r and r[1], 'nhip': r[2] if r else []})
                kq['tieng_dong'] = thu('nhận tiếng động', lambda: tim_dong(g16, k16, nhan, doan, [(c['tu'], c['den']) for c in kq['loi']]+[(a, b) for a, b in vad if any(c['tu'] < b+.6 and c['den'] > a-.6 for c in kq['loi'])], [x for m in kq['nhac'] for x in m['nhip']], lambda p: khi('Nhận tiếng động', .85+.1*p)), [])
            if quyen == 'cua_toi' and da_tach:
                khi('Ghi giọng, nhạc, tiếng khác', .96); nh, kh = tach_khac(con, [(m['tu'], m['den']) for m in kq['nhac']], kq['tieng_dong'])
                for t, y in (('giong', giong), ('nhac', nh), ('khac', kh)): _ghi_wav(os.path.join(ra, t+'.wav'), y); kq['tep'][t] = t+'.wav'
            ten = {'goi': 'phần chạy', 'nghe': 'nghe lời', 'tach': 'tách giọng', 'loai': 'nhận tiếng động và nhạc', 'nguoi': 'phân biệt người nói', 'le': 'tìm chỗ có lời'}; kq['thieu'] += [ten[k] for k in ten if k in thieu]
    if quyen != 'cua_toi' and kq['nhac']: nhac_nho.append('Nhạc trong video là của người khác nên không đưa vào phim, app chỉ dùng số nhịp để soạn nhạc mới')
    kq['muc'], kq['tach_bang'], kq['ghi_chu'] = muc_that, bang, nhac_nho; tam = os.path.join(ra, 'tieng.json.dang')
    with open(tam, 'w', encoding='utf-8') as f: json.dump(kq, f, ensure_ascii=False, indent=1)
    os.replace(tam, os.path.join(ra, 'tieng.json')); khi('Xong', 1.); return kq


def _kieu_giong(g16, cau):
    """Giọng trầm hay cao, để app chọn sẵn một giọng máy gần kiểu. Chỉ đo cao độ, không giữ dấu vết giọng của người thật."""
    try:
        import giong_noi as G
        from scipy.signal import resample_poly
        x = np.concatenate([g16[int(c['tu']*HZ_NGHE):int(c['den']*HZ_NGHE)] for c in cau][:6])[:20*HZ_NGHE]; f, co = G._cao_do(resample_poly(x, 441, 320).astype(np.float64), G.HZ_GOC, 70., 480.)
        if co.sum() < 40: return {'cao_do': None, 'giong': 'nu'}
        c = float(np.exp(np.median(np.log(f[co])))); return {'cao_do': round(c), 'giong': 'khong_lo' if c < 95 else 'nam' if c < 172 else 'nu' if c < 285 else 'be'}
    except (ValueError, ImportError): return {'cao_do': None, 'giong': 'nu'}


# ───────────────────────── giọng đọc theo ngôn ngữ ─────────────────────────
# Tiếng Việt: giong_noi.py của app. Các tiếng dưới đây: giọng Piper có giấy phép cho đóng gói và kiếm tiền, đã đọc thẻ của từng giọng
# (cả giọng nền mà nó học tiếp), bỏ mọi giọng cấm kinh doanh, không rõ giấy phép, hoặc học tiếp từ giọng cấm kinh doanh (lessac, ryan).
GIONG_NN = {      # mã ngôn ngữ: (tên, giọng nữ, giọng nam); giọng: (tên, số người đọc, giấy phép, sha256 mô hình, sha256 .json, byte)
    'en': ('Anh', ('en_US-kathleen-medium', 0, 'CC0', '173115e17ff8efb7aa895a4957fb0bccf7c6d9048d82f8c5821902a68f959cc3', '9cb87b28715abfe6d73a70df52283fe29849950ecce74d2c36556db91d93c124', 63221984),
        ('en_US-joe-medium', 0, 'CC0', 'abf4b998e34045cbd00eaf050de2de620f81ded6eb8b85a24b022a1c2b3f08d2', '9b91a652090ffa8a49e36569afa9acc8ead2b3a22a950e8e6ca11914f3e85d56', 63221984)),
    'es': ('Tây Ban Nha', ('es_ES-sharvard-medium', 1, 'CC BY 3.0', '234dc4cf0fdb53ccb76b9b2c4d7ef1330364762674c1b78c1b62d8608c528a54', 'c3d92a576c2fb5ac5120c9feeb6dd09e6577a564e20c75b91981ee1ceb441a90', 76753841),
        ('es_ES-davefx-medium', 0, 'CC0', 'd2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07', '7d82d069eccca0f87963bd23c33166fe1ef6d24a6b231543931bfe692397f256', 63221984)),
    'fr': ('Pháp', ('fr_FR-siwis-medium', 0, 'CC BY 4.0', 'b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef', '3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43', 63221984),
        ('fr_FR-gilles-medium', 0, 'CC0', 'a1708d16f17f16739921c50bec68178483f5e345d2b98109e3e7043843825cd5', 'e52bc9064a48cea72e32c638b43e761b51160a915dd34be3e63057836e576e8b', 63221984)),
    'de': ('Đức', ('de_DE-kerstin-medium', 0, 'CC0', 'c56d70475fb99248a20e60dafbcd107475e60d7e01deec18ba65201d288d015d', 'cf620f4fa16400f7e49d16b08fda3979d50f12d245870c0657e3b2e7ebf05081', 63221984),
        ('de_DE-thorsten-medium', 0, 'CC0', 'fd270eb3d1ebf91d763f8a0f949b1b1bebdfefaea18c3aaf8577dd34536e064f', 'e5bb7410dcbbcc0be6f4544f6bc66612b315ab5cb3099ec44bb46d860bc7cca9', 63221984)),
    'it': ('Ý', ('it_IT-paola-medium', 0, 'CC0', 'f9b8658aa8c01f8280aa88488f6e7643a639b6225a81514c40440a01f6364a20', '10e46e8534dd2d4051f1534ba6542f189f854454acea44a6d45ff464a83260fa', 63221984),
        None),
    'pt': ('Bồ Đào Nha', None,
        ('pt_BR-faber-medium', 0, 'CC0', '75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc', '6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261', 63221984)),
    'ru': ('Nga', ('ru_RU-natasha-medium', 0, 'CC BY 4.0', 'e8b6fda373e043e0e45d806c92eb782aec3b92e7c04633f44eecde6cd9538b7e', 'f3d579337ceba34873c7ef473c522eb83d00587e09863b7991afdc886846e64c', 63221984),
        ('ru_RU-denis-medium', 0, 'CC0', '879bc365cb14d1380e3f5ed6044162ccf54c99f6161871569b7f830aec3ce841', '5891b94580ae739a8cdc5d17591db6800333f85164d13599aca893883d99b9eb', 63221984)),
    'pl': ('Ba Lan', ('pl_PL-gosia-medium', 0, 'CC0', 'd322ded1f1daffeab41bbacd43d6f62ac83a4a5d4d63a297aa39f345f506b358', 'f0cc2f4f53d60274a79bf6ec9d8d17c02e188ae3c7cc170f6d308a97526c351b', 63221984),
        ('pl_PL-darkman-medium', 0, 'CC0', 'cf757ee307e3a7c23d5d8f69934deab51683d01c1c6be376d3e13146020f1530', '1208a7d257daba8d0a421e9f55ec8210db009d785cd4f7e0b0c9936b3168f1a0', 63221984)),
    'nl': ('Hà Lan', ('nl_BE-nathalie-medium', 0, 'CC0', '2f12aea027806c24a0e9fb00080d2ee4cb0954604cc74e2fcdfe40b5d1015a09', 'eb3acc456a61317d72c34a5ca97a047e60a6e7b8b31a9b9cb9318d5217374034', 63221984),
        ('nl_NL-ronnie-medium', 0, 'CC0', 'c6b69203247c9ff9aaadf59ec51147fffb16bb2c2892eb92d5b75d2f9d096622', 'bc75a8810d25fe8e12f44b70f5964913ab7ffbc253cf342d82ed8f112cc527b8', 63221984)),
    'uk': ('Ukraina', ('uk_UA-lada-medium', 0, 'Apache 2.0', '12a880820fa1088643a46c8d483624ca7df7bdca945c3496f5f9fa4386c75317', '75fd595669f0777880f9a0d9d6548151ffe827e799fb67a069ce50af90a1993a', 63221984),
        None),
    'cs': ('Séc', None,
        ('cs_CZ-jirka-medium', 0, 'CC0', '9bc0b76bb8f26e1d542bf7ed2ce8a6c764605a5f6edcc7663bd637d0b684c5d9', '0f3e02a631b1c17b4d6bb2fda7f113d5d52788c6494884f4e376b4b6f50cea1e', 63221984)),
    'sk': ('Slovakia', ('sk_SK-lili-medium', 0, 'CC0', '5e157712483b66d99289e663ca5728bceb4b4e48d84d837c58796b2f9690de16', '3dd2ed090b681d8ddd9117c8413d9c8a5b56e6845b7bdcae8e2269447917e464', 63221984),
        None),
    'hu': ('Hungary', ('hu_HU-anna-medium', 0, 'CC0', '134086669d0c0565672a4d9db812d8a8578d8dfc8f675a3f730456cf535bd1f2', '29471452aad97f5d6143c2fe346bf205cb0e42acdb7b6595413695d792efe5e5', 63221984),
        ('hu_HU-imre-medium', 0, 'CC0', 'bcec8e6e5404baca0fcaf2895da4d02d414d3340b9f80bd94a2112b5c67061ae', '76255f7f3e37ef4f8c10a3685ba1b6727647a002e902fcafa2a0e2ee233a05f1', 63221984)),
    'ro': ('Rumani', None,
        ('ro_RO-mihai-medium', 0, 'CC0', 'ac9e1be65c059279c53500f11e8c276657c7e48a2d33b733add35dbe75748e29', '676076b40563fd494fca394265b0a90f9a984f2949b89ed3c83447917b3e8f3a', 63221984)),
    'bg': ('Bulgaria', None,
        ('bg_BG-dimitar-medium', 0, 'CC0', '2305bc55def71c799fbfc866d15415f57a3465097b7bf9be41a14a26574ad6f3', '5e604812cfc68864643ae2b76bdfaea24142afb21f1830f099f2362a3280d514', 63221984)),
    'el': ('Hy Lạp', ('el_GR-rapunzelina-medium', 0, 'CC0', '02d4d1ad78f26f6931672536b77034efdc55dbc827ce3cdbedec14fbf8d0288d', 'b612d17c62dd01b48ccfa9b0b11ab147ec50eb3802dd4f76e6a6838900b018c1', 63221984),
        None),
    'fi': ('Phần Lan', None,
        ('fi_FI-harri-medium', 0, 'CC0', '315cd970fc5e3dbae98998cbe9926527196c0a3ebdc7e02e21bd9e7325fd085b', '716ad6fd8cadcdf2f926e76d6f5ce757a93a3fe55e78077319006ea27e60777f', 63221984)),
    'sv': ('Thụy Điển', None,
        ('sv_SE-nst-medium', 0, 'CC0', 'df011f56825a59dd1efc080c38a65a1ef70407e60f63050e9246f43a3d7e471e', 'd45dd74cbb4eca58694bf04a97e243044092476f28a55ae26424f0653086980a', 63104526)),
    'no': ('Na Uy', None,
        ('no_NO-talesyntese-medium', 0, 'CC0', 'f5f33d4e2a67cbef7cc5bab6d4b773a815e6a5cb02438509ea9b7493696f539f', '373bcab7364e99f8ab9d4ffc79dfb7599171000e62c010d4354a3268bd2d404c', 63221984)),
    'hi': ('Hindi', ('hi_IN-rasa_female-medium', 0, 'CC BY 4.0', 'f382df5e397ec90d051731e5eb96c3489a5b0485c45e719b947007d50fb76f55', 'f196eba2adf07539978e18f97aecb48aac7c434281380e298d535856e1633a06', 63221984),
        ('hi_IN-rasa_male-medium', 0, 'CC BY 4.0', '550ec2c1171d08848692e9a6159371c87d261a8b2a2e402cd38c5bc00eb56273', 'a378730a672c46dd922d410cb2755ecb76b4a072d27d07ab5cd6276c44017884', 63221984)),
    'bn': ('Bengal', ('bn_IN-rasa_female-medium', 0, 'CC BY 4.0', 'd6e3cf7b7ae66e0302a35741a96ab3e20d92b9ed2e2c1eae868c79e42a844a99', 'b495a5dde42e884eb4d8e55a3162e32e9f18dee501a3aef006054bfdfe8b1892', 63221984),
        ('bn_IN-rasa_male-medium', 0, 'CC BY 4.0', '0afee716ffc806aec44ef8bf8d172afc23944da4472633ff092e20e5d7c55597', '3005bfce8e0adb5ffc484c992fd123560a080ea27041c509c7f53a20eb356c64', 63221984)),
    'ta': ('Tamil', ('ta_IN-google-medium', 0, 'CC BY-SA 4.0', '1a2c7e0e2aa79dc5992dd4c09a49e780d6604faa71b9e2219d0ea863c760f523', 'f6eea46edf7d9b055b4630baa0f6b1ad86c09d858a981815780c61f906404846', 76831667),
        None),
    'te': ('Telugu', ('te_IN-google-medium', 0, 'CC BY-SA 4.0', 'fee5f3cb88cb8658172b27e06e931da20fe4edb6b82138dbb9f3c3ccba7316d0', 'f318848e8a58054258e7e7e106662c57a59311d23650ce884bd80924a6d86ff8', 76829619),
        None),
    'ne': ('Nepal', None,
        ('ne_NP-chitwan-medium', 0, 'CC0', '093c497b0cbe9385bb3af2f2cf3fbc400fe1e07803b2ab43e369c49991ba7e82', '809d4d4b8656e85d9cb3aa48c716f3459e2c585609a22918558f2367e627e7b3', 63221984)),
    'ar': ('Ả Rập', None,
        ('ar_JO-clartts-medium', 0, 'CC BY 4.0', '51b34b7b88800a6c76ec6e7ea9a6f968b7c8a76803ca7cf4410b0fc801bc8a09', '45a33261eefcb92547bda8a2dd3b3071dc3be1b55a9bdaed266a0dd2deb189bd', 63221984)),
    'fa': ('Ba Tư', None,
        ('fa_IR-amir-medium', 0, 'CC0', 'e8c2f4c8381bec787bec81cedf6d0b32ddeb5eaeb136cc1c554014614eefe443', 'fd8f253ea8b1233416d13fecc224ac72aede19e6eaf10a8ec9002dae46969130', 63221984)),
    'ca': ('Catalan', ('ca_ES-upc_ona-medium', 0, 'CC BY-SA 3.0 ES', 'd210b23fe4752d116136c34c47fe4777ddb78d79dd5076a50a483034d5df0e1d', 'b3c310d1a0dacf092ffdf3f2fd7b797ce18d33ebe70e34cf9033a91c9053741d', 63221984),
        None),
    'kk': ('Kazakh', ('kk_KZ-issai-high', 2, 'CC BY 4.0', '4dee767c893e8535da821447d12cb030e3569e11254c14030a1da5d8b2222c16', 'eb145ac8712b87beda9f0266e95b98cad76acce89d4626cd8b1408234e9842f0', 127864258),
        ('kk_KZ-issai-high', 0, 'CC BY 4.0', '4dee767c893e8535da821447d12cb030e3569e11254c14030a1da5d8b2222c16', 'eb145ac8712b87beda9f0266e95b98cad76acce89d4626cd8b1408234e9842f0', 127864258)),
    'sq': ('Albania', None,
        ('sq_AL-edon-medium', 0, 'CC0', 'd919777edf1c22d4cd34a34eae4f2e41fd5d3882c0d778d5c90b1832a079b912', '16aebd81e968327c28410916437e69939d7c3000bf3945717619e1a4d943d839', 63221984)),
}
SUPERTONIC, KOKORO = 'supertonic', 'kokoro'
GOI_GIONG = {     # gói nhiều ngôn ngữ, chạy bằng sherpa-onnx có sẵn trong bộ nghe
    SUPERTONIC: (SHERPA+'tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2', '82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427', 128774318, 'mã MIT, mô hình OpenRAIL-M'),
    KOKORO: (SHERPA+'tts-models/kokoro-int8-multi-lang-v1_1.tar.bz2', '6ea79a9e7384721688b715d0fd4075a057559ca98e82b17760ead993918c777c', 147082503, 'Apache 2.0')}
GOI_GIONG_NN = {'zh': ('Trung', KOKORO), 'ja': ('Nhật', SUPERTONIC), 'ko': ('Hàn', SUPERTONIC), 'id': ('Indonesia', SUPERTONIC), 'tr': ('Thổ Nhĩ Kỳ', SUPERTONIC), 'da': ('Đan Mạch', SUPERTONIC),
                'hr': ('Croatia', SUPERTONIC), 'sl': ('Slovenia', SUPERTONIC), 'et': ('Estonia', SUPERTONIC), 'lv': ('Latvia', SUPERTONIC), 'lt': ('Litva', SUPERTONIC)}
NGUOI_DOC = {SUPERTONIC: (0, 5), KOKORO: (3, 58)}      # (nữ, nam) trong từng gói
CHUA_CO = {'th': 'Thái: giọng Piper cấm kinh doanh', 'ms': 'Mã Lai', 'tl': 'Philippines', 'km': 'Khmer', 'lo': 'Lào', 'my': 'Miến Điện', 'he': 'Do Thái: giấy phép không rõ', 'ur': 'Urdu: chưa rõ giọng nền', 'sr': 'Serbia: cấm kinh doanh'}
PIPER_BAN = '8d2c956a41f53fda9e69322732b123196795ab29'      # cùng bản kho giọng mà app/tai_giong.py đang khóa


def _ten_ma(n): n = str(n or '').lower().replace('_', '-').split('-')[0]; return {'nb': 'no', 'nn': 'no', 'yue': 'zh', 'in': 'id', 'iw': 'he', 'fil': 'tl'}.get(n, n)


def _giong_piper(n, phai):
    g = GIONG_NN[n]; return g[1 if phai == 'nu' else 2] or g[1] or g[2]


def trang_thai_giong(n):
    """{co: đọc được ngay, ten, tai_mb: phải tải thêm bao nhiêu, giay_phep}; không có giọng nào dùng được thì tai_mb = None."""
    n = _ten_ma(n)
    if n == 'vi':
        import giong_noi; return {'co': giong_noi.co_giong(), 'ten': 'Việt', 'tai_mb': 85, 'giay_phep': 'CC BY 4.0'}
    if n in GIONG_NN:
        ds = {g[0]: g for g in GIONG_NN[n][1:] if g}; thieu = [g for t, g in ds.items() if not _co([f'giong/{t}.onnx', f'giong/{t}.onnx.json'])]; may = _co(['giong/xong_'+HE])
        return {'co': may and len(thieu) < len(ds), 'ten': GIONG_NN[n][0], 'tai_mb': round(sum(g[5] for g in thieu)/1e6)+(0 if may else 25), 'giay_phep': ', '.join(sorted({g[2] for g in ds.values()}))}
    if n in GOI_GIONG_NN:
        t, g = GOI_GIONG_NN[n]; co = _co([f'giong_{g}/xong']); return {'co': co and _co(_can('app')['goi']), 'ten': t, 'tai_mb': 0 if co else round(GOI_GIONG[g][2]/1e6), 'giay_phep': GOI_GIONG[g][3], **({'dieu_kien': 'Khi đăng video phải ghi rõ giọng đọc do máy tạo'} if g == SUPERTONIC else {})}
    return {'co': False, 'ten': CHUA_CO.get(n, n), 'tai_mb': None, 'giay_phep': None}


def tai_giong(n):
    """Tải giọng đọc của một ngôn ngữ (tiếng Việt do app/tai_giong.py lo)."""
    n = _ten_ma(n)
    def khi(t, dai): return lambda k: bao(buoc='Tải giọng đọc', phan=round(min(.99, k/dai), 2), chu=t)
    if n in GIONG_NN:
        sys.path.append(os.path.join(O_DAY, '..', 'app')); import tai_giong as T
        if not _co(['giong/xong_'+HE, 'giong/libtashkeel_model.ort']):      # Piper kèm bảng âm của mọi ngôn ngữ, cùng gói và cùng mã kiểm tra với app
            u, m = T.GIONG_TAI[HE]; w = kho('tam', u.rsplit('/', 1)[1]); os.makedirs(kho('tam'), exist_ok=True)
            with open(w, 'wb') as f: f.write(T.tai_dung(u, m, w+'.goc'))
            d = kho('giong'); os.makedirs(d, exist_ok=True); chay = T.GIONG_CHAY[HE]      # libtashkeel_model.ort (MIT) thêm dấu nguyên âm cho tiếng Ả Rập, thiếu thì Piper sập
            def ten(t):
                t = t.removeprefix('./').removeprefix('piper/'); return chay.get(t) or (t if t.startswith('espeak-ng-data/') or t == 'libtashkeel_model.ort' else None)
            if w.endswith('.zip'):
                with zipfile.ZipFile(w) as z: _giai(d, ((ten(i.filename), lambda i=i: z.read(i)) for i in z.infolist() if not i.is_dir() and ten(i.filename)))
            else: _tar(w, d, ten); os.chmod(os.path.join(d, 'piper'), 0o755)
            for t in ('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll') if WIN else ():
                for g in (os.environ.get('NTV_GIONG'), os.path.join(O_DAY, '..', 'bo_chay', 'giong'), os.path.dirname(sys.executable)):
                    if g and os.path.isfile(os.path.join(g, t)): shutil.copyfile(os.path.join(g, t), os.path.join(d, t)); break
            open(os.path.join(d, 'xong_'+HE), 'w').close(); shutil.rmtree(kho('tam'), ignore_errors=True)
        for g in {x[0]: x for x in GIONG_NN[n][1:] if x}.values():
            v, ng, muc = g[0].split('-'); u = f'{HF}rhasspy/piper-voices/resolve/{PIPER_BAN}/{v.split("_")[0]}/{v}/{ng}/{muc}/{g[0]}.onnx'; p = kho('giong', g[0]+'.onnx')
            if _co([f'giong/{g[0]}.onnx.json']): continue
            _tai(u, p, g[3], g[5], khi(g[0], g[5])); goc = p+'.json.goc'
            _tai_nho(u+'.json', goc, g[4])
            with open(goc, encoding='utf-8') as f: c = json.load(f)
            c['phoneme_id_map'] = {k: x for k, x in c['phoneme_id_map'].items() if len(k) == 1}      # bản Piper này chỉ nhận ký hiệu một chữ, như app/tai_giong.py
            with open(p+'.json.dang', 'w', encoding='utf-8') as f: json.dump(c, f, ensure_ascii=False)
            os.replace(p+'.json.dang', p+'.json'); os.remove(goc)
    elif n in GOI_GIONG_NN:
        g = GOI_GIONG_NN[n][1]; u, m, dai, _ = GOI_GIONG[g]
        if not _co([f'giong_{g}/xong']):
            w = _tai(u, kho('tam', u.rsplit('/', 1)[1]), m, dai, khi(g, dai)); d = kho(f'giong_{g}.dang'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            _tar(w, d, lambda t: t.split('/', 1)[-1]); open(os.path.join(d, 'xong'), 'w').close(); shutil.rmtree(kho('giong_'+g), ignore_errors=True); os.replace(d, kho('giong_'+g)); os.remove(w)
    elif n != 'vi': raise LoiTieng(f'Chưa có giọng đọc nào dùng được cho tiếng này ({CHUA_CO.get(n, n)}). Phim vẫn làm được, lời hiện thành phụ đề')
    bao(buoc='Xong', phan=1)


def _tai_nho(u, tep, ma):
    for lan in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'cover-tieng'}), timeout=60) as r: d = r.read()
            if hashlib.sha256(d).hexdigest() != ma: raise LoiTieng(f'Sai mã kiểm tra: {os.path.basename(tep)}')
            with open(tep, 'wb') as f: f.write(d)
            return
        except OSError as e: loi = e; time.sleep(min(60, 5*2**lan))
    raise LoiTieng(f'Không tải được {os.path.basename(tep)}: {loi}')


_goi_doc = {}


def _doc_tho(chu, n, phai, toc):
    """Đọc bằng giọng gốc của ngôn ngữ n. Trả về (mảng một kênh, hz)."""
    if n in GIONG_NN:
        import giong_noi as G
        g = _giong_piper(n, phai); d = kho('giong')
        if not _co(['giong/xong_'+HE, f'giong/{g[0]}.onnx.json']):
            g = next((x for x in GIONG_NN[n][1:] if x and _co([f'giong/{x[0]}.onnx.json'])), None)
            if not g or not _co(['giong/xong_'+HE]): raise LoiTieng(f'Chưa tải giọng đọc tiếng {GIONG_NN[n][0]}')
        ra = f'tam_{os.getpid()}_{time.time_ns()}.wav'; k = {'creationflags': 0x08000000} if WIN else {}
        # Đứng trong thư mục giọng, đường dẫn tương đối không dấu, chữ gửi dạng \uXXXX: Piper trên Windows hỏng với đường dẫn có dấu.
        r = subprocess.run([os.path.join(d, 'piper.exe' if WIN else 'piper'), '--model', g[0]+'.onnx', '--config', g[0]+'.onnx.json', '--espeak_data', 'espeak-ng-data', '--json-input', '--sentence_silence', '0.15',
                            '--noise_scale', '0.5', '--noise_w', '0.333', '--length_scale', f'{1/toc:.4f}', '--output_dir', '.'], cwd=d, timeout=180, capture_output=True,
                           input=json.dumps({'text': chu, 'output_file': ra, **({'speaker_id': g[1]} if _nhieu_nguoi(os.path.join(d, g[0]+'.onnx.json')) else {})}).encode('ascii')+b'\n', **k)
        p = os.path.join(d, ra)
        try:
            if r.returncode or not os.path.isfile(p): raise LoiTieng('Bộ đọc không chạy: '+r.stderr.decode('utf-8', 'replace').strip()[-200:])
            return G._doc_wav(p), _hz(p)
        finally:
            if os.path.isfile(p): os.remove(p)
    if n in GOI_GIONG_NN:
        g = GOI_GIONG_NN[n][1]; d = lambda t: tim(f'giong_{g}/{t}'); S = _nap('sherpa_onnx')
        if not _co([f'giong_{g}/xong']): raise LoiTieng(f'Chưa tải giọng đọc tiếng {GOI_GIONG_NN[n][0]}')
        if g not in _goi_doc:
            m = S.OfflineTtsModelConfig(num_threads=LUONG, provider='cpu')
            if g == SUPERTONIC: m.supertonic = S.OfflineTtsSupertonicModelConfig(d('duration_predictor.int8.onnx'), d('text_encoder.int8.onnx'), d('vector_estimator.int8.onnx'), d('vocoder.int8.onnx'), d('tts.json'), d('unicode_indexer.bin'), d('voice.bin'))
            else: m.kokoro = S.OfflineTtsKokoroModelConfig(model=d('model.int8.onnx'), voices=d('voices.bin'), tokens=d('tokens.txt'), data_dir=kho('giong_'+g, 'espeak-ng-data'), dict_dir=kho('giong_'+g, 'dict'), lexicon=d('lexicon-us-en.txt')+','+d('lexicon-zh.txt'))
            c = S.OfflineTtsConfig(model=m, max_num_sentences=1)
            if g == KOKORO: c.rule_fsts = ','.join(d(t) for t in ('date-zh.fst', 'phone-zh.fst', 'number-zh.fst'))
            _goi_doc[g] = S.OfflineTts(c)
        c = S.GenerationConfig(); c.sid = NGUOI_DOC[g][0 if phai == 'nu' else 1]; c.speed = float(toc)
        if g == SUPERTONIC: c.extra = {'lang': n}; c.num_steps = 8
        a = _goi_doc[g].generate(chu, c); x = np.asarray(a.samples, np.float64)
        if not len(x): raise LoiTieng('Bộ đọc không ra tiếng')
        return x, a.sample_rate
    raise LoiTieng(f'Chưa có giọng đọc nào dùng được cho tiếng này ({CHUA_CO.get(n, n)})')


def _nhieu_nguoi(p):
    with open(p, encoding='utf-8') as f: return json.load(f).get('num_speakers', 1) > 1      # mô hình một người mà nhận số người đọc thì Piper sập


def _hz(p):
    with wave.open(p) as w: return w.getframerate()


def doc_cau(chu, ngon_ngu, ra, dai=None, giong='nu', phai=None, cao=0.):
    """Đọc một câu ra WAV 48 kHz. dai: số giây câu gốc chiếm trong video, câu đọc ra sẽ dài đúng bằng đó khi có thể.
    giong: tên giọng nhân vật trong giong_noi.GIONG; phai: 'nu' hoặc 'nam', chọn người đọc gốc, thiếu thì suy từ giọng.
    Trả về {dai: giây có tiếng, toc: đã đọc nhanh hơn bình thường mấy lần, vua: có lọt trong dai không, tran: dài quá mấy giây, chu_vua: nên viết khoảng bao nhiêu chữ cái}."""
    import giong_noi as G
    from fractions import Fraction
    from scipy.signal import resample_poly
    n = _ten_ma(ngon_ngu); g = G.chon_giong(giong); phai = phai or ('nu' if g['f0'] >= 175 else 'nam'); chu = ' '.join(str(chu).split())[:1000]
    if not re.search(r'\w', chu): raise ValueError('Câu không có chữ nào để đọc')
    def tho(k):
        """Đọc thô nhanh gấp k lần: [(mảng 22 kHz, dấu cuối câu, số tiếng)]."""
        if n == 'vi':
            cau = G.chuan_chu(chu)
            with G._khoa: ds = G._goi_piper([c.capitalize()+'.' for c, _ in cau])
            return [(G._cat_lang(x, G.HZ_GOC), d, len(c.split())) for x, (c, d) in zip(ds, cau)], 1.
        may = min(1.3, max(.85, k*g['toc'])); x, hz = _doc_tho(chu, n, phai, may)
        if hz != G.HZ_GOC: q = Fraction(G.HZ_GOC, hz); x = resample_poly(x, q.numerator, q.denominator)
        x = G._cat_lang(x, G.HZ_GOC); f, co = G._cao_do(x, G.HZ_GOC, 60., 400.)
        # Phần đổi giọng của app dò cao độ từ 100 Hz trở lên. Giọng nam thấp hơn thế: cho chạy nhanh gấp rưỡi trước, rồi kéo chậm và hạ cỡ họng lại đúng bằng ấy.
        nhanh[0] = 1.5 if co.any() and np.median(f[co]) < 150 else 1.
        return [(resample_poly(x, 2, 3) if nhanh[0] > 1 else x, '.', 9)], may/g['toc']
    nhanh = [1.]
    def dung(ds, may, k):
        """Mang giọng nhân vật, chỉnh nốt tốc độ cho đúng k lần."""
        r = []
        for i, (x, d, t) in enumerate(ds):
            if i: r.append(np.zeros(int(g['nghi']/k*G.HZ)))
            r.append(G._cat_lang(G.doi_giong(x, {**g, 'co': g['co']/nhanh[0]}, cao, k/may/nhanh[0], d, t), G.HZ))
        return G._deu(np.concatenate(r))
    ds, may = tho(1.)
    if not ds: raise ValueError('Câu không có chữ nào để đọc')
    x = dung(ds, may, 1.); d0 = len(x)/G.HZ; toc = 1.
    if dai:
        dai = max(.3, float(dai)); gap = lambda: min(1.5, max(.8, toc*len(x)/G.HZ/(dai-.03)))
        if abs(gap()-1) > .12 and n != 'vi': toc = gap(); ds, may = tho(toc); x = dung(ds, may, toc)      # lệch nhiều thì đọc lại cho tự nhiên, lệch ít thì chỉ co giãn
        for _ in range(3):
            k = gap()
            if abs(k/toc-1) < .008: break
            toc = k; x = dung(ds, may, toc)
    co = len(x)/G.HZ; tran = max(0., co-dai) if dai else 0.
    if dai and co < dai: x = np.concatenate([x, np.zeros(int(round(dai*G.HZ))-len(x))])      # đọc chậm hơn 0,8 lần nghe lè nhè, phần còn lại để lặng
    G._ghi(ra, x)
    return {'dai': round(co, 3), 'tu_nhien': round(d0, 3), 'toc': round(toc, 3), 'vua': tran <= .05, 'tran': round(tran, 3), 'chu_vua': max(1, int(len(chu)*dai*1.15/d0)) if dai else len(chu)}


def main(a):
    lay = lambda t, md=None: a[a.index(t)+1] if t in a[:-1] else md
    if a[:1] == ['--kiem']: return print(json.dumps(kiem(), ensure_ascii=False))
    if a[:1] == ['--tai']: return tai_bo_nghe(a[1] if len(a) > 1 else 'vua')
    if a[:1] == ['--tai_giong'] and len(a) > 1: return tai_giong(a[1])
    if a[:1] == ['--doc'] and len(a) >= 4: return print(json.dumps(doc_cau(a[2], a[1], a[3], float(a[4]) if len(a) > 4 else None, a[5] if len(a) > 5 else 'nu'), ensure_ascii=False))
    if len(a) < 2 or a[0].startswith('--'): sys.exit(__doc__)
    muc, quyen, so = lay('--muc', 'vua'), lay('--quyen', 'nguoi_khac'), lay('--so_nguoi', '0')
    if muc not in (*NGHE, 'app') or lay('--tach') not in (None, 'spleeter', 'uvr') or quyen not in ('cua_toi', 'nguoi_khac') or not so.isdigit(): raise LoiTieng('Tuỳ chọn không đúng')
    mo_tieng(a[0], a[1], muc, quyen, lay('--ngon_ngu'), int(so), lay('--tach'))


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8', errors='replace')
    try: main(sys.argv[1:])
    except (LoiTieng, ValueError) as e: bao(loi=str(e)); sys.exit(1)
    except MemoryError: bao(loi='Máy hết bộ nhớ. Thử mức nghe nhẹ hơn hoặc cắt video ngắn lại'); sys.exit(1)
    except Exception as e:
        import traceback; traceback.print_exc(); bao(loi=f'Mổ tiếng bị hỏng giữa chừng ({type(e).__name__})', chi_tiet=str(e)[:300]); sys.exit(1)
