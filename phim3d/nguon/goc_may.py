"""Robot và đồ vật sống: thân cứng, khớp cầu, vẫn đủ mặt và tay chân."""
from hai_chan import *


def dung_robot(ct):
    g = ct.get; k = g('co', 1.); d = {a: b*k for a, b in dict(chan=.36, co_chan=.085, hong_x=.085, than=.33, vai_x=.185, tay=.36, ban_tay=.155, co=.035, dau_z=.165, ban_chan=.215, day=.040, co_mat=.180).items()}; d.update(g('do', {})); T = d['than']; d.update(r_hong=.11*k, r_bung=.10*k, r_nguc=.155*k, r_co=.035*k, r_dau=d['co_mat'], r_dui=.050*k, r_cang=.055*k, so_ngon=3, ngon_dai=.46, ngon_r=.125)
    X = xuong_hai_chan(d); co = X.co_mat = d['co_mat']; c0 = X.dau[X.so('dau')]; D = X.tam_dau = A((0, c0[1], c0[2]+d['dau_z'])); X.mieng_z = D[2]-.46*co; son, son2, thep, toi = (mau_hex(g(q, m)) for q, m in (('mau', '#22b8c9'), ('mau2', '#ffffff'), ('thep', '#aab4c0'), ('toi', '#39424f')))
    H = lambda p: hop_tron(p, D+A((0, .02*co, 0)), (1.06*co, .86*co, .86*co), .36*co); xuong_mat(X, D+A((.44, -.66, .10))*co, .33*co, .10, 0., .72, 1.42)
    a = D+A((0, 0, .84*co)); q = [a, a+A((0, .02, .30))*co, a+A((0, .06, .62))*co]
    for j in range(2): X.them(f'tai{j}', 'dau' if j == 0 else 'tai0', q[j], q[j+1], .05*co)
    X.chuoi['tai'] = [X.so('tai0'), X.so('tai1')]; X.xong(); t = Than(X, .012); hz, vz = X.hong0[2], X.D[X.so('tay_tren_T')][2]; h = .0105*k; Dx, Cx = X.D, X.C
    # thân: ngực hộp bo tròn, bụng ống gân, hông cầu
    nz = vz-.115*k; f_ng = lambda p: smin(.03*k, hop_tron(p, (0, 0, nz), (.150*k, .112*k, .120*k), .058*k), hop_tron(p, (0, 0, nz-.06*k), (.125*k, .098*k, .09*k), .05*k)); f_h = lambda p: hop_tron(p, (0, 0, hz+.03*k), (.118*k, .092*k, .055*k), .045*k); t.thit('nguc', f_ng); t.thit('hong', f_h); t.thit('lung1', cap, Dx[1], Cx[1], .07*k, .07*k); t.thit('lung2', cap, Dx[2], Cx[2], .07*k, .07*k)
    lo, hi = A((-.2, -.17, 0))*k, A((.2, .17, 0))*k; t.phan('nguc', f_ng, lo+A((0, 0, nz-.19*k)), hi+A((0, 0, nz+.15*k)), h, son, 'son', xuong='nguc', vung=[(lambda v: np.maximum(hop_tron(v, (0, -.10*k, nz), (.092*k, .06*k, .062*k), .022*k), v[:, 1]), son2)])
    t.phan('hong', f_h, lo+A((0, 0, hz-.06*k)), hi+A((0, 0, hz+.12*k)), h, son2, 'son', xuong='hong'); z0, z1 = hz+.05*k, nz-.11*k; f_b = lambda p: np.maximum(np.sqrt(p[:, 0]**2+(p[:, 1]/.85)**2)-.078*k-.008*k*np.cos((p[:, 2]-z0)*2*pi/(.030*k)), np.maximum(z0-p[:, 2], p[:, 2]-z1)); t.phan('bung', f_b, lo+A((0, 0, z0-.02)), hi+A((0, 0, z1+.02)), .0085*k, toi, 'cao_su', chi=['hong', 'lung1', 'lung2', 'nguc'], em_nang=6)
    cau = lambda c, r: (lambda v, f: (v*r+A(c), [z[::-1] for z in f]))(*tien([(max(math.sin(x), 1e-6), math.cos(x)) for x in np.linspace(0, pi, 15)], 22, 'z'))
    # trái tim đèn trên ngực, đồng hồ
    tim = lambda p: (lambda x, z: np.maximum(smin(.004*k, np.sqrt((x-.016*k)**2+(z-.012*k)**2)-.021*k, np.sqrt((x+.016*k)**2+(z-.012*k)**2)-.021*k, np.maximum(abs(x)*.75+(-z)*.66-.0245*k, z-.012*k)), abs(p[:, 1]+.117*k)-.008*k))(p[:, 0], p[:, 2]-nz); t.phan('tim', tim, (-.05*k, -.14*k, nz-.06*k), (.05*k, -.10*k, nz+.05*k), .0042*k, mau_hex(g('den', '#ff5a6e')), 'den', 2, xuong='nguc')
    ds = [cau((sg*(.076*k), -.108*k, nz-.085*k+j*0), .009*k) for sg in (-1, 1) for j in range(1)]; t.mon('nut', ds, (1., .75, .15), 'nhua', 'nguc')
    t.mon('co', [ong([Dx[4]-A((0, 0, .03*k)), Cx[4]+A((0, 0, .04*k))], .036*k, 16), *[ong([(.044*k*math.cos(x), .044*k*math.sin(x), Dx[4][2]+z*k) for x in np.linspace(0, 2*pi, 13)], .008*k, 8) for z in (.004, .022, .040)]], toi, 'cao_su', 'co')
    # tay chân: khớp cầu, ống bọc bo tròn, gắn cứng từng đoạn
    for s, sg in BEN.items():
        for a_, r0, r1, m, vl in (('tay_tren_', .034, .032, thep, 'kim_loai'), ('dui_', .044, .040, thep, 'kim_loai')):
            i = X.so(a_+s); u = chuan(Cx[i]-Dx[i]); t.mon(a_+s, [ong([Dx[i]+u*.02*k, Cx[i]-u*.02*k], r0*k*.72, 14), cau(Dx[i], r0*1.62*k if a_[0] == 't' else r0*1.25*k), cau(Cx[i], r1*1.22*k)], m, vl, a_+s); t.thit(i, cap, Dx[i], Cx[i], r0*k, r1*k)
        i, c = X.so('tay_duoi_'+s), X.so('ban_tay_'+s); a, b = Dx[i], Dx[c]; u = chuan(b-a); f = lambda p, a=a, b=b, u=u: smax(.010*k, cap(p, a+u*.045*k, b, .043*k, .056*k), (p-b)@u-.0*k); t.phan('ong_tay_'+s, f, np.minimum(a, b)-.08*k, np.maximum(a, b)+.08*k, .0095*k, son, 'son', xuong='tay_xoan_'+s, vung=[(lambda v, b=b, u=u: -((v-b)@u)-.022*k, son2)]); t.mon('co_tay_'+s, [cau(b, .034*k)], toi, 'cao_su', 'tay_xoan_'+s); t.thit(i, cap, a, b, .04*k, .05*k)
        i, c = X.so('cang_'+s), X.so('ban_'+s); a, b = Dx[i], Dx[c]; f = lambda p, a=a, b=b: smax(.012*k, cap(p, a+(b-a)*.30, b+A((0, 0, -.01*k)), .050*k, .070*k), b[2]-.012*k-p[:, 2]); t.phan('ong_chan_'+s, f, np.minimum(a, b)-.09*k, np.maximum(a, b)+.09*k, .0100*k, son, 'son', xuong='cang_'+s, vung=[(lambda v, b=b: v[:, 2]-b[2]-.020*k, son2)]); t.mon('co_chan_'+s, [cau(b, .040*k)], toi, 'cao_su', 'ban_'+s); t.thit(i, cap, a, b, .05*k, .06*k)
        B = Dx[X.so('mui_'+s)]; bc = d['ban_chan']; f = lambda p, b=b: np.maximum(smax(.014*k, ell(p, (b[0]+sg*.01*bc, b[1]-.22*bc, .05*k), (.29*bc, .56*bc, .36*bc)), .0-p[:, 2]), p[:, 2]-.088*k); v, tg = luoi(f, (b[0]-.4*bc, b[1]-.9*bc, -.01), (b[0]+.4*bc, b[1]+.5*bc, .1*k), .0095*k, 3); v, tg, mm = cat_vung(v, tg, [(lambda v: v[:, 2]-.020*k, toi)]); w1 = buoc(B[1]+.03*bc, B[1]-.05*bc, v[:, 1]); W = np.zeros((len(v), X.n)); W[:, X.so('mui_'+s)] = w1; W[:, X.so('ban_'+s)] = 1-w1; t.luoi('ban_chan_'+s, v, tg, son, 'son', *t.bon(W), mau_mat=mm); t.thit('ban_'+s, cap, b, B, .03*k, .03*k)
        t.mon('vai_'+s, [cau(Dx[X.so('tay_tren_'+s)], .060*k)], son2, 'son', 'tay_tren_'+s); e = D+A((sg*1.06*co, .04*co, 0)); t.mon('tai_'+s, [(lambda v, f: (v*(sg, 1, 1)+e, f if sg > 0 else [z[::-1] for z in f]))(*tien([(0, .16*co), (.20*co, .15*co), (.25*co, .08*co), (.25*co, -.06*co)][::-1], 28, 'x'))], son2, 'son', 'dau')
    t.thit('dau', H); ban_tay(t, X, son2, 'nhua')
    # đầu: vỏ sơn, mặt là tấm sáng màu hơn
    m = Mieng(H, X.mieng_z, .40*co, co, .040*co, cong=.08, y0=D[1]-1.5*co, he=.55, cam=.30*co, duoi=.12); t.mieng = m; mat_ = mau_hex(g('mat_mau', '#e9f6f8'))
    vien = lambda v: -np.maximum(hop_tron(v, D+A((0, -.80, -.04))*co, (.86*co, .5*co, .64*co), .30*co), v[:, 1]-D[1]+.35*co)
    dau_mieng(t, X, H, m, mat_, dam(son, .35), (D+A((-1.3, -1.1, -1.1))*co, D+A((1.3, 1.1, 1.1))*co), .040*co, vl='son', vung=[(vien, son)]); rang_luoi(t, m, H); doi_mat(t, X, H, son, mau_hex(g('mat', '#ff9d1e')), toi, .16, trong=.70, con_nguoi=.50)
    t.mon('ang_ten', [ong([q[0]-A((0, 0, .06*co)), q[1]], .035*co, 10)], toi, 'cao_su', 'tai0'); t.mon('ang_ten2', [ong([q[1], q[2]], .032*co, 10)], toi, 'cao_su', 'tai1'); t.mon('bong_den', [cau(q[2]+A((0, 0, .05*co)), .115*co)], mau_hex(g('den', '#ff5a6e')), 'den', 'tai1')
    moc_nguoi(X, lambda p: np.minimum(np.minimum(f_ng(p), f_h(p)), np.minimum(H(p), cap(p, Dx[1], Cx[2], .08*k, .08*k)))); return t


MAU = {'bip': dict(ten='Rô Bíp')}
dung_mau = dung_robot
