"""Soi độc lập: da nửa trên đùi có lộ ra dưới váy không, trên mọi mẫu mặc váy và mọi động tác, cảm xúc, điệu nhảy, tương tác, chỗ ngồi xe, tệp bắt từ video.
    python soi_vay.py <thư mục phim3d> <ra.json> [vay | mẫu,mẫu] [tv,dt,nhay,cx,tt,tep,xe]
    MANH=0/4 chia việc cho 4 tiến trình (0/4 tới 3/4, mỗi cái một ra.json); NHANH=1 chỉ 30 dáng nặng nhất
Bắn tia từ 12 máy (trước, sau, hai bên, hai góc chéo; ngang ngực và sát đất) tới da từ khớp hông xuống 55 phần trăm đùi; tia không vướng gì là máy thấy da.
Chỉ tính thân và quần áo che, không tính xe, đồ vật che hộ. Đạt: không việc nào lộ quá 3 phần trăm."""
import sys, os, json, time, glob
G, RA, MAU = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), (sys.argv[3:4] or ['vay'])[0]; NHOM = sys.argv[4].split(',') if len(sys.argv) > 4 else ['tv','dt','nhay','cx','tt','tep','xe']
sys.path.insert(0, os.path.join(G,'nguon')); import tempfile; TEP=os.path.join(G,'app','test','cover_dong_tac','mau_that'); os.chdir(tempfile.mkdtemp())
import numpy as np
from phim import *
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from mathutils.bvhtree import BVHTree
import dong_tac, nhay_mua, cam_xuc_than as C, tuong_tac as TT, thu_vien_dt as K, dong_tac_ngoai as N, dien_vien as DV
TREN = .55      # nửa trên đùi: từ khớp hông tới 55 phần trăm đường xuống gối
class Da:
    def __init__(s, a):
        X=a.X; V,F,M,W,J=[],[],[],[],[]; goc=0; s.a=a
        for o in a.luoi:
            me=o.data; g=[X.so(v.name) for v in o.vertex_groups]; n=len(me.vertices); v=np.empty(n*3,'f4'); me.vertices.foreach_get('co',v); V.append(v.reshape(-1,3)); da=[i for i,x in enumerate(me.materials) if x and x.name.startswith('NG_da')]
            w=np.zeros((n,4)); j=np.zeros((n,4),int)
            for i,x in enumerate(me.vertices):
                q=sorted(((y.weight,g[y.group]) for y in x.groups),reverse=True)[:4]
                for c,(b,d) in enumerate(q): w[i,c]=b; j[i,c]=d
            W.append(w/np.maximum(w.sum(1,keepdims=True),1e-9)); J.append(j)
            for p in me.polygons: F.append([goc+q for q in p.vertices]); M.append(p.material_index in da)
            goc+=n
        s.V=np.concatenate(V); s.F=F; s.W=np.concatenate(W); s.J=np.concatenate(J); M=np.array(M)
        ch={t:(X.so('hang_'+t),X.so('goi_'+t)) for t in 'TP'}; chan={q for t in 'TP' for q in ch[t]}|{X.so('hong')}
        mid=np.array([s.V[f].mean(0) for f in F]); trong=np.array([sum(s.W[f][s.J[f]==c].sum() for c in chan)/len(f) for f in F]); zh=X.D[ch['T'][0]][2]; zg=X.D[ch['T'][1]][2]; t=(zh-mid[:,2])/(zh-zg)
        bo={i for i,n in enumerate(X.ten) if n in ('dau','co') or n.startswith(('phu_toc','ngon_','mui_chan','phu_mu','phu_no'))}; s.che=[f for f in F if s.J[f[0]][0] not in bo]
        ten=[[o.data.materials[p.material_index].name for p in o.data.polygons] for o in a.luoi]; s.vl=np.array(sum(ten,[]))
        s.dui=np.flatnonzero(M&(trong>.6)&(t>-.6)&(t<TREN)); s.t=t; rg=np.random.default_rng(0); s.tong=len(s.dui)
        cv={i for i,n in enumerate(X.ten) if n.startswith('vay_')}; vai=np.array([sum(s.W[f][np.isin(s.J[f],list(cv))].sum() for _ in (0,))/len(f) if cv else 0. for f in F]); hg=np.array([sum(s.W[f][s.J[f]==ch[t][0]].sum() for t in 'TP')/len(f) for f in F])
        s.quan=np.flatnonzero(~M&(vai<.02)&(hg>.5)&(t>0)&(t<.8)) if cv else np.array([],int); s.quan=rg.choice(s.quan,80,False) if len(s.quan)>80 else s.quan      # quần trong dưới váy: thấy thì ghi để xem ảnh, không tính là hỏng
        if len(s.dui)>150: s.dui=rg.choice(s.dui,150,False)
    def soi(s, R, f, ds=None):
        Mx=R.ma_tran()[f]; T=(Mx[s.J]*s.W[...,None,None]).sum(1); P=np.einsum('nij,nj->ni',T[:,:,:3],s.V)+T[:,:,3]; c=(P.min(0)+P.max(0))/2; h=max(np.ptp(P[:,2]),.5); ra={}; s.dem=len(s.dui); cac=np.r_[s.dui,s.quan].astype(int)
        if not len(cac): return ra
        b=BVHTree.FromPolygons(P.tolist(),s.che)
        mat=[P[s.F[i]] for i in cac]; tam=np.array([m.mean(0) for m in mat]); n=np.array([np.cross(m[1]-m[0],m[2]-m[0]) for m in mat]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        for ten,hg in dict(truoc=(0,-1),sau=(0,1),trai=(1,0),phai=(-1,0),cheo=(.7,-.7),cheo2=(-.7,-.7)).items():
            for cao,z in (('',.65*h),('_thap',.12)):
                cam=np.array((c[0]+hg[0]*3.,c[1]+hg[1]*3.,P[:,2].min()+z)); v=cam-tam; l=np.linalg.norm(v,axis=1,keepdims=True); v=v/l; co=0; qu=0
                for i in np.flatnonzero((n*v).sum(1)>.05):
                    if b.ray_cast(Vector(tam[i]+v[i]*.004),Vector(v[i]),float(l[i,0]))[0] is None:
                        if i<s.dem: co+=1
                        else: qu+=1
                ra[ten+cao]=co; ra['quan_'+ten+cao]=qu
        return ra
if __name__=='__main__':
    kq=[]; loi=[]; p=Phim('phong',giay=6); t0=time.time()
    import nguoi; VAY=[k for k,v in nguoi.MAU.items() if str(v.get('quan','')).startswith('vay') or v.get('quan')=='khong' or any(c in str(v.get('ao','')) for c in ('vay','dam','dau','ca_si_nu','yem_vay'))]
    sh,tg=map(int,os.environ.get('MANH','0/1').split('/')); nhanh=os.environ.get('NHANH'); NANG=('dt:ngồi','dt:gõ máy','dt:bơi','dt:ngã','dt:nhảy xa','dt:lăn','dt:trồng chuối','dt:nhảy lên','dt:nhặt','dt:kéo','dt:leo','tt:ngoi_ghe','tt:lai_xe','tt:cuoi','tt:cong1','tt:dau_vo0','tt:khieu_vu1','tt:day_xe','nhay:nhay_vui','nhay:the_duc','nhay:an_mung','tep:hai_nguoi_ngoi_cat_2','tep:quy_va_hit_dat_2','tep:nhay_dang_1','tep:chay_ngang_1','xe:dom_dom:sau','xe:gio:sau','xe:bac_buyt:lai','xe:ho:sau','xe:lam_lam:sau')
    for m in (VAY if MAU=='vay' else MAU.split(',')):
        try: a0=p.dien_vien(m,s=90)
        except Exception as e: print('bo',m,e); continue
        D=Da(a0); print(m,'mặt da đùi trên',D.tong,'quần trong',len(D.quan),flush=True)
        if not D.tong and not len(D.quan): kq.append(dict(mau=m,da=0)); continue
        viec=[]
        if 'tv' in NHOM: viec+=[('tv:'+k,lambda a,k=k:a.lam(0,k,den=4)) for k in K.KHO]
        if 'dt' in NHOM: viec+=[('dt:'+k,lambda a,k=k:a.lam(0,k)) for k in dong_tac.TEN['nguoi']]
        if 'nhay' in NHOM: viec+=[('nhay:'+k,lambda a,k=k:p.nhay(k,[a],t=0)) for k in nhay_mua.DIEU]
        if 'cx' in NHOM: viec+=[('cx:'+k,lambda a,k=k:a.dien(0,k,den=5,muc=1.)) for k in C.CAM_XUC]
        if 'tt' in NHOM: viec+=[('tt:'+k,lambda a,k=k:p.tuong_tac(k,.5,a)) for k,v in TT.TUONG_TAC.items() if v[1]==1]+[('tt:'+k+str(d),lambda a,k=k,d=d:p.tuong_tac(k,.5,*((a,p.dien_vien('anh_tuan',s=91)) if d==0 else (p.dien_vien('anh_tuan',s=91),a)))) for k,v in TT.TUONG_TAC.items() if v[1]==2 for d in (0,1)]
        if 'xe' in NHOM and hasattr(DV.DienVien,'len_xe'):
            import len_xe as LX
            def di_xe(a,k,c): x=p.them(k,s=100,toc_do=0); a.len_xe(1.,x,c); a._dung_san()
            import xe_song
            for k in (*xe_song.XE,'ho'):
                x=p.them(k,s=60,toc_do=0)
                try: cho=list(LX.cac_cho(x))
                except ValueError: cho=[]      # bản chưa cho khách lên xe thú
                viec+=[(f'xe:{k}:{c}',lambda a,k=k,c=c:di_xe(a,k,c)) for c in cho]; p.nv.remove(x)
        if 'tep' in NHOM: viec+=[('tep:'+os.path.basename(f)[:-13],lambda a,f=f:a.lam(0,N.kenh(N.doc(f),a.X))) for f in sorted(glob.glob(os.path.join(TEP,'*.dongtac.json')))]
        viec=[v for v in viec if (v[0] in NANG)==bool(nhanh)] if nhanh in ('1','') or nhanh else viec
        for iv,(ten,f) in enumerate(viec):
            if iv%tg!=sh: continue
            try:
                a=p.dien_vien(m,s=90); f(a); R=a._dung_san()['R']; x={}
                for q in range(6,min(R.T,142),9):
                    for k,v in D.soi(R,q).items():
                        if v>x.get(k,(0,0))[0]: x[k]=(v,q)
                kq.append(dict(mau=m,viec=ten,mau_da=max(len(D.dui),1),lo={k:v for k,v in x.items() if k[:5]!='quan_'},quan={k[5:]:v for k,v in x.items() if k[:5]=='quan_'},mau_quan=len(D.quan)))
            except Exception as e: loi.append((m,ten,repr(e)[:160]))
            p.nv[:]=p.nv[:1]
        json.dump(dict(kq=kq,loi=loi),open(RA,'w'),ensure_ascii=False); print(m,round(time.time()-t0),'s',len(viec),'việc',len(loi),'lỗi',flush=True)
    R=sorted(((max([v[0] for v in k['lo'].values()] or [0])/k['mau_da'],k['mau'],k['viec']) for k in kq if 'lo' in k),reverse=True); hong=[r for r in R if r[0]>.03]
    print('ĐẠT' if R and not hong and not loi else 'CHƯA ĐẠT',f'{len(hong)}/{len(R)} việc hở,',len(loi),'việc không chạy được; nặng nhất:',[(a,b,round(x*100)) for x,a,b in R[:12]])
