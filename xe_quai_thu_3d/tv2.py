import bpy, bmesh, math, sys, numpy as np
import os
from math import pi, sin, cos, radians as rad
from mathutils import Vector as V, Matrix as M
bpy.ops.wm.read_factory_settings(use_empty=True)
C=bpy.context; D=bpy.data
def lin(h): 
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return [x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in c]+[1]
def mat(n,h,r=.5,m=0,e=0,coat=0):
    a=D.materials.new(n); a.use_nodes=True; b=a.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(h); I['Roughness'].default_value=r; I['Metallic'].default_value=m
    if coat: I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.08
    if e: I['Emission Color'].default_value=lin(h); I['Emission Strength'].default_value=e
    return a
SON=mat('Son','#c8141b',.3,0,0,1); SON2=mat('Son_tron','#c8141b',.3,0,0,1)
DEN=mat('Den','#15151a',.45); LOP=mat('Lop','#1d1d21',.8); THEP=mat('Thep','#b9bec8',.22,1); TOI=mat('Thep_toi','#3a3d46',.38,.9)
RANG=mat('Rang','#f6ecd2',.35,0,0,.5); SUNG=mat('Sung','#e6d3a5',.45); KINH=mat('Kinh','#0c1422',.06,0,0,1)
MAT=mat('Mat','#ffc21a',.3,0,2.2); DONG=mat('Dong_tu','#120303',.25); LUOI=mat('Hong','#5a0710',.5); LUA=mat('Lua','#ff5a00',.5,0,1.6); LUAV=mat('Lua_vang','#ffc420',.5,0,2.2)
VANG=mat('Vang','#ffb300',.35,0,0,.6); DEN_PHA=mat('Den_pha','#fff3c4',.2,0,3); HAU=mat('Den_hau','#ff2a1a',.3,0,3)
def emp(n,p,par=None):
    o=D.objects.new(n,None); C.scene.collection.objects.link(o); o.location=p
    if par: o.parent=par
    return o
XE=emp('Xe',(0,0,0)); THAN=emp('Than_xe',(0,0,0),XE); HAM=emp('Ham_duoi',(0,-1.95,1.62),THAN); LUAG=emp('Lua_ong_xa',(0,0,0),THAN)
def ob(n,vs,fs,m,par=None,smooth=True,bev=0,seg=3,uv=None,sub=0):
    me=D.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs); me.materials.append(m)
    if uv:
        l=me.uv_layers.new()
        for lp in me.loops: l.data[lp.index].uv=(0,0)
        for p,u in zip(me.polygons,uv):
            for li,q in zip(p.loop_indices,u): l.data[li].uv=q
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=smooth
    o=D.objects.new(n,me); C.scene.collection.objects.link(o); par=par or THAN; o.parent=par
    w=par.location if par is not XE else V()
    if par is not THAN and par is not XE: me.transform(M.Translation(-w))
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=rad(35); b.harden_normals=True
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o
def box(n,c,s,m,R=None,par=None,bev=.04,tap=(1,1)):
    """tap: mat tren thu lai"""
    R=R or M.Identity(3); v=[]
    for z in(-1,1):
        for x,y in((-1,-1),(1,-1),(1,1),(-1,1)):
            k=tap if z>0 else(1,1); v.append(V(c)+R@V((x*s[0]/2*k[0],y*s[1]/2*k[1],z*s[2]/2)))
    return ob(n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,par,bev=bev)
def rot(x=0,y=0,z=0): return (M.Rotation(rad(z),3,'Z')@M.Rotation(rad(y),3,'Y')@M.Rotation(rad(x),3,'X'))
def tube(n,P,r,m,par=None,k=16,flat=1,cap=True):
    """ong theo duong P, r so hoac list"""
    P=[V(p) for p in P]; N=len(P); r=[r]*N if not hasattr(r,'__len__') else r; vs=[]; fs=[]; up=None
    for i,p in enumerate(P):
        t=(P[min(i+1,N-1)]-P[max(i-1,0)]).normalized()
        if up is None: up=t.orthogonal().normalized()
        up=(up-t*up.dot(t)).normalized(); s=t.cross(up)
        vs+=[p+(up*cos(a)*flat+s*sin(a))*r[i] for a in np.linspace(0,2*pi,k,endpoint=False)]
    for i in range(N-1):
        for j in range(k): a=i*k+j; b=i*k+(j+1)%k; fs.append((a,b,b+k,a+k))
    if cap: fs+=[tuple(range(k)),tuple(range((N-1)*k,N*k))]
    return ob(n,vs,fs,m,par,bev=0) if not cap else ob(n,vs,fs,m,par,bev=.008,seg=2)
def bez(a,b,c,d,n=18): a,b,c,d=map(V,(a,b,c,d)); return [a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3 for t in np.linspace(0,1,n)]
def rev(n,prof,c,m,par,k=64,ax='X',R=None):
    """xoay bien dang (r,x) quanh truc X"""
    vs=[];fs=[];L=len(prof); R=R or M.Identity(3)
    for j in range(k):
        a=2*pi*j/k
        for r,x in prof: vs.append(V(c)+R@V((x,r*cos(a),r*sin(a))))
    for j in range(k):
        for i in range(L-1): a=j*L+i;b=(j+1)%k*L+i; fs.append((a,b,b+1,a+1))
    fs+=[tuple(j*L for j in range(k)),tuple(j*L+L-1 for j in range(k))]
    return ob(n,vs,fs,m,par,bev=.006,seg=2)
def ball(n,c,s,m,R=None,par=None,k=32):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=k,v_segments=k//2,radius=1); R=R or M.Identity(3)
    vs=[V(c)+R@V((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2])) for v in bm.verts]; fs=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    return ob(n,vs,fs,m,par)
# ---------- mieng, rang
def cuoi(x,z0,ex=.20): return z0+ex*(abs(x)/.95)**2.2
def dai(n,z0,z1,y0,day,m,par=None,w=.97,ex=(.2,.2),N=40,bev=.03,cong=.34):
    vs=[];fs=[]
    for i in range(N+1):
        x=w*(2*i/N-1); y=y0+cong*(abs(x)/w)**2.6
        for (dy,zz,e) in((0,z0,ex[0]),(0,z1,ex[1]),(day,z1,ex[1]),(day,z0,ex[0])): vs.append((x,y+dy,cuoi(x,zz,e)))
    for i in range(N):
        for j in range(4): fs.append((i*4+j,i*4+(j+1)%4,i*4+4+(j+1)%4,i*4+4+j))
    fs+=[(0,1,2,3),tuple(range(N*4,N*4+4))]; return ob(n,vs,fs,m,par,bev=bev)
def rangn(n,x,z,l,r,huong,y0,w,par=None,ex=.1):
    y=y0+.34*(abs(x)/w)**2.6; z=cuoi(x,z,ex); g=math.copysign(1,x) if abs(x)>.01 else 0; yaw=abs(x)/w*.5*g
    P=[V((x,y,z-huong*.06)),V((x,y-.01,z+huong*.03)),V((x-g*.01,y-.03,z+huong*l*.5)),V((x-g*.02,y-.015,z+huong*l*.85)),V((x-g*.025,y,z+huong*l))]
    tube(n,P,[r*.95,r,r*.68,r*.26,.004],RANG,par,k=20,flat=1)
# ---------- banh
def banh(x,y,g,n):
    G=emp(n,(x,y,.95),XE); c=(x,y,.95); w=.44
    rev('Lop',[(.50,-.36),(.56,-.42),(.70,-.455),(.80,-.43),(.865,-.35),(.885,-.2),(.89,0),(.885,.2),(.865,.35),(.80,.43),(.70,.455),(.56,.42),(.50,.36)],c,LOP,G,72)
    vs=[];fs=[]
    def khoi(P):  # P: 4 goc (goc, x, r0, r1) 
        b=len(vs)
        for k in(0,1):
            for a,xx,r0,r1 in P:
                r=(r0,r1)[k]; 
                if k: m0=sum(p[0] for p in P)/4; mx=sum(p[1] for p in P)/4; a=m0+(a-m0)*.84; xx=mx+(xx-mx)*.9
                vs.append(V(c)+V((xx,r*cos(a),r*sin(a))))
        fs.extend([(b,b+1,b+2,b+3),(b+4,b+5,b+6,b+7)]+[(b+i,b+(i+1)%4,b+4+(i+1)%4,b+4+i) for i in range(4)])
    N=18
    for i in range(N):
        for s in(1,-1):
            a=2*pi*(i+(.5 if s<0 else 0))/N; d=.095; sk=.17
            khoi([(a-d+sk,s*.02,.86,.955),(a+d+sk,s*.02,.86,.955),(a+d*.9,s*.26,.86,.95),(a-d*.9,s*.26,.86,.95)])
            khoi([(a-d,s*.25,.86,.95),(a+d,s*.25,.86,.95),(a+d-.05,s*.445,.80,.915),(a-d-.05,s*.445,.80,.915)])
            khoi([(a-d-.05,s*.40,.78,.90),(a+d-.05,s*.40,.78,.90),(a+d*.7-.05,s*.44,.66,.70),(a-d*.7-.05,s*.44,.66,.70)][::s])
    # gai ben hong lop nho ra theo truc x
    for k in range(len(vs)//8):
        if k%3==2: 
            s=1 if (k//3)%2==0 else -1
            for j in range(4,8): vs[k*8+j]=vs[k*8+j]+V((s*.085,0,0))
    ob('Gai_lop',vs,fs,LOP,G,bev=.014,seg=2)
    X=lambda r,d:(r,g*d)
    rev('Vanh',[X(.47,-.40),X(.53,-.40),X(.53,.43),X(.545,.455),X(.50,.475),X(.46,.45),X(.43,.22),X(.05,.20)],c,VANG,G,64)
    tube('Nap_trong',[(x-g*.405,y,.95),(x-g*.42,y,.95)],.50,DEN,G,k=48)
    for i in range(12): a=2*pi*i/12; ball('Oc',(x+g*.468,y+.50*cos(a),.95+.50*sin(a)),(.02,.022,.022),THEP,par=G,k=10)
    if globals().get('MAM')=='tron':
        rev('Dia',[(.44,g*.20),(.40,g*.30),(.30,g*.27),(.24,g*.33),(.20,g*.42),(.10,g*.47),(.02,g*.48)],c,CROM,G,64)
        for i in range(10): a=2*pi*i/10; ball('Lo',(x+g*.285,y+.345*cos(a),.95+.345*sin(a)),(.015,.033,.033),DONG,par=G,k=12)
        return G
    for i in range(6):   # nan hinh vuot
        a=2*pi*i/6; f=lambda r,o,d:(x+g*d,y+r*cos(a+o),.95+r*sin(a+o))
        tube('Vuot',[f(.10,0,.30),f(.22,.02,.37),f(.33,.10,.40),f(.42,.24,.41),f(.475,.40,.40)],[.075,.085,.07,.045,.01],THEP,G,k=16)
    tube('May_o',[(x+g*.18,y,.95),(x+g*.40,y,.95),(x+g*.45,y,.95)],[.17,.15,.11],TOI,G,k=32); tube('Mui_nhon',[(x+g*.44,y,.95),(x+g*.50,y,.95),(x+g*.74,y,.95)],[.095,.09,.003],THEP,G,k=24)
    return G
# ---------- xuat
def gop():
    """gop theo (nhom, vat lieu) cho nhe"""
    dg=C.evaluated_depsgraph_get(); nh={}
    for o in [o for o in D.objects if o.type=='MESH']:
        me=D.meshes.new_from_object(o.evaluated_get(dg)); nh.setdefault((o.parent.name,o.material_slots[0].material.name),[]).append((o,me))
    for (p,m),L in nh.items():
        new=[]
        for o,me in L: q=D.objects.new(o.name,me); C.scene.collection.objects.link(q); q.parent=D.objects[p]; q.location=o.location; new.append(q); D.objects.remove(o)
        bpy.ops.object.select_all(action='DESELECT')
        for q in new: q.select_set(True)
        C.view_layer.objects.active=new[0]
        if len(new)>1: bpy.ops.object.join()
        new[0].name=f'{p}_{m}'
from mathutils.bvhtree import BVHTree
def sm(x,xs,ys):
    xs=np.array(xs,float);ys=np.array(ys,float);h=np.diff(xs);d=np.diff(ys)/h;m=np.zeros(len(xs));m[0],m[-1]=d[0],d[-1]
    for i in range(1,len(xs)-1): m[i]=0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i])
    i=int(np.clip(np.searchsorted(xs,x)-1,0,len(h)-1));t=(x-xs[i])/h[i]
    return float((1+2*t)*(1-t)**2*ys[i]+t*(1-t)**2*h[i]*m[i]+t*t*(3-2*t)*ys[i+1]+t*t*(t-1)*h[i]*m[i+1])
def loft(n,S,m,ax='z',e=4,r=.1,T=None,par=None,off=0,sub=None,K=150,N=64,bien=None):
    """ax z: (z,nua rong,ytruoc,ysau); ax y: (y,nua rong,zduoi,ztren). r: bo tron hai dau"""
    xs=[q[0] for q in S]; a,b=sub or (xs[0],xs[-1]); rr=r if hasattr(r,'__len__') else(r,r)
    U=sorted(set([a+(b-a)*i/N for i in range(N+1)]+[a+rr[0]*(1-cos(t)) for t in np.linspace(0,pi/2,9)]+[b-rr[1]*(1-cos(t)) for t in np.linspace(0,pi/2,9)]))
    U=[u for i,u in enumerate(U) if i==0 or u-U[i-1]>1e-5]; vs=[];fs=[]
    for u in U:
        w,p,q=[sm(u,xs,[s[i] for s in S]) for i in(1,2,3)]; ins=0
        for d,R in((u-a,rr[0]),(b-u,rr[1])):
            if R and d<R: ins+=R-math.sqrt(max(0,R*R-(R-d)**2))
        w+=off-ins;c=(p+q)/2;h=max((q-p)/2+off-ins,.01);w=max(w,.01)
        for j in range(K):
            t=2*pi*j/K;x=w*math.copysign(abs(cos(t))**(2/e),cos(t));y=c+h*math.copysign(abs(sin(t))**(2/e),sin(t)); vs.append(V((x,y,u)) if ax=='z' else V((x,u,y)))
    L=len(U)
    for i in range(L-1):
        for j in range(K): fs.append((i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j))
    fs+=[tuple(range(K)),tuple(range((L-1)*K,L*K))]
    if bien: vs=[V(bien(v)) for v in vs]
    if T: vs=[T@v for v in vs]
    o=ob(n,vs,fs,m,par); b_=o.modifiers.new('b','BEVEL'); b_.width=.012; b_.segments=2; b_.angle_limit=rad(50); return o
def cay(*os):
    vs=[];fs=[]
    for o in os:
        b=len(vs); w=V() if o.parent in(THAN,XE) else o.parent.location; vs+=[v.co+w for v in o.data.vertices]; fs+=[[b+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
def ban(B,p,d):
    h=B.ray_cast(V(p),V(d).normalized()); return (h[0],h[1]) if h[0] else (None,None)
def mieng(n,B,side,quad,m,out=.016,N=18,e=7,par=None,day=.03):
    """tam om mat: side f/b/t/+1/-1; quad 4 goc (ngang,doc) nguoc chieu kim dong ho tu duoi trai"""
    vs=[];fs=[];A_,B_,C_,D_=quad; last=None; cx,cz=[sum(q[i] for q in quad)/4 for i in(0,1)]; tia=lambda x,z:{'f':((x,-9,z),(0,1,0)),'b':((x,9,z),(0,-1,0)),'t':((x,z,9),(0,0,-1)),1:((9,x,z),(-1,0,0)),-1:((-9,x,z),(1,0,0))}[side]
    last,_=ban(B,*tia(cx,cz)); 
    if not last: print('bo mieng truot',n); return
    for i in range(N+1):
        for j in range(N+1):
            p,q=2*i/N-1,2*j/N-1;k=max(abs(p),abs(q))
            if k>0 and e: l=(abs(p)**e+abs(q)**e)**(1/e);p*=k/l;q*=k/l
            a,b=(p+1)/2,(q+1)/2; x=(A_[0]*(1-a)+B_[0]*a)*(1-b)+(D_[0]*(1-a)+C_[0]*a)*b; z=(A_[1]*(1-a)+B_[1]*a)*(1-b)+(D_[1]*(1-a)+C_[1]*a)*b
            o,d={'f':((x,-9,z),(0,1,0)),'b':((x,9,z),(0,-1,0)),'t':((x,z,9),(0,0,-1)),1:((9,x,z),(-1,0,0)),-1:((-9,x,z),(1,0,0))}[side]
            h,_=ban(B,o,d); h=h or last or V(o); last=h; vs.append(h-V(d)*out)
    for i in range(N):
        for j in range(N): a=i*(N+1)+j;fs.append((a,a+1,a+N+2,a+N+1))
    o=ob(n,vs,fs,m,par);s=o.modifiers.new('s','SOLIDIFY');s.thickness=day;s.offset=0;return o
def vom(n,yc,zc,g,x0,x1,r,a0,a1,m,day=.10,cong=.14,N=44):
    """chan bun om tron: bien dang phong"""
    pr=[];M=14
    for i in range(M+1): t=i/M; pr.append((x0+(x1-x0)*t,r+day+cong*math.sqrt(max(0,1-(max(0,t-.25)/.75)**2.6))))
    pr+=[(x1,r-.02),(x1-.06,r),(x0,r)]; L=len(pr);vs=[];fs=[]
    for i in range(N+1):
        a=rad(a0+(a1-a0)*i/N);e=min(1,min(i,N-i)/7);e=sin(e*pi/2)
        for x,q in pr: q=r+(q-r)*(.35+.65*e); vs.append((g*(x0+(x-x0)*(.86+.14*e)),yc+q*cos(a),zc+q*sin(a)))
    for i in range(N):
        for j in range(L): fs.append((i*L+j,i*L+(j+1)%L,(i+1)*L+(j+1)%L,(i+1)*L+j))
    fs+=[tuple(range(L)),tuple(range(N*L,N*L+L))]; return ob(n,vs,fs,m,bev=.02)
def mi(n,c,r,m,nga=0,nghieng=0,phu=0.,par=None,duoi=False):
    """mi mat: chom cau; phu -1..1 muc che (1 che het nua tren xuong toi giua)"""
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=1); R=rot(0,0,0)
    Rn=M.Rotation(rad(nghieng),3,'Y')@M.Rotation(rad(nga),3,'X'); g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,phu),plane_no=(0,0,1),clear_inner=not duoi,clear_outer=duoi)
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); vs=[V(c)+V([a*b for a,b in zip(Rn@v.co,r)]) for v in bm.verts]; fs=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    o=ob(n,vs,fs,m,par); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.05; s.offset=-1; b=o.modifiers.new('b','BEVEL'); b.width=.015;b.segments=3;b.angle_limit=rad(50); return o
def rang(n,p,huong,ra,l,r,m,par=None,cong=.12,k=20):
    p=V(p);h=V(huong).normalized();ra=V(ra).normalized(); q=lambda t,c:p+h*l*t+ra*l*c*cong
    return tube(n,[q(-.22,-.6),q(0,0),q(.3,.8),q(.6,.8),q(.85,.3),q(1,-.1)],[r*.8,r,r*.96,r*.62,r*.26,.004],m,par,k=k)
def xich(P0,P1,vong,m,n=13,r=.07,par=None):
    P0,P1=V(P0),V(P1); Q=[P0.lerp(P1,t)-V((0,0,vong*4*t*(1-t))) for t in np.linspace(0,1,n+1)]
    for i in range(n):
        a,b=Q[i],Q[i+1];t=(b-a).normalized();s=t.orthogonal().normalized();u=t.cross(s);s=s if i%2 else u;c=(a+b)/2;L=(b-a).length*.72
        tube('Xich',[c+t*L*cos(w)+s*r*sin(w) for w in np.linspace(0,2*pi,21)],r*.27,m,par,k=8)
def lo_xo(a,b,r,d,vong,m,par=None):
    a,b=V(a),V(b);x=(b-a).normalized();s=x.orthogonal().normalized();q=x.cross(s);N=vong*14
    tube('Lo_xo',[a+(b-a)*i/N+(s*cos(i/14*2*pi)+q*sin(i/14*2*pi))*r for i in range(N+1)],d,m,par,k=8)
def gam(L,S,X,Y,bung,xo,nhun=VANG):
    """khung gam, cau, giam xoc. L nang than, S co banh, bung: z day than (he than)"""
    za=.95*S
    for g in(1,-1): box('Xa_gam',(g*.42,0,bung-.06),(.13,2*Y+.9,.17),TOI,bev=.03)
    for y in(-Y-.3,-Y*.4,Y*.4,Y+.3): tube('Xa_ngang',[(-.5,y,bung-.06),(.5,y,bung-.06)],.05,TOI)
    box('Hop_so',(0,0,bung-.2),(.5,.8,.3),TOI,bev=.07)
    for yc in(-Y,Y):
        tube('Cau',[(-X+.2,yc,za),(X-.2,yc,za)],.10*S,TOI,XE); ball('Vi_sai',(0,yc,za),(.20*S,.21*S,.20*S),TOI,par=XE); tube('Truc',[(0,yc,za-L),(0,yc*.15,bung-.2)],.05,THEP)
        for g in(1,-1):
            for dy in(-.24,.24):
                a,b=V((g*(X-.72),yc+dy*.7,za-L-.02)),V((g*.52,yc+dy*1.2,bung+.22)); tube('Ti',[a,b],.04,THEP,k=12); lo_xo(a.lerp(b,.08),a.lerp(b,.9),.09,.022,xo,nhun)
            tube('Giang',[(g*(X-.72),yc,za-L-.08),(g*.42,yc*.25,bung-.08)],.05,nhun)
    for y,t in((-Y,'truoc'),(Y,'sau')):
        for g,s in((1,'P'),(-1,'T')): G=globals().get('BANH',banh)(g*1.38,y,g,f'Banh_{t}_{s}'); G.scale=(S,)*3; G.location=(g*X,y,za)
def xong(ten,L,nen,goc):
    THAN.location.z=L; C.view_layer.update(); gop(); C.view_layer.update()
    ve=[(o.matrix_world@v.co) for o in D.objects if o.type=='MESH' for v in o.data.vertices]
    print(ten,'KICH THUOC',[round(max(v[i] for v in ve)-min(v[i] for v in ve),2) for i in range(3)],'z',round(min(v.z for v in ve),3),'tam giac',sum(len(p.vertices)-2 for o in D.objects if o.type=='MESH' for p in o.data.polygons),flush=True)
    bpy.ops.export_scene.gltf(filepath=ten+'.glb',export_format='GLB',export_yup=True)
    q=sys.argv[-1]=='dep'; sc=C.scene; sc.render.engine='CYCLES'; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
    w=D.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background'].inputs; b[0].default_value=lin('#c9e2ee'); b[1].default_value=.7
    bm=D.meshes.new('san'); R=60; prof=[(-R,0),(11,0)]+[(11+6*sin(a),6-6*cos(a)) for a in np.linspace(0,pi/2,16)]+[(17,40)]
    bm.from_pydata([(x,y,z) for y,z in prof for x in(-R,R)],[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]); [setattr(p,'use_smooth',True) for p in bm.polygons]
    san=D.objects.new('san',bm); sc.collection.objects.link(san); bm.materials.append(mat('San',nen,.8))
    cam=D.objects.new('c',D.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
    for p,to,e,s,h in(((-5,-7,7),(0,0,1.5),1300,3,'#fff0dd'),((7,-5,3.5),(0,0,1.8),550,4,'#ffd0a8'),((3,7,7),(0,0,2.5),1500,3,'#ffe0c0'),((0,-7,.8),(0,-2,1.6),150,3,'#ffffff')):
        l=D.lights.new('l','AREA'); l.energy=e; l.size=s; l.color=lin(h)[:3]; o=D.objects.new('l',l); o.location=p; o.rotation_euler=(V(to)-V(p)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
    thap=o; ben=[q for q in sc.objects if q.type=='LIGHT' and q.location.x>6][0]
    for n,p,to,f in goc:
        san.rotation_euler.z=math.atan2(-p[0],p[1])+pi; thap.hide_render=ben.hide_render=p[1]>0; cam.location=p; cam.data.lens=f; cam.rotation_euler=(V(to)-V(p)).to_track_quat('-Z','Y').to_euler()
        sc.render.resolution_x,sc.render.resolution_y=(1600,1000) if q else (800,500); sc.cycles.samples=56 if q else 12; sc.render.filepath=f'{os.getcwd()}/{"dep" if q else "nhap"}/{ten}_{n}.png'; bpy.ops.render.render(write_still=True)
from mathutils import noise as NZ
def cat(o,*cs):
    """duc hoc banh: (x0,x1,y,z,r)"""
    for x0,x1,y,z,r in cs:
        c=tube('_c',[(x0,y,z),(x1,y,z)],r,DEN,k=64); c.modifiers.clear(); m=o.modifiers.new('c','BOOLEAN'); m.object=c; m.operation='DIFFERENCE'; m.solver='EXACT'; o.modifiers.move(len(o.modifiers)-1,0)
        bpy.ops.object.select_all(action='DESELECT'); C.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.modifier_apply(modifier=m.name); D.objects.remove(c)
def catbox(o,c,s):
    b=box('_b',c,s,DEN,bev=0); m=o.modifiers.new('c','BOOLEAN'); m.object=b; m.operation='DIFFERENCE'; m.solver='EXACT'; o.modifiers.move(len(o.modifiers)-1,0)
    bpy.ops.object.select_all(action='DESELECT'); C.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.modifier_apply(modifier=m.name); D.objects.remove(b)
def lop(c,G,kieu):
    """than lop + gai theo kieu, ban kinh ~.95, nua rong ~.46"""
    w,rt,vai={'duong':(.47,.935,3.2),'may_cay':(.44,.86,2.8),'khong_lo':(.50,.84,2.5)}[kieu]
    U=[]   # nua bien dang tu giua ra hong
    for i in range(25): a=pi/2*i/24*1.28; r=.60+(rt-.60)*math.copysign(abs(cos(a))**(2/vai),cos(a)) if a<pi/2 else .60-.10*(a-pi/2)/.44; x=w*abs(sin(a))**(2/vai) if a<pi/2 else w*(1-.10*((a-pi/2)/.44)**2); U.append((r,x))
    o=rev('Lop',[(r,-x) for r,x in U[::-1]]+U[1:],c,LOP,G,96); b_=bmesh.new();b_.from_mesh(o.data);bmesh.ops.delete(b_,geom=[f for f in b_.faces if len(f.verts)>20],context='FACES');b_.to_mesh(o.data);b_.free()
    P=[V((r,x)) for r,x in U]; d=[0]
    for a,b in zip(P,P[1:]): d.append(d[-1]+(b-a).length)
    def tai(s):
        i=min(max(int(np.searchsorted(d,s))-1,0),len(P)-2); t=(s-d[i])/(d[i+1]-d[i]); p=P[i].lerp(P[i+1],t); q=(P[i+1]-P[i]).normalized(); return p,V((q.y,-q.x))
    vs=[];fs=[];O=V(c)
    def thanh(a0,side,s0,s1,xoe,day,cao,M_=9,cong=1.,tap=.8):
        b=len(vs)
        for i in range(M_):
            t=i/(M_-1); s=s0+(s1-s0)*t; p,n=tai(max(s,0)); a=a0+xoe*t**cong; e=min(1,t/.08+.55,(1-t)/.16+.25)
            for k,(h,wd) in enumerate(((-.03,1),(cao*e,tap))):
                q=p+n*h
                for sg in(-1,1): an=a+sg*day*wd/max(p[0],.6); vs.append(O+V((side*q[1],q[0]*cos(an),q[0]*sin(an))))
        for i in range(M_-1): j=b+i*4; fs.extend([(j,j+1,j+5,j+4),(j+2,j+6,j+7,j+3),(j,j+4,j+6,j+2),(j+1,j+3,j+7,j+5)])
        fs.extend([(b,b+2,b+3,b+1),(b+M_*4-4,b+M_*4-3,b+M_*4-1,b+M_*4-2)])
    dai=d[-1]
    if kieu=='may_cay':
        N=19
        for i in range(N):
            for s in(1,-1): thanh(2*pi*(i+(.5 if s<0 else 0))/N,s,.0,dai*.66,.52,.042,.095,12,1.15,.72)
    elif kieu=='khong_lo':
        N=15
        for i in range(N):
            for s in(1,-1): thanh(2*pi*(i+(.5 if s<0 else 0))/N,s,.0,dai*.76,.46,.066,.115,13,1.3,.70)
    else:
        N=22
        for i in range(N):
            a=2*pi*i/N; j=.03*sin(i*2.4)
            thanh(a,1,-.0,.10,.05,.095,.022,4,1,.9); thanh(a,-1,0,.10,.05,.095,.022,4,1,.9)
            for s in(1,-1): thanh(a+.14+j,s,.135,.265,.10,.10,.024,5,1,.9); thanh(a+j,s,.30,.455,.13,.105,.026,6,1,.88); thanh(a+.05,s,.50,.60,.06,.06,.02,4,1,.7)
    ob('Gai_lop',vs,fs,LOP,G,bev=.010,seg=2)
def banh2(x,y,g,n):
    G=emp(n,(x,y,.95),XE); c=(x,y,.95); lop(c,G,LOP_K); X=lambda r,d:(r,g*d); q=lambda r,a,d:(x+g*d,y+r*cos(a),.95+r*sin(a))
    tube('Nap_trong',[(x-g*.30,y,.95),(x-g*.32,y,.95)],.52,DEN,G,k=48)
    if MAM=='lo':     # mam sau long, lo thung, mui khoan
        rev('Vanh',[X(.50,-.38),X(.56,-.38),X(.56,.42),X(.59,.455),X(.54,.49),X(.49,.45),X(.46,.24),X(.20,.20),X(.03,.20)],c,VANG,G,64)
        for i in range(8): a=2*pi*i/8; ball('Lo',q(.345,a,.222),(.02,.062,.062),DONG,par=G,k=20)
        for i in range(12): a=2*pi*(i+.5)/12; ball('Oc',q(.54,a,.48),(.02,.022,.022),TOI,par=G,k=10)
        tube('Khoan',[q(0,0,.18),q(0,0,.28),q(0,0,.45),q(0,0,.98)],[.20,.19,.135,.004],VANG,G,k=28)
    elif MAM=='dap':  # mam thep dap xe tai cu
        rev('Vanh',[X(.48,-.36),X(.54,-.36),X(.54,.37),X(.57,.41),X(.52,.43),X(.48,.38),X(.45,.20),X(.38,.16),X(.30,.25),X(.20,.27),X(.03,.27)],c,VANG,G,64)
        for i in range(6): a=2*pi*i/6; tube('Khe',[q(.40,a-.17,.20),q(.415,a,.195),q(.40,a+.17,.20)],[.03,.04,.03],DONG,G,k=12)
        for i in range(6): a=2*pi*(i+.5)/6; tube('Oc',[q(.24,a,.25),q(.24,a,.31)],.026,THEP,G,k=6)
        tube('Nap',[q(0,0,.25),q(0,0,.34),q(0,0,.38)],[.13,.12,.07],VANG,G,k=32)
    elif MAM=='gai':  # long sau vang, vong gai thep
        rev('Vanh',[X(.47,-.42),X(.53,-.42),X(.53,.40),X(.60,.44),X(.60,.49),X(.50,.50),X(.45,.44),X(.41,.16),X(.30,.10),X(.20,.16),X(.16,.24),X(.03,.25)],c,SONM,G,64)
        for i in range(10):
            a=2*pi*i/10; P=[q(.55,a,.46),q(.57,a,.52),q(.60,a,.60),q(.66,a,.86)]; tube('De',[q(.545,a,.44),q(.565,a,.53)],.085,TOIG,G,k=6); tube('Gai',P,[.07,.072,.055,.003],THEPG,G,k=6)
        for i in range(8): a=2*pi*i/8; tube('Oc',[q(.24,a,.12),q(.24,a,.20)],.026,TOIG,G,k=6)
    else:             # thung sau, may o dong
        rev('Vanh',[X(.47,-.42),X(.53,-.42),X(.53,.42),X(.58,.47),X(.53,.505),X(.48,.46),X(.445,.10),X(.34,.04),X(.03,.04)],c,VANG,G,64)
        rev('Dia',[X(.32,.05),X(.30,.12),X(.20,.15),X(.17,.26),X(.03,.27)],c,DONG_,G,48); tube('May_o',[q(0,0,.25),q(0,0,.36),q(0,0,.39)],[.11,.10,.06],DONG_,G,k=28)
        for i in range(8): a=2*pi*i/8; tube('Oc',[q(.25,a,.12),q(.25,a,.19)],.028,THEP,G,k=6); tube('Gan',[q(.33,a+.39,.06),q(.45,a+.39,.20)],.032,VANG,G,k=10)
    return G
BANH=banh2
def fb(p,t,o=4): return NZ.fractal(p*t,1.,2.,o)
def cu(bang):
    """mau ban, xuoc, gi vao dinh luoi. bang[ten vat lieu]=ham(p,canh,n)->(mau,ti le son)"""
    for o in [o for o in D.objects if o.type=='MESH']:
        me=o.data; m=me.materials[0]; k=m.name.split('.')[0]; f=bang.get(k)
        if not f: continue
        N=len(me.vertices); co=np.empty(N*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);no=np.empty(N*3);me.vertex_normals.foreach_get('vector',no);no=no.reshape(-1,3)
        E=np.empty(len(me.edges)*2,int);me.edges.foreach_get('vertices',E);E=E.reshape(-1,2);d=co[E[:,1]]-co[E[:,0]];l=np.linalg.norm(d,axis=1)+1e-9;dn=no[E[:,1]]-no[E[:,0]];kv=(dn*d).sum(1)/l**2
        c_=np.zeros(N);ct=np.zeros(N); np.add.at(c_,E[:,0],kv);np.add.at(c_,E[:,1],kv);np.add.at(ct,E.ravel(),1);c_/=np.maximum(ct,1); W=np.array(o.matrix_world); pw=co@W[:3,:3].T+W[:3,3]; nw=no@W[:3,:3].T
        mau=np.ones((N,4),'f');tl=np.zeros(N,'f')
        for i in range(N): mau[i,:3],tl[i]=f(V(pw[i]) if not k=='Lop' else V(co[i]),float(c_[i]),nw[i])
        a=me.color_attributes.new('Mau','FLOAT_COLOR','POINT');a.data.foreach_set('color',mau.ravel())
        for u in list(me.uv_layers): me.uv_layers.remove(u)
        u=me.uv_layers.new(name='son'); vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);uv=np.zeros((len(vi),2),'f');uv[:,0]=tl[vi];u.data.foreach_set('uv',uv.ravel())
        nt=m.node_tree
        if not nt.nodes.get('mau'): n=nt.nodes.new('ShaderNodeVertexColor');n.name='mau';n.layer_name='Mau';nt.links.new(n.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
L3=lambda h:np.array(lin(h)[:3])
def bk(a,b,x): t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
def vi_mo(ds,sau=.15,ti=60,nham=.25):
    """chi cho anh chup: bump min, do nham loang"""
    for n in ds:
        for m in D.materials:
            if m.name.split('.')[0]!=n: continue
            nt=m.node_tree;L=nt.links;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeNewGeometry');z=nt.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=ti;z.inputs['Detail'].default_value=8;L.new(tc.outputs['Position'],z.inputs['Vector'])
            bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=sau;bp.inputs['Distance'].default_value=.02;L.new(z.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
            z2=nt.nodes.new('ShaderNodeTexNoise');z2.inputs['Scale'].default_value=3.5;z2.inputs['Detail'].default_value=10;z2.inputs['Roughness'].default_value=.7;L.new(tc.outputs['Position'],z2.inputs['Vector']);mr=nt.nodes.new('ShaderNodeMapRange');r=b.inputs['Roughness'].default_value
            mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.65;mr.inputs[3].default_value=max(.05,r-nham*.4);mr.inputs[4].default_value=min(1,r+nham);L.new(z2.outputs[0],mr.inputs[0]);L.new(mr.outputs[0],b.inputs['Roughness'])
def xuat(ten,L,bang):
    THAN.location.z=L; C.view_layer.update(); gop(); C.view_layer.update(); cu(bang)
    ve=[(o.matrix_world@v.co) for o in D.objects if o.type=='MESH' for v in o.data.vertices]
    print(ten,'KICH THUOC',[round(max(v[i] for v in ve)-min(v[i] for v in ve),2) for i in range(3)],'z',round(min(v.z for v in ve),3),'tam giac',sum(len(p.vertices)-2 for o in D.objects if o.type=='MESH' for p in o.data.polygons),flush=True)
    bpy.ops.export_scene.gltf(filepath=ten+'.glb',export_format='GLB',export_yup=True)
def den(kieu,p,to,e,s,h,goc=60):
    l=D.lights.new('l',kieu); l.energy=e; l.color=lin(h)[:3]
    if kieu=='AREA': l.size=s
    elif kieu=='SUN': l.angle=s
    else: l.shadow_soft_size=s; l.spot_size=rad(goc); l.spot_blend=.6
    o=D.objects.new('l',l); o.location=p; o.rotation_euler=(V(to)-V(p)).to_track_quat('-Z','Y').to_euler(); C.scene.collection.objects.link(o); return o
def vat(n,vs,fs,m,smooth=True): me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs);me.materials.append(m);[setattr(p,'use_smooth',smooth) for p in me.polygons];o=D.objects.new(n,me);C.scene.collection.objects.link(o);return o
def dat(m,h1,h2,ti,keo=(1,1,1),sau=.4,nham=.9):
    nt=m.node_tree;L=nt.links;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeNewGeometry');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=keo;L.new(tc.outputs['Position'],mp.inputs[0]);z=nt.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=ti;z.inputs['Detail'].default_value=12;z.inputs['Roughness'].default_value=.65;L.new(mp.outputs[0],z.inputs[0])
    r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.68;r.color_ramp.elements[0].color=lin(h1);r.color_ramp.elements[1].color=lin(h2);L.new(z.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=sau;bp.inputs['Distance'].default_value=.06;L.new(z.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);b.inputs['Roughness'].default_value=nham
def troi(moc,manh,may=0.):
    w=D.worlds.new('w');C.scene.world=w;w.use_nodes=True;nt=w.node_tree;L=nt.links;tc=nt.nodes.new('ShaderNodeTexCoord');s=nt.nodes.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],s.inputs[0]);r=nt.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].position,e[1].position=moc[0][0],moc[-1][0];e[0].color,e[1].color=lin(moc[0][1]),lin(moc[-1][1])
    for p,h in moc[1:-1]: q=e.new(p);q.color=lin(h)
    src=s.outputs[2]
    if may:
        mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.,1.,4.);L.new(tc.outputs['Generated'],mp.inputs[0]);z=nt.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=2.2;z.inputs['Detail'].default_value=9;L.new(mp.outputs[0],z.inputs[0]);a=nt.nodes.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=may;a.inputs[2].default_value=-may/2;L.new(z.outputs[0],a.inputs[0]);b=nt.nodes.new('ShaderNodeMath');L.new(a.outputs[0],b.inputs[0]);L.new(src,b.inputs[1]);src=b.outputs[0]
    L.new(src,r.inputs[0]);L.new(r.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs[1].default_value=manh
def da_vun(N,m,kt,vung,hat,tranh=3.0,san=0):
    rg=np.random.default_rng(hat);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);B=[v.co.copy() for v in bm.verts];F=[[v.index for v in f.verts] for f in bm.faces];bm.free();vs=[];fs=[]
    for i in range(N):
        x,y=rg.uniform(*vung[0]),rg.uniform(*vung[1])
        if abs(x)<tranh and abs(y)<tranh+.6 and i%3: continue
        s=kt*rg.pareto(2.4)*.5+kt*.35;s=min(s,kt*4);h=V(rg.uniform(-9,9,3));b=len(vs);vs+=[V((x,y,san+s*.25))+V((v.x*s,v.y*s*.85,v.z*s*.6))*(1+.45*NZ.noise(v*1.3+h)) for v in B];fs+=[[b+j for j in f] for f in F]
    return vat('Da',vs,fs,m,False)
def chup(ten,goc):
    """goc: (ten, vi tri, nhin vao, tieu cu, nghieng do, khau do f hoac 0)"""
    q='dep' in sys.argv; sc=C.scene; sc.render.engine='CYCLES'; sc.cycles.use_denoising=True; sc.cycles.max_bounces=6; sc.view_settings.view_transform='Standard' if globals().get('TUOI') else 'AgX'; sc.view_settings.look='None' if globals().get('TUOI') else 'AgX - Medium High Contrast'
    cam=D.objects.new('c',D.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
    for n,p,to,f,ng,kd in goc:
        cam.location=p; cam.data.lens=f; cam.rotation_euler=((V(to)-V(p)).to_track_quat('-Z','Y').to_matrix()@M.Rotation(rad(ng),3,'Z')).to_euler(); cam.data.dof.use_dof=bool(kd); cam.data.dof.focus_distance=(V(to)-V(p)).length-2.2; cam.data.dof.aperture_fstop=kd or 8
        sc.render.resolution_x,sc.render.resolution_y=(1600,900) if q else (768,432); sc.cycles.samples=48 if q else 14; sc.render.filepath=f'{os.getcwd()}/{"dep" if q else "nhap"}/{ten}_{n}.png'; bpy.ops.render.render(write_still=True)
    sys.stdout.flush(); os._exit(0)
CAO_SU=lambda bui,den_:(lambda p,c,n:((den_+(bui-den_)*min(1,max(0,(.60 if math.hypot(p.y,p.z)<.885 else .16)+.55*fb(p,3.))))*(1+.25*fb(p,14,2)),0))
