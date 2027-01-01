"""Kho đồ vật có sẵn: python kiem_do_san.py <thư mục do_san> [lai]. lai: dựng lại từ đầu rồi so với lưới đã cất (cần bpy). In JSON."""
import json, os, sys, tempfile
import numpy as np
NGUON = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'); sys.path.insert(0, NGUON)
import do_san, do_vat as dv
d = os.path.abspath(sys.argv[1]); ds = json.load(open(os.path.join(d, 'do_san.json'), encoding='utf-8')); loi = []
def sai(m, chu): loi.append(f'{m}: {chu}')
for x in ds:
    m = x['ma']; L = dv.doc_luoi(os.path.join(d, m+'.npz')); V, T = L['V'], L['T']; k = np.ptp(V, 0)
    if not dv.MA.fullmatch(m): sai(m, 'mã sai dạng')
    if x['tam_giac'] != len(T) or len(T) > do_san.NGAN_TG: sai(m, f'{len(T)} tam giác')
    if np.abs(k-np.array(x['kich'])).max() > .006: sai(m, f"cỡ ghi {x['kich']}, lưới {k.round(2)}")
    if abs(V[:, 2].min()) > 1e-4 or np.abs(V[:, :2].min(0)+V[:, :2].max(0)).max() > 2e-3: sai(m, 'không đứng giữa gốc toạ độ')
    # đứng vững: điểm chạm đất (trong 2% chiều cao) phải trải quanh trọng tâm, không đứng trên một mũi nhọn
    D = V[V[:, 2] < max(.006, .02*k[2])]; g = V[T].mean(1); S = np.linalg.norm(np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]), axis=1); c = (g*S[:, None]).sum(0)/S.sum(); le = .04*max(k)
    tron = m in ('dv_bongda', 'dv_bongbi', 'dv_duahau', 'dv_ngoisa', 'dv_cayooo', 'dv_denlog', 'dv_xecutk')      # bóng, dưa lăn được; ô, đèn, sao để treo hay cầm
    if not tron and not ((D[:, :2].min(0)-le <= c[:2]) & (c[:2] <= D[:, :2].max(0)+le)).all(): sai(m, f'trọng tâm {c[:2].round(2)} ngoài chân {D[:, :2].min(0).round(2)}..{D[:, :2].max(0).round(2)}')
    if not .2 <= k[2] <= 5 or max(k) > 5: sai(m, f'cỡ lạ {k.round(2)}')
if len({x['ma'] for x in ds}) != len(ds) or len({x['ten'].lower() for x in ds}) != len(ds): sai('kho', 'trùng mã hoặc tên')
if [x['ma'] for x in ds] != list(do_san.DS) or any((x['ten'], x['ngan'], x['tinh']) != do_san.DS[x['ma']][1:] for x in ds): sai('kho', 'danh sách đã cất khác do_san.py, chạy lại lệnh dung')
if 'lai' in sys.argv[2:]:
    with tempfile.TemporaryDirectory() as tam:
        sys.stdout, cu = sys.stderr, sys.stdout; do_san.dung(tam, []); sys.stdout = cu
        for x in ds:
            a, b = (dv.doc_luoi(os.path.join(q, x['ma']+'.npz')) for q in (d, tam))
            if len(a['V']) != len(b['V']) or np.abs(a['V']-b['V']).max() > 1e-3: sai(x['ma'], 'dựng lại ra hình khác')
print(json.dumps(dict(so=len(ds), loi=loi), ensure_ascii=False))
