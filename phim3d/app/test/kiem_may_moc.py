"""Kiểm nguon/may_moc.py theo hợp đồng ở DOT_2.md. Chạy: python kiem_may_moc.py [phần] [số phần]"""
import sys, os, json, tempfile
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'), os.path.dirname(os.path.abspath(__file__))]
import numpy as np, bpy
import chung, thu, may_moc as mm, may_moc_thu as t
thu.BO_LONG = True; i0, n0 = (int(x) for x in (sys.argv[1:3] or (0, 1)))
CHUAN = ['hong', 'lung', 'nguc', 'co', 'dau']+[f'{k}_{b}' for b in 'TP' for k in ('vai', 'khuyu', 'co_tay', 'ban_tay', 'hang', 'goi', 'co_chan', 'mui_chan')]+[f'ngon_{n}_{b}_{i}' for b in 'TP' for n in ('cai', 'tro', 'giua', 'ut') for i in (1, 2)]

def kiem(ten, r, tran=32500, bo=()):
    K = r['khop']; thieu = [k for k in CHUAN if k not in K]; assert not thieu, (ten, 'thiếu khớp', thieu)
    for k in K: assert k in CHUAN or k in r['cha'] or k.startswith('duoi_'), (ten, 'khớp lạ không có cha', k)
    for k, c in r['cha'].items(): assert k in K and c in K, (ten, k, c)
    for k, (c, _) in r['theo'].items(): assert k in K and c in K
    for k in CHUAN:
        if mm.ben(k) != k: assert np.allclose(A(K[k])*(-1, 1, 1), K[mm.ben(k)], atol=1e-6), (ten, 'lệch trái phải', k)
    assert K['vai_T'][0] > 0 and K['mui_chan_T'][1] < K['co_chan_T'][1], ten
    lo = 9.; hi = 0
    for o, W in r['da']:
        n = len(o.data.vertices); w = np.stack(list(W.values()), 1); assert w.shape[0] == n and set(W) <= set(K), (ten, o.name)
        assert np.isfinite(w).all() and (w >= 0).all() and np.abs(w.sum(1)-1).max() < 1e-5 and (w > 0).sum(1).max() <= 4, (ten, o.name, 'trọng số')
        v = np.empty(n*3); o.data.vertices.foreach_get('co', v); assert np.isfinite(v).all(); lo = min(lo, v[2::3].min())
    for o, k in r['cung']: assert k in K, (ten, k); v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); assert np.isfinite(v).all(); lo = min(lo, v[2::3].min())
    for o in [o for o, _ in r['da']+r['cung']]: assert np.allclose(o.matrix_world, np.eye(4)), (ten, o.name)
    assert abs(lo) < .02, (ten, 'chân không chạm đất', lo); so = t.so_tam_giac(r); assert 8000 < so < tran, (ten, 'số tam giác', so)
    m = r['mat']; assert np.allclose(m.location, K['dau'], atol=1e-5); assert all(q in m for q in mm.NUT), ten
    # mọi nút mặt phải làm mặt đổi thật
    if len(m.children_recursive):
        def chup():
            m.update_tag(); bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); return np.concatenate([np.r_[A(o.evaluated_get(g).matrix_world).ravel(), [q.value for q in o.data.shape_keys.evaluated_get(g).key_blocks] if o.data.shape_keys else []] for o in m.children_recursive if o.type == 'MESH'])
        goc = {q: m[q] for q in mm.NUT}
        for q in mm.NUT: m[q] = 0.
        a = chup(); assert np.isfinite(a).all()
        for q in mm.NUT:
            if q in bo: continue
            m[q] = 1.; b = chup(); m[q] = 0.; assert np.abs(a-b).max() > .002, (ten, 'nút không ăn', q)
        for q, x in goc.items(): m[q] = x
    J = t.khop_xoay(r, t.DANG['gap']); assert all(np.isfinite(R).all() for R, _ in J.values()); return so

A = np.array
chung.canh_moi(); assert len(mm.MAU) >= 20; dem = {}
for i, (k, ct) in enumerate(mm.MAU.items()):
    if i % n0 == i0: dem[k] = kiem(k, mm.dung(ct), 65000 if ct['gia_tri'].get('cao', 0) >= 2.5 else 32500)      # quái vật khổng lồ cao gấp 3, 4 lần: lưới dày hơn mới mịn ở 1080p
import random; R = random.Random(77+i0)      # vài tổ hợp ngẫu nhiên, hạt cố định nên lần nào cũng như nhau
for n in range(6):
    l = R.choice(['robot', 'quai_vat', 'ngoai_hanh_tinh', 'do_vat']); g = {q['ma']: R.choice(q['chon'])['ma'] if q['kieu'] == 'chon' else R.choice([q['min'], q['max']]) if q['kieu'] == 'so' and q['ma'] != 'cao' else R.random() < .4 if q['kieu'] == 'bat' else q['mac_dinh'] for q in mm.bang(l)['truong']}; g['chu'] = R.choice(['', 'CHÀO BẠN'])
    kiem(f'ngẫu nhiên {l} {g}', mm.dung(dict(loai=l, ma=f'ng{n}', gia_tri=g)), 50000, ('ham', 'tron', 'buon', 'cuoi') if g.get('mieng') == 'khong' else ())
if i0 == 0:
    # tuỳ chọn nào cũng dựng được, giá trị lạ về mặc định
    for loai, b in mm.bang().items():
        md = {x['ma']: x['mac_dinh'] for x in b['truong']}; assert mm.du(dict(loai=loai, gia_tri={k: object() for k in md}))[3] == md
    kiem('rỗng', mm.dung({}))
if i0 == min(1, n0-1):
    d = tempfile.mkdtemp(); from PIL import Image, ImageDraw
    a = Image.new('RGB', (500, 300), (250, 240, 60)); ImageDraw.Draw(a).ellipse((150, 50, 350, 250), fill=(220, 30, 60)); a.save(os.path.join(d, 'nhãn của tôi.png'))
    for cho in ('truoc', 'sau'):
        r = mm.dung(dict(loai='do_vat', ma='nhan_'+cho, thu_muc=d, gia_tri=dict(mon='lon_nuoc', nhan_anh='nhãn của tôi.png', nhan_cho=cho, chu='NGON'))); kiem('nhãn '+cho, r); o = next(o for o, _ in r['da'] if 'nhan_anh' in o.name); v = A([q.co[:] for q in o.data.vertices]); assert (v[:, 1].mean() > 0) == (cho == 'sau'); assert o.data.uv_layers and o.data.materials[0]['NTV_ANH']
    try: mm.dung(dict(loai='do_vat', gia_tri=dict(nhan_anh='khong_co.png'))); raise SystemExit('ảnh thiếu mà không báo')
    except ValueError as e: assert 'không thấy ảnh' in str(e)
    # khối ghép tự do
    khoi = [dict(hinh=h, co=[.1, .08, .2], khop='ban_tay_T', vi_tri=[0, 0, .1], doi_xung=True, cong=60, thon=.5, mau='#ff0000') for h in mm.HINH]+[dict(hinh='non', khop='phu_mao', vi_tri=[0, 0, .05]), dict(hinh='cau', co=.08, khop='nguc', vi_tri=[0, -.2, 0], be_mat=True), dict(hinh='cau', hoa=True, khop='nguc', vi_tri=[.2, 0, .1], co=.2)]
    for loai in ('robot', 'quai_vat', 'do_vat', 'tu_do'): r = mm.dung(dict(loai=loai, ma='k_'+loai, khoi=khoi, khop_them=[dict(ten='mao', cha='dau', vi_tri=[0, 0, .3])])); kiem('khối '+loai, r, 45000); assert r['cha']['phu_mao'] == 'dau'
    for sai in (dict(hinh='la'), dict(hinh='hop', khop='khong_co')):
        try: mm.dung(dict(loai='robot', khoi=[sai])); raise SystemExit('khối sai mà không báo')
        except ValueError: pass
print(json.dumps(dem))
