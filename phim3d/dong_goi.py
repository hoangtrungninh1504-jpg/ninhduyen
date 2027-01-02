#!/usr/bin/env python3
"""Đóng gói app thành NTVRenderVideoGame.zip rồi mở lại để kiểm tra.

    python dong_goi.py [--ra <tệp .zip>]                    gói nhẹ, app tự tải phần còn thiếu
    python dong_goi.py --bo_chay <thư mục> [--ra <tệp .zip>]  gói đầy đủ cho Windows, kèm Node, Python,
                                                            Blender, ffmpeg, giọng đọc do gop_bo_chay.py tạo ra

Thêm --dung_san <python có bpy> để dựng sẵn bối cảnh và nhân vật vào .kho_dem/, lần làm phim đầu tiên trên
máy người dùng khỏi phải dựng lại từ đầu.

Chỉ dùng thư viện chuẩn. Thoát 0 khi gói đạt, 1 khi có lỗi (không để lại gói hỏng).
"""
import argparse
import datetime
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

TEN = "NTVRenderVideoGame"
BAT = TEN + ".bat"
THU_MUC = ["app", "nguon", "anh", "do_san"]
BAT_BUOC = [
    BAT, "DOC_TRUOC.txt",
    "app/server.mjs", "app/viec.mjs", "app/phim_dai.mjs", "app/ma_viec.mjs", "nguon/tieng_dai.py", "app/claude.mjs", "app/kho.mjs", "app/moi_truong.mjs",
    "app/tien_trinh.mjs", "app/xem_thu.mjs", "app/ve_nhanh.mjs", "app/canh_nhanh.mjs", "app/tu_tao.mjs", "app/nan_mau.mjs", "app/mau_san.mjs", "app/kho_tai_nguyen.mjs", "app/dong_tac_kho.mjs", "app/dong_tac_san.json", "app/am_thanh.mjs", "app/hau_ky.mjs", "app/chay_canh.py", "app/thu_eevee.py", "app/tai_giong.py",
    "app/HUONG_DAN_CLAUDE.md", "app/DAO_DIEN.md", "app/TRA_CUU.md", "app/DIEN_VIEN.md", "app/chay.sh",
    "app/thu_vien.mjs", "app/web/index.html", "app/web/dang_mo.html", "app/web/logo.png",
    *(f"app/web/css/{t}.css" for t in ("chung", "lam_phim", "dang_ve", "phan_canh", "thu_vien", "phong_chieu", "kho", "cai_dat", "cover", "man_hep", "lam_phim_hai_cot")),
    *(f"app/web/js/{t}.js" for t in ("nen", "app", "api", "trang_thai", "chung", "tuy_chon", "lam_phim", "dang_ve", "phan_canh", "thu_vien", "phong_chieu", "kho", "dong_tac", "xuong", "nan", "cai_dat", "card", "mo_app", "cover", "cong_cu", "dang_mo", "tach_giong")),
    "app/mo_app.mjs", "app/cua_so.mjs", "app/tro_app.mjs", "app/ban_cu.mjs", "app/loi_tat.mjs", "app/powershell.mjs",
    "app/web/logo.ico", "app/chu_mo/khoi_dong.txt", "app/chu_mo/thieu_node.txt", "app/chu_mo/dang_cai_node.txt",
    "app/chu_mo/node_cu.txt", "app/chu_mo/co_loi.txt", "app/chu_mo/giai_nen.txt", "app/chu_mo/nhan_phim.txt", "app/chu_mo/duong_dan_dai.txt",
    "app/web3d/ve.html", "app/web3d/ve.js", "app/web3d/hieu_ung.js", "nguon/hieu_ung.py", "nguon/lai_xe.py", "nguon/cho_re.py", "nguon/do_roi.py", "nguon/thoi_tiet.py", "nguon/xuat_nhanh.py",
    "nguon/dien_vien.py", "nguon/len_xe.py", "nguon/mau_xe.py", "nguon/chinh_xe.py", "nguon/xe_hai_banh.py", "nguon/xe_uu_tien.py", "nguon/xe_di_xa.py", "nguon/xe_quai.py", "nguon/xe_quai.npz", "nguon/xe_quai_mau.py", *(f"nguon/xe_quai_{k}.npz" for k in ("buyt", "ham_doc", "cop", "bac_do")), "nguon/khoang_xe.py", "nguon/bu_sang.py", "nguon/xuong.py", "nguon/nv_ghep.py", "nguon/kho_nv.py", "nguon/nguoi.py", "nguon/con_vat.py", "nguon/con_can.py", "nguon/con_nho.py", "nguon/vay_thu.py", "nguon/con_bien.py", "nguon/chan_phu.py", "nguon/may_moc.py", "nguon/dong_tac.py", "nguon/dong_tac_chay.py", "nguon/dong_tac_ngoai.py", "nguon/nhay_mua.py", "nguon/hat.py", "nguon/tuong_tac.py", "nguon/doi_thuong.py", "nguon/cam_xuc_than.py", "nguon/net_mat.py", "nguon/thu_vien_dt.py",
    "nguon/chung.py", "nguon/thu.py", "nguon/phim.py", "nguon/duong_rung.py",
    "nguon/thanh_pho.py", "nguon/xe_song.py", "nguon/kho_dem.py", "nguon/kho_tinh.py", "nguon/phong.py",
    "nguon/tu_tao_nv.py", "nguon/nan_mau.py", "nguon/xe_nan.py", "nguon/nv_tep.py", "nguon/tu_tao_bc.py", "nguon/do_vat.py", "nguon/phan_canh.py", "nguon/may_quay.py", "nguon/chuyen_canh.py", "nguon/cat_may.py", "nguon/bc_chung.py", "nguon/mat_san.py", "nguon/bien.py", "nguon/cover_hinh.py", "nguon/cover_tieng.py", "nguon/cover_cham.py", "nguon/cover_dong_tac.py", "app/web/phong/be-vietnam-pro-bold.ttf", "nguon/tuy_chon_nv.json", "nguon/tuy_chon_dv.json", "nguon/tuy_chon_nguoi.json", "nguon/tuy_chon_con_vat.json", "nguon/tuy_chon_may_moc.json", "nguon/tuy_chon_bc.json",
    "nguon/am_thanh.py", "nguon/nhac_phim.py", "nguon/hat_phim.py", "nguon/mau_nhac.bin", "nguon/mau_nhac_giay_phep.txt", "nguon/giong_noi.py", "nguon/giong_can.json", "nguon/tuy_chon_am.json",
    "anh/ho.png", "anh/te.png", "app/do_san.mjs", "nguon/do_san.py", "do_san/do_san.json",
    "app/ben_vung.mjs", "app/anh_nho.mjs", "app/khoi_phuc.mjs", "app/nhat_ky.mjs", "app/ho_tro.mjs", "app/o_dia.mjs", "app/con_sot.mjs", "app/mot_app.mjs", "app/nap_dan.mjs",
    "app/khong_dung.mjs", "app/gio_thuc.mjs", "app/giu_thuc.mjs", "app/giu_thuc.py", "app/canh_cha.py", "app/canh_con.mjs", "app/canh_con.py", "app/canh_con_linux.mjs", "app/card.mjs", "app/khoa_nang.mjs", "app/do_card.py", "app/mau/1_ruot_duoi.py",
    "app/cover.mjs", "app/cover_viet.mjs", "app/cover_diem.mjs", "app/cover_tai.mjs", "app/tach_giong.mjs", "app/cover_do.py", "app/cover_ai.py", "app/cover_bung.py",
    # giao diện ghép tên các ảnh này lúc chạy nên không dò được từ mã; ảnh của mẫu tạo sẵn thì anh_mau() lo
    "app/web/hinh/khung.jpg", *(f"app/web/hinh/nv-{t}.webp" for t in ("ho", "te", "sau", "soi", "gio", "lam_lam", "bac_buyt", "cuu_hoa", "dom_dom", "ben_ut", "xe_may", "xe_dap", "canh_sat", "cuu_thuong", "may_xuc", "tau_hoa", "may_bay", "thuyen", "quai_thu", "quai_buyt", "quai_ham_doc", "quai_cop", "quai_bac_do")),
    *(f"app/web/hinh/bc-{t}.jpg" for t in ("rung", "pho")), *(f"app/web/hinh/hu-{t}.jpg" for t in ("nhe", "vua", "ruc_ro")),
]
BO_CHAY_BAT_BUOC = ["bo_chay/node/node.exe", "bo_chay/python/python.exe", "bo_chay/ffmpeg/ffmpeg.exe",
                    # bắt buộc theo giấy phép GPL: phải đi cùng gói
                    "bo_chay/ffmpeg/giay_phep/GPL-3.0.txt", "bo_chay/ffmpeg/giay_phep/DOC_GIAY_PHEP.txt",
                    "bo_chay/python/giay_phep_blender/GPL-3.0.txt", "bo_chay/python/giay_phep_blender/DOC_GIAY_PHEP.txt",
                    *("bo_chay/giong/" + t for t in (
                        "piper.exe", "espeak-ng.dll", "onnxruntime.dll", "piper_phonemize.dll",
                        "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll",
                        "vi_VN-vais1000-medium.onnx", "vi_VN-vais1000-medium.onnx.json", "en_US-ljspeech-medium.onnx", "en_US-ljspeech-medium.onnx.json",
                        "espeak-ng-data/vi_dict", "espeak-ng-data/phontab",
                        # bắt buộc theo giấy phép: phải đi cùng gói
                        "giay_phep/DOC_GIAY_PHEP.txt", "giay_phep/piper.txt", "giay_phep/onnxruntime.txt", "giay_phep/espeak-ng-COPYING.txt"))]
BO_THU_MUC = {"du_an", "tu_tao", "kho_am", "kho_tn", "phim", "__pycache__", "node_modules", "cache", "tmp", "temp",
              "tam", "anh_giao_dien", "test", "tests", "test-results", "coverage", "venv"}
BO_DUOI = {".blend", ".pyc", ".pyo", ".log", ".tmp", ".bak", ".zip", ".mp4", ".part"}
DUOI_CHU = {".py", ".mjs", ".cjs", ".js", ".json", ".html", ".css", ".txt", ".md", ".bat",
            ".cmd", ".ps1", ".sh", ".svg", ".toml", ".yml", ".yaml", ".csv", ".vbs"}

DUONG_DAN = re.compile(
    rb"(?<![\w.%}])/(?:home|Users)/[A-Za-z0-9][\w.-]*/|(?<![\w.%}])/root/[\w.]|/tmp/claude"
    rb"|(?<![A-Za-z])[A-Za-z]:(?:\\\\?|/)Users(?:\\\\?|/)[A-Za-z0-9]")
THU_DIEN_TU = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.([A-Za-z]{2,24})\b")
DUOI_KHONG_PHAI_THU = {b"png", b"jpg", b"jpeg", b"svg", b"webp", b"gif", b"js", b"mjs", b"css"}
MA_BI_MAT = re.compile(
    rb"sk-ant-[\w-]{8,}|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}"
    rb"|\bAKIA[0-9A-Z]{16}\b|\bAIza[\w-]{35}|\bxox[abprs]-[\w-]{10,}|\bhf_[A-Za-z0-9]{30,}"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----|\beyJ[\w-]{15,}\.eyJ[\w-]{15,}\.")
NHAP_JS = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)["'](\.{1,2}/[^"'?#]+)["']""")
NHAP_GOI = re.compile(r"""^[ \t]*(?:import\s*|(?:import|export)\b[\w\s{},*$]*?\bfrom\s*)["']([^"'./#][^"']*)["']""", re.M)
TEP_WEB = re.compile(r"""\b(?:src|href)\s*=\s*["']([^"'?#]+)|\burl\(\s*["']?([^"')?#]+)""", re.I)
# Thư mục ảnh thử trong mã nguồn: bản đóng gói dùng ./thu/ thay cho đường dẫn máy dựng.
THU_MUC_THU = re.compile(rb"""(["'])/tmp/claude-[^"'\s]*?/([\w-]+)/?\1""")
TEN_CAM = re.compile(r'[<>:"|?*\\\x00-\x1f]|[. ]$|^(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|$)', re.I)


class LoiDongGoi(Exception):
    def __init__(self, cac_loi):
        super().__init__("\n".join(cac_loi))
        self.cac_loi = cac_loi


def bi_bo(ten, la_thu_muc):
    if ten.startswith(".") or ten.endswith("~") or ten in ("Thumbs.db", "desktop.ini"):
        return True
    if la_thu_muc:
        return ten.lower() in BO_THU_MUC
    return bool(re.search(r"\.blend\d*$", ten, re.I)) or Path(ten).suffix.lower() in BO_DUOI


def gom_tep(goc):
    """Trả về (các đường dẫn tương đối sẽ đóng gói, các mục bị bỏ)."""
    lay, bo = [BAT, "DOC_TRUOC.txt"], []
    for tm in THU_MUC:
        for cha, con, tep in os.walk(goc / tm):
            for t in sorted(con):
                if bi_bo(t, True):
                    bo.append((Path(cha) / t).relative_to(goc).as_posix() + "/")
                elif (Path(cha) / t).is_symlink():
                    raise LoiDongGoi([f"Không đóng gói liên kết: {Path(cha) / t}"])
            con[:] = sorted(t for t in con if not bi_bo(t, True))
            for t in sorted(tep):
                p = Path(cha) / t
                rel = p.relative_to(goc).as_posix()
                if bi_bo(t, False):
                    bo.append(rel)
                elif p.is_symlink():
                    raise LoiDongGoi([f"Không đóng gói liên kết: {rel}"])
                else:
                    lay.append(rel)
    return lay, bo


def gom_bo_chay(bo_chay):
    """Các tệp của bộ chạy: {đường dẫn trong gói: tệp thật}. Giữ nguyên hết, chỉ bỏ bộ nhớ đệm Python."""
    lay = {}
    for cha, con, tep in os.walk(bo_chay):
        con[:] = sorted(t for t in con if t != "__pycache__")
        for t in sorted(tep):
            p = Path(cha) / t
            rel = "bo_chay/" + p.relative_to(bo_chay).as_posix()
            if p.is_symlink():
                raise LoiDongGoi([f"Không đóng gói liên kết: {rel}"])
            lay[rel] = p
    thieu = [t for t in BO_CHAY_BAT_BUOC if t not in lay or not lay[t].stat().st_size]
    if thieu:
        raise LoiDongGoi([f"Bộ chạy thiếu tệp: {t}" for t in thieu])
    return lay


def dung_kho_dem(goc, tep, python, tam):
    """Dựng sẵn kho đệm từ đúng mã nguồn sẽ nằm trong gói (khoá của kho băm từ mã đó): {đường dẫn trong gói: tệp thật}."""
    for rel in tep:
        if rel.startswith("nguon/"):
            (tam / rel).parent.mkdir(parents=True, exist_ok=True)
            (tam / rel).write_bytes(chuan_hoa(rel, (goc / rel).read_bytes()))
    if not (tam / "nguon/kho_dem.py").is_file():
        raise LoiDongGoi(["Không có nguon/kho_dem.py để dựng sẵn"])
    kho = tam / ".kho_dem"
    kq = subprocess.run([str(python), str(tam / "nguon/kho_dem.py"), "tat_ca"], cwd=tam,
                        env={**os.environ, "NTV_KHO_DEM": str(kho), "PYTHONUTF8": "1", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"},
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    lay = {f".kho_dem/{p.name}": p for p in sorted(kho.glob("*.blend"))} if kho.is_dir() else {}
    if kq.returncode or not lay:
        raise LoiDongGoi(["Dựng sẵn bối cảnh và nhân vật không thành công: " + " | ".join((kq.stdout + kq.stderr).strip().splitlines()[-6:])])
    print("\n".join(d for d in kq.stdout.splitlines() if "MB" in d))
    return lay


def bo_chu_png(d):
    """Bỏ phần chữ trong ảnh PNG: Blender ghi vào đó đường dẫn tệp trên máy dựng."""
    if not d.startswith(b"\x89PNG\r\n\x1a\n"):
        return d
    ra, i = [d[:8]], 8
    while i + 12 <= len(d):
        het = i + 12 + int.from_bytes(d[i:i + 4], "big")
        if d[i + 4:i + 8] not in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
            ra.append(d[i:het])
        i = het
    return b"".join(ra)


def chuan_hoa(rel, du_lieu):
    """Đưa xuống dòng về đúng hệ điều hành: .bat và tài liệu là CRLF, .sh là LF."""
    duoi = Path(rel).suffix.lower()
    if duoi in (".bat", ".cmd") or rel == "DOC_TRUOC.txt":
        du_lieu = du_lieu.removeprefix(b"\xef\xbb\xbf")
        du_lieu = du_lieu.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if rel == "DOC_TRUOC.txt":
            du_lieu = b"\xef\xbb\xbf" + du_lieu  # Notepad đời cũ cần BOM để hiện đúng dấu
    elif duoi == ".sh":
        du_lieu = du_lieu.replace(b"\r\n", b"\n")
    elif duoi == ".py":
        du_lieu = THU_MUC_THU.sub(rb"\1./thu/\2/\1", du_lieu)
    elif duoi == ".png":
        du_lieu = bo_chu_png(du_lieu)
    return du_lieu


def phien_ban(goc, ban=None):
    """Nội dung phien_ban.json: bản, ngày đóng gói, commit của mã nguồn. Dấu + ở cuối là mã có sửa chưa commit."""
    def git(*ts):
        try:
            kq = subprocess.run(["git", "-C", str(goc), *ts], capture_output=True, text=True, encoding="utf-8", errors="replace")
            return kq.stdout.strip() if kq.returncode == 0 else ""
        except OSError:
            return ""
    nay, ma = datetime.date.today(), git("rev-parse", "--short=7", "HEAD")[:7]
    return {"ban": ban or nay.strftime("%Y.%m.%d"), "ngay": nay.isoformat(), "commit": ma + ("+" if ma and git("status", "--porcelain", "--", *THU_MUC, BAT, "DOC_TRUOC.txt") else "")}


def ghi_goi(goc, dich, tep, bo_chay, ban=None):
    with zipfile.ZipFile(dich, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(f"{TEN}/phien_ban.json", json.dumps(phien_ban(goc, ban), ensure_ascii=False))
        for rel in tep:
            p = goc / rel
            tt = zipfile.ZipInfo(f"{TEN}/{rel}", max(time.localtime(p.stat().st_mtime)[:6], (1980, 1, 1, 0, 0, 0)))
            tt.create_system = 3  # để quyền chạy của .sh được giữ lại
            tt.external_attr = (0o100755 if rel.endswith(".sh") else 0o100644) << 16
            tt.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(tt, chuan_hoa(rel, p.read_bytes()))
        for rel, p in bo_chay.items():
            if rel.startswith(".kho_dem/"):  # .blend đã nén sẵn
                z.write(p, f"{TEN}/{rel}", zipfile.ZIP_STORED)
            else:
                z.write(p, f"{TEN}/{rel}", zipfile.ZIP_DEFLATED, 9)


def kiem_js(node, tep):
    kq = subprocess.run([node, "--check", str(tep)], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    if kq.returncode and tep.suffix == ".js":  # .js của trang web có thể là module
        ban_sao = tep.with_name(tep.name + ".kiem.mjs")
        shutil.copyfile(tep, ban_sao)
        kq2 = subprocess.run([node, "--check", str(ban_sao)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        ban_sao.unlink()
        if kq2.returncode == 0:
            return None
    if kq.returncode == 0:
        return None
    dong = [d for d in kq.stderr.splitlines() if d.strip()]
    return next((d for d in dong if "Error" in d), dong[0] if dong else "không rõ lỗi")


def co_trong_ban_do(z, co, ten):
    """Trang web3d được gọi thư viện theo tên nếu ve.html chỉ tên đó tới một tệp có trong gói."""
    m = re.search(r"""<script[^>]*type=["']importmap["'][^>]*>(.*?)</script>""", z.read(f"{TEN}/app/web3d/ve.html").decode("utf-8"), re.S)
    ban_do = json.loads(m.group(1)).get("imports", {}) if m else {}
    khop = [(k, v) for k, v in ban_do.items() if ten == k or (k.endswith("/") and ten.startswith(k))]
    return any(posixpath.normpath(posixpath.join("app/web3d", v.lstrip("/"), ten[len(k):])) in co for k, v in khop)


def anh_mau(z, co):
    """Ảnh của các mẫu tạo sẵn và cảnh mẫu: trang ghép tên ảnh từ mã mẫu lúc chạy."""
    doc = lambda t: z.read(f"{TEN}/{t}").decode("utf-8") if t in co else ""
    ra = {f"app/web/hinh/mau-{a}.jpg" for a in re.findall(r"\{ t: '[^']*', a: '([a-z-]+)'", doc("app/web/js/lam_phim.js"))}
    for tep, dau, duoi in (("nv", "nv", "webp"), ("dv", "nv", "webp"), ("bc", "bc", "jpg")):
        try:
            loai = json.loads(doc(f"nguon/tuy_chon_{tep}.json") or "{}").get("loai", {})
        except ValueError:
            continue  # tệp hỏng đã có bước khác báo
        ra |= {f"app/web/hinh/{dau}-{m['ma']}.{duoi}" for x in loai.values() for m in x.get("mau_san", []) if m.get("ma")}
    return sorted(ra)


def kiem_goi(dich, bo_chay):
    """Mở lại gói và kiểm từng tệp. Trả về (danh sách lỗi, số liệu)."""
    goi_ngoai = {}
    loi, dem = [], {"tep": 0, "bo_chay": 0, "py": 0, "js": 0}
    node = shutil.which("node")
    with zipfile.ZipFile(dich) as z, tempfile.TemporaryDirectory(prefix="ntv_goi_") as tam:
        hong = z.testzip()
        if hong:
            return [f"Gói bị hỏng tại {hong}"], dem
        co, co_chay = set(), set()
        for tt in z.infolist():
            if not tt.filename.startswith(TEN + "/") or ".." in tt.filename.split("/"):
                loi.append(f"Tệp nằm ngoài thư mục {TEN}: {tt.filename}")
                continue
            rel = tt.filename[len(TEN) + 1:]
            if rel.startswith(("bo_chay/", ".kho_dem/")):
                co_chay.add(rel)  # phần mềm của bên khác, chỉ kiểm đủ tệp và tên
                continue
            co.add(rel)
            if any(bi_bo(m, True) for m in rel.split("/")[:-1]) or bi_bo(rel.split("/")[-1], False):
                loi.append(f"Tệp không được có trong gói: {rel}")
            if rel.endswith(".sh") and not (tt.external_attr >> 16) & 0o111:
                loi.append(f"Thiếu quyền chạy: {rel}")
        dem["tep"], dem["bo_chay"] = len(co), len(co_chay)
        loi += [f"Gói thiếu tệp: {t}" for t in bo_chay if t not in co_chay]
        # Windows không phân biệt hoa thường và cấm một số tên.
        thuong = {}
        for rel in sorted(co | co_chay):
            if any(TEN_CAM.search(m) for m in rel.split("/")):
                loi.append(f"Tên tệp không dùng được trên Windows: {rel}")
            if thuong.setdefault(rel.lower(), rel) != rel:
                loi.append(f"Hai tệp trùng tên trên Windows: {thuong[rel.lower()]} và {rel}")
        loi += [f"Gói thiếu tệp: {t}" for t in [*BAT_BUOC, "phien_ban.json"] if t not in co]
        loi += [f"Gói thiếu ảnh của mẫu: {t}" for t in anh_mau(z, co) if t not in co]
        z.extractall(tam, [f"{TEN}/{rel}" for rel in co])
        for rel in sorted(co):
            tep = Path(tam) / TEN / rel
            d, duoi = tep.read_bytes(), tep.suffix.lower()

            def bao(ten_loi, vi_tri):
                dong = f" dòng {d.count(bytes([10]), 0, vi_tri) + 1}" if duoi in DUOI_CHU else ""
                loi.append(f"{ten_loi}: {rel}{dong}")

            # Không in nội dung khớp ra màn hình, vì nó có thể là bí mật.
            for m in DUONG_DAN.finditer(d):
                bao("Có đường dẫn riêng của máy", m.start())
            if duoi in DUOI_CHU:
                for m in MA_BI_MAT.finditer(d):
                    bao("Có mã bí mật", m.start())
                # Giấy phép phải giữ nguyên văn, kể cả thư của tác giả.
                if tep.name not in ("OFL.txt", "mau_nhac_giay_phep.txt") and not tep.name.upper().startswith("LICENSE"):
                    for m in THU_DIEN_TU.finditer(d):
                        if m.group(1).lower() not in DUOI_KHONG_PHAI_THU:
                            bao("Có địa chỉ thư điện tử", m.start())
            if duoi in (".bat", ".cmd"):
                if re.search(rb"(?<!\r)\n", d):
                    loi.append(f"Xuống dòng chưa phải CRLF: {rel}")
                # Mọi tệp mà .bat gọi tới phải có thật trong gói.
                for m in re.finditer(rb"(?:app|nguon)[\\/][\w.\\/-]+\.(?:mjs|js|py|ps1|bat|cmd)\b", d):
                    t = re.sub(r"[\\/]+", "/", m.group().decode())
                    if t not in co:
                        loi.append(f"{rel} gọi tới tệp không có: {t}")
            if duoi == ".py":
                dem["py"] += 1
                try:
                    compile(d, rel, "exec")
                except (SyntaxError, ValueError) as e:
                    loi.append(f"Lỗi cú pháp Python: {rel} dòng {getattr(e, 'lineno', '?')}: {e}")
            if duoi == ".json":  # app đọc các bảng này lúc mở, hỏng là app không mở được
                try:
                    json.loads(d.decode("utf-8"))
                except ValueError as e:
                    loi.append(f"JSON hỏng: {rel}: {e}")
            if duoi in (".html", ".css"):
                for m in TEP_WEB.finditer(d.decode("utf-8", "replace")):
                    t = (m.group(1) or m.group(2)).strip()
                    # Chỉ kiểm tệp tĩnh; đường dẫn không có đuôi là địa chỉ của máy chủ.
                    if (re.match(r"[a-z][a-z0-9+.-]*:|//", t, re.I) or "${" in t
                            or not re.search(r"\.(?:js|mjs|css|png|svg|ico|jpe?g|webp|woff2?)$", t, re.I)):
                        continue
                    if t.startswith("/"):
                        ung = ["app/web" + t, t[1:], "app" + t]
                    else:
                        ung = [posixpath.join(posixpath.dirname(rel), t)]
                    if not any(posixpath.normpath(u) in co for u in ung):
                        loi.append(f"{rel} dùng tệp không có: {t}")
            if duoi in (".mjs", ".js"):
                if node:
                    dem["js"] += 1
                    e = kiem_js(node, tep)
                    if e:
                        loi.append(f"Lỗi cú pháp JavaScript: {rel}: {e}")
                for m in NHAP_JS.finditer(d.decode("utf-8", "replace")):
                    t = posixpath.normpath(posixpath.join(posixpath.dirname(rel), m.group(1)))
                    if t not in co:
                        loi.append(f"{rel} nhập tệp không có: {t}")
                for m in NHAP_GOI.finditer(d.decode("utf-8", "replace")):
                    if node and not m.group(1).startswith("node:"):
                        if not (rel.startswith("app/web3d/") and co_trong_ban_do(z, co, m.group(1))):
                            goi_ngoai.setdefault(m.group(1), rel)
    if goi_ngoai:  # gói không kèm node_modules, nên chỉ được nhập mô-đun có sẵn của Node
        kq = subprocess.run([node, "-p", "require('module').builtinModules.join()"],
                            capture_output=True, text=True, encoding="utf-8")
        san = set(kq.stdout.strip().split(","))
        loi += [f"{rel} cần gói npm không có trong app: {t}"
                for t, rel in goi_ngoai.items() if t not in san]
    dem["node"] = bool(node)
    return list(dict.fromkeys(loi)), dem


def dong_goi(goc, ra, bo_chay=None, dung_san=None, ban=None):
    thieu = [t for t in BAT_BUOC if not (goc / t).is_file()]
    thieu += [f"{t} (tệp rỗng)" for t in BAT_BUOC if (goc / t).is_file() and not (goc / t).stat().st_size]
    if thieu:
        raise LoiDongGoi([f"Thiếu tệp bắt buộc: {t}" for t in thieu])
    tep, bo = gom_tep(goc)
    chay = gom_bo_chay(bo_chay) if bo_chay else {}
    ra.parent.mkdir(parents=True, exist_ok=True)
    tam = ra.with_name(ra.name + ".part")
    tam_kho = tempfile.TemporaryDirectory(prefix="ntv_kho_")
    try:
        if dung_san:
            chay |= dung_kho_dem(goc, tep, dung_san, Path(tam_kho.name))
        ghi_goi(goc, tam, tep, chay, ban)
        loi, dem = kiem_goi(tam, chay)
        if loi:
            raise LoiDongGoi(loi)
        os.replace(tam, ra)
    finally:
        tam.unlink(missing_ok=True)
        tam_kho.cleanup()
    dem["kho_dem"] = sum(t.startswith(".kho_dem/") for t in chay)
    dem["bo_chay"] -= dem["kho_dem"]
    return bo, dem


def main():
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="replace")
    ts = argparse.ArgumentParser(description="Đóng gói NTV Render Video Game")
    ts.add_argument("--goc", type=Path, default=Path(__file__).resolve().parent)
    ts.add_argument("--ra", type=Path, help="tệp .zip tạo ra")
    ts.add_argument("--bo_chay", type=Path, help="thư mục bo_chay của Windows, để làm gói đầy đủ")
    ts.add_argument("--dung_san", type=Path, help="python có bpy, để dựng sẵn bối cảnh và nhân vật vào gói")
    ts.add_argument("--ban", help="tên bản ghi vào phien_ban.json, mặc định là ngày đóng gói")
    a = ts.parse_args()
    goc = a.goc.resolve()
    ra = (a.ra or goc / (f"{TEN}-day-du.zip" if a.bo_chay else f"{TEN}.zip")).resolve()
    try:
        bo, dem = dong_goi(goc, ra, a.bo_chay and a.bo_chay.resolve(), a.dung_san and a.dung_san.absolute(), a.ban)
    except LoiDongGoi as e:
        print(f"KHÔNG ĐÓNG GÓI ĐƯỢC, có {len(e.cac_loi)} lỗi:", file=sys.stderr)
        for d in e.cac_loi:
            print("  - " + d, file=sys.stderr)
        if ra.is_file():
            print(f"Lưu ý: {ra} là gói cũ từ lần trước.", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"KHÔNG ĐÓNG GÓI ĐƯỢC, lỗi đọc hoặc ghi tệp: {e}\n"
              "Nếu gói cũ đang mở, hãy đóng nó rồi chạy lại.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Đã dừng, chưa tạo gói mới.", file=sys.stderr)
        return 1
    for d in bo:
        print("Bỏ qua: " + d)
    if not dem["node"]:
        print("CẢNH BÁO: máy này không có Node nên chưa kiểm cú pháp JavaScript.")
    print(f"Đạt: {dem['tep']} tệp, đã kiểm {dem['py']} tệp Python và {dem['js']} tệp JavaScript.")
    print(f"Bộ chạy kèm theo: {dem['bo_chay']} tệp." if a.bo_chay else "Gói nhẹ, không kèm bộ chạy.")
    print(f"Bối cảnh và nhân vật dựng sẵn: {dem['kho_dem']} tệp." if a.dung_san else "Chưa dựng sẵn bối cảnh và nhân vật (thêm --dung_san), lần làm phim đầu sẽ lâu hơn.")
    print(f"Gói: {ra} ({ra.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
