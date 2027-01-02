exec(open('tv2.py').read())
LOP_K='khong_lo';MAM='gai'
SON=mat('Son','#f0b400',.42,0,0,.3); SONM=mat('Mam','#f2bd10',.4,0,0,.4); THEPG=mat('Thep_gi','#a8a9ac',.36,.85); TOIG=mat('Toi_gi','#33323a',.5,.6); GI=mat('Gi','#7d4a30',.55,.6); CHU=mat('Chu','#101014',.6)
LUOI_=mat('Luoi','#d01420',.28,0,0,.7); HONGD=mat('Hong_do','#4a0508',.5); MDO=mat('Mat_do','#ff1206',.3,0,1.6); MCAM=mat('Mat_cam','#ff6a08',.3,0,5); MVANG=mat('Mat_vang','#ffd23a',.3,0,8); CUA=mat('Cua_lua','#ff3a10',.4,0,2.4); DDO=mat('Den_do','#ff1a1a',.25,0,1.6); DVANG=mat('Den_vang','#ffb31a',.25,0,1.8)
HAM.location=(0,-1.7,1.5)
L,S,X=1.02,1.42,2.18; YS=((-2.05,'truoc'),(1.25,'giua'),(4.05,'sau')); za=.95*S
def dh(a,b): return (V(b)-V(a)).normalized().to_track_quat('Y','Z').to_matrix()
def giap(a,b,w,h,m,t0=0,t1=1,off=(0,0,0),par=None,bev=.05,tap=(.86,.9)):
    a,b=V(a),V(b);R=dh(a,b);p,q=a.lerp(b,t0),a.lerp(b,t1); return box('Giap',(p+q)/2+R@V(off),(w,(q-p).length,h),m,R,par,bev,tap)
def chu(s,co,p,R,m,day=.012,hep=1.):
    c=D.curves.new('c','FONT');c.body=s;c.size=co;c.align_x='CENTER';c.align_y='CENTER';c.extrude=day
    if FONT: c.font=D.fonts.load(FONT)
    o=D.objects.new('c',c);C.scene.collection.objects.link(o);C.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()));vs=[V(p)+R@V((v.co.x*hep,v.co.y,v.co.z)) for v in me.vertices];fs=[tuple(f.vertices) for f in me.polygons];D.objects.remove(o);return ob('Chu',vs,fs,m,smooth=False)
import glob
FONT=next((f for p in('*iberation*arrow*old.ttf','*ondensed-Bold.ttf','*SansCondensed-Bold*','*Sans-Bold.ttf') for f in glob.glob('/usr/share/fonts/**/'+p,recursive=True)),None); print('font',FONT)
# ---- thung xe buyt
th=loft('Thung',[(-1.62,1.16,1.95,3.98),(1.,1.18,1.9,4.05),(4.55,1.15,1.95,3.98)],SON,'y',5.5,(.05,.12),K=180,N=110); B=cay(th)
mat_=lambda g,y,z,o=0.: ban(B,(g*9,y,z),(-g,0,0))[0]+V((g*o,0,0))
for g in(1,-1):
    for z,r in((3.72,.035),(2.90,.045),(2.50,.045),(2.05,.06)): tube('Nep',[mat_(g,y,z) for y in np.linspace(-1.56,4.5,24)],r,TOIG,k=6)
    for z in(2.97,2.57):
        for y in np.arange(-1.45,4.5,.30): ball('Dinh',mat_(g,y,z+.02),(.018,.022,.022),TOIG,k=8)
    for i in range(7):
        y0=-1.38+.83*i; q=[(y0,3.02),(y0+.68,3.02),(y0+.68,3.64),(y0,3.64)]
        mieng('Khung_cua',B,g,[(y0-.06,2.96),(y0+.74,2.96),(y0+.74,3.70),(y0-.06,3.70)],TOIG,.012,8,14); mieng('Cua',B,g,q,CUA,.034,8,14,day=.02)
        for k in(.25,.5,.75): tube('Song',[mat_(g,y0+.68*k,z,.06) for z in(3.0,3.33,3.66)],.020,DEN,k=6)
        tube('Song',[mat_(g,y0-.02,3.33,.065),mat_(g,y0+.70,3.33,.065)],.022,DEN,k=6)
        rg=np.random.default_rng(i); mieng('Toi',B,g,[(y0+.02,3.02),(y0+.66,3.02),(y0+.66,3.10+.2*rg.random()),(y0+.02,3.10+.3*rg.random())],HONGD,.047,6,0,day=.008)
    R=M(((0,0,g),(g,0,0),(0,1,0))) ; chu('NIGHTMARE SCHOOL',.32,(g*1.20,1.95,2.70),R,CHU); chu('13',.32,(g*1.20,-.72,2.70),R,CHU)
    # ong xa chu U xep hang
    for i in range(7):
        y=-.62+.30*i; P=bez((g*1.05,y,2.42),(g*1.95,y-.05,2.62),(g*2.0,y+.05,1.72),(g*1.05,y+.05,1.78),26); tube('Ong_u',P,[.125+.010*(k%2) for k in range(26)],GI,k=18)
    tube('Ong_gop',[(g*1.28,1.3,1.78),(g*1.30,2.2,1.74),(g*1.34,3.2,1.74)],.13,GI,k=18)
    box('Hop_gam',(g*1.02,2.7,1.78),(.36,1.1,.42),TOIG,bev=.05)
# mai: van giap + vay gai
def vay(y,z,c,d,m,x=0.,ngh=0.,par=None):
    pr=[(-.50,0),(-.34,.34),(-.02,.72),(.40,1.0),(.30,.62),(.34,.28),(.50,0)];vs=[];n=len(pr)
    for s in(-1,1):
        for a,b in pr: vs.append(V((x,y,z))+rot(0,ngh,0)@V((s*.11*c*(1-b*.85),a*d,b*c)))
    return ob('Vay',vs,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,par,bev=.02,seg=2)
for i,(y,c) in enumerate(((-.75,.80),(.15,1.12),(1.05,1.18),(1.95,.95),(2.8,.75),(3.6,.55))):
    vay(y,4.02,c,.78,SON)
    for g in(1,-1): box('Van',(g*.30,y+.02,4.07),(.56,.80,.10),TOIG,rot(4,g*24,g*9),bev=.03); vay(y+.30,3.98,c*.42,.42,TOIG,g*.56,g*24)
# ---- buong lai
box('Khung_tran',(0,-1.72,3.98),(2.56,.62,.20),TOIG,bev=.05); box('Hop_bien',(0,-1.72,4.42),(2.42,.66,.74),TOIG,bev=.11,tap=(.90,.86)); box('Bien',(0,-2.045,4.42),(1.30,.05,.50),SON,rot(4),bev=.02); chu('SCHOOL BUS',.29,(0,-2.085,4.42),rot(86),CHU,hep=.66)
for x,m in((-1.0,DDO),(-.76,DVANG),(.76,DVANG),(1.0,DDO)): tube('Chup',[(x,-1.98,4.42),(x,-2.06,4.42)],.135,DEN,k=28); ball('Den',(x,-2.05,4.42),(.105,.07,.105),m,k=24)
box('Mat_truoc',(0,-1.62,3.42),(2.2,.12,1.05),CHU,bev=.03)
for g in(1,-1):
    box('Cot_A',(g*1.14,-1.70,3.42),(.24,.30,1.10),TOIG,bev=.04); box('Cot_B',(g*1.16,-1.45,3.05),(.20,.34,.5),TOIG,bev=.04)
    # mat ruc lua: hanh nhan xech
    c=V((g*.57,-1.70,3.36)); R=rot(0,g*-19,0)
    vs=[];fs=[];N=40
    for k in range(6):
        for j in range(N): a=2*pi*j/N; s=1-k/5*.999; x=.50*cos(a)*(1+.0*sin(a)); z=.235*sin(a)*(abs(sin(a))**.25)*(1-.25*g*cos(a)*0); vs.append(c+R@V((x*s,-.11*(1-s*s)-.02,z*s)))
    for k in range(5):
        for j in range(N): fs.append((k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j))
    ob('Mat',vs,fs,MDO); e=c+R@V((-g*.07,-.11,-.01))
    for r,o,m in((.190,0,MCAM),(.135,.014,MVANG),(.095,.026,MCAM),(.048,.040,DONG)): tube('Long_mat',[e+V((0,-o,0)),e+V((0,-o-.018,0))],[r,r*.96],m,k=36)
    a,b=V((g*1.22,-1.86,3.98)),V((g*.03,-1.98,3.36)); giap(a,b,.30,.34,TOIG,-.02,1.02,bev=.05,tap=(.8,1)); giap(a,b,.20,.12,TOIG,.12,.62,(0,0,.19),bev=.03)
    box('Ma',(g*.66,-1.80,3.03),(1.05,.20,.14),TOIG,rot(0,g*-10,0),bev=.04)
box('Song_mui',(0,-1.94,3.18),(.20,.24,.50),TOIG,rot(-8),bev=.04)
# ---- mui xe = ham tren
mu=loft('Mui',[(-3.95,.80,2.52,2.72),(-3.6,.95,2.44,2.86),(-2.7,1.03,2.36,3.02),(-1.55,1.10,2.28,3.12)],SON,'y',3.8,(.14,0)); BM=cay(mu)
for g in(1,-1):
    for x in(.22,.50): mieng('Soc',BM,'t',[(g*x-.085,-3.35),(g*x+.085,-3.35),(g*x+.10,-2.45),(g*x-.10,-2.45)],CHU,.006,14,0,day=.012)
    tube('Nep_mui',[ban(BM,(g*.86,y,9),(0,0,-1))[0] for y in np.linspace(-3.6,-1.7,16)],.022,SON,k=8)
    for y,h in((-3.45,.50),(-2.9,.34)): p=ban(BM,(g*9,y,2.70),(-g,0,0))[0]; rang('Sung',p+V((-g*.03,0,0)),(g*.42,.10,1),(0,1,0),h,.13,TOIG,cong=.1,k=6)
    giap((g*1.10,-1.50,2.35),(g*1.45,-1.15,3.55),.16,.46,TOIG,0,1,bev=.03,tap=(.5,.25))
    tube('Den_pha_',[(g*.72,-3.78,2.62),(g*.72,-3.93,2.62)],.10,TOIG,k=20)
# hong: vom do, hong
box('Hong',(0,-1.72,1.95),(1.9,.16,1.0),HONGD,bev=.05); loft('Vom',[(-3.72,.74,2.32,2.48),(-1.6,.95,2.18,2.42)],HONGD,'y',4,(.05,0))
for g in(1,-1): box('Ma_hong',(g*1.0,-1.95,1.92),(.16,.62,1.0),TOIG,bev=.05)
for g in(1,-1): box('Thanh_mieng',(g*.80,-2.45,1.88),(.08,1.5,.98),HONGD,bev=.02)
def day_rang(pts,hu,par):
    for (x,y,z,l,r,nx,ny) in pts: tube('Rang',[(x,y,z-hu*.10),(x,y,z),(x+nx*.02,y+ny*.02,z+hu*l*.35),(x+nx*.03,y+ny*.03,z+hu*l*.7),(x,y,z+hu*l)],[r*1.2,r*1.36,r*1.15,r*.60,.004],THEPG,par,k=6); tube('Loi',[(x,y,z-hu*.10),(x,y,z+hu*.05)],r*1.55,TOIG,par,k=8)
T=[]
for i,x in enumerate(np.linspace(-.70,.70,8)): T.append((x,-3.80+.13*(abs(x)/.7)**3,2.46,(.48,.42,.56,.44,.44,.56,.42,.48)[i],.095,0,-1))
for g in(1,-1):
    for y,l in((-3.50,.74),(-3.20,.46),(-2.90,.56),(-2.60,.40),(-2.30,.46)): T.append((g*(.90+.06*(y+3.5)),y,2.40,l,.10,g,0))
day_rang(T,-1,THAN)
# ---- ham duoi + can thep
loft('Ham',[(-3.78,.84,1.02,1.34),(-3.2,.96,.98,1.36),(-1.7,1.0,1.02,1.42)],SON,'y',4.5,(.08,0),par=HAM); loft('Loi_do',[(-3.66,.76,1.26,1.43),(-1.75,.86,1.30,1.50)],HONGD,'y',4,(.05,0),par=HAM)
for z,y,h in((1.28,-3.95,.24),(.92,-3.98,.20)): box('Can',(0,y,z),(2.36,.20,h),TOIG,par=HAM,bev=.035)
for x in(-1.1,-.42,.42,1.1): box('Tru',(x,-4.06,1.10),(.17,.16,.66),TOIG,par=HAM,bev=.03)
for g in(1,-1): box('Can_hong',(g*1.12,-3.05,1.20),(.20,1.9,.26),TOIG,par=HAM,bev=.035); tube('Xi_lanh',[(g*1.14,-1.65,1.95),(g*1.14,-2.55,1.38)],.055,THEPG,HAM,k=12)
T=[]
for i,x in enumerate((-.74,-.50,-.24,.06,.30,.54,.76)): T.append((x,-3.66+.06*(abs(x)/.7)**3,1.40,(.66,.40,.50,.30,.34,.50,.66)[i],.10,0,-1))
for g in(1,-1):
    for y,l in((-3.30,.44),(-2.98,.58),(-2.66,.38),(-2.34,.44)): T.append((g*.88,y,1.42,l,.10,g,0))
day_rang(T,1,HAM)
# luoi dai uon
P=bez((0,-1.85,1.72),(-.05,-3.2,2.30),(.10,-4.1,2.10),(.45,-4.85,1.30),30)[:-1]+bez((.45,-4.85,1.30),(.62,-5.2,.93),(.95,-5.45,.95),(1.35,-5.55,1.22),18); N=len(P);K=28;vs=[];fs=[];si=V((1,0,0))
for i,p in enumerate(P):
    t=(P[min(i+1,N-1)]-P[max(i-1,0)]).normalized(); si=(si-t*si.dot(t)).normalized(); up=si.cross(t); up=up if up.z>=-.2 else -up; u=i/(N-1); w=.50*(1-u**2.4)**.85+.004; h=.21*(1-u**3)+.003
    for j in range(K):
        a=2*pi*j/K; x=cos(a);z=sin(a); z-= .55*math.exp(-(x/.16)**2)*max(z,0); q=p+si*w*x+up*h*z; q+=up*.022*NZ.cell(q*13)*(z>0)*(1-u); vs.append(q)
for i in range(N-1):
    for j in range(K): fs.append((i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j))
ob('Luoi',vs,fs,LUOI_,HAM,sub=1)
# ---- tay cua (truoc) va tay cang (sau)
def khop(p,r,w,m=TOIG,ax=V((1,0,0)),par=None): tube('Khop',[V(p)-ax*w/2,V(p)+ax*w/2],r,m,par,k=20); tube('Khop2',[V(p)-ax*(w/2+.04),V(p)+ax*(w/2+.04)],r*.55,THEPG,par,k=12)
CUAS=[]
for g,s in((1,'P'),(-1,'T')):
    a,b,c,d=V((g*1.15,-1.05,2.38)),V((g*2.35,-1.95,2.78)),V((g*2.95,-3.25,2.40)),V((g*3.02,-4.15,1.52))
    ball('Vai',a,(.36,.36,.36),TOIG,k=24); tube('Loi',[a,b],.17,DEN,k=14); tube('Loi',[b,c],.15,DEN,k=14); tube('Loi',[c,d],.12,DEN,k=14)
    giap(a,b,.50,.50,TOIG,.22,.62); giap(a,b,.60,.58,SON,.50,.95,bev=.09); khop(b,.30,.62); giap(b,c,.54,.50,SON,.16,.62,bev=.09); giap(b,c,.44,.42,TOIG,.58,.94); giap(b,c,.30,.10,TOIG,.22,.5,(0,0,.27),bev=.03)
    tube('Xl',[b+V((g*.1,0,.34)),c+V((g*.1,.1,.26))],.055,THEPG,k=12); khop(c,.25,.56); giap(c,d,.34,.42,SON,.15,.78,(g*.12,0,0),bev=.08); giap(c,d,.24,.30,TOIG,.45,1.02,(g*.22,0,0),bev=.05)
    G=emp('Gia_cua_'+s,d,THAN); Z=emp('Cua_'+s,(0,0,0),G); o=V((0,0,0)); r0=.98
    vs=[];NR=20
    pr=[]
    for i in range(NR):
        a0=2*pi*i/NR; w=2*pi/NR; pr+=[(r0*.84,a0),(r0*.97,a0+w*.40),(r0*1.10,a0+w*.98),(r0*.86,a0+w*.985)]
    for x,k in((-.035,1),(.035,1)): vs+=[V((x,r*cos(w),r*sin(w))) for r,w in pr]
    n=len(pr); ob('Dia',vs,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],THEPG,Z,smooth=False,bev=.008,seg=1)
    for q in(-1,1):
        rev('Mang',[(.02,q*.06),(.42,q*.06),(.44,q*.04)] if q>0 else [(.44,q*.04),(.42,q*.06),(.02,q*.06)],o,TOIG,Z,40); rev('Vong_v',[(.30,q*.055),(.30,q*.095),(.37,q*.095),(.37,q*.055)],o,SON,Z,40)
        for i in range(8): w=2*pi*i/8; ball('Dv',(q*.06,.40*cos(w),.40*sin(w)),(.014,.018,.018),THEPG,par=Z,k=8)
        for i in range(5): w=2*pi*i/5; tube('Lo',[(q*.034,.62*cos(w),.62*sin(w)),(q*.038,.62*cos(w),.62*sin(w))],.07,DEN,Z,k=16)
    khop(d,.15,.46,TOIG,par=G); box('Cang',d+V((g*.20,.20,.20)),(.14,.95,.36),SON,rot(45),G,.06); box('Cang2',d+V((g*.285,.10,.10)),(.06,.66,.20),TOIG,rot(45),G,.03)
    G.rotation_euler.z=rad(g*-36); CUAS.append(G)
    # tay cang
    p=[V((g*1.12,4.1,2.05)),V((g*1.42,4.15,3.35)),V((g*2.30,4.25,4.35)),V((g*3.35,3.95,4.62)),V((g*3.95,3.55,4.25))]
    tube('Tru',[p[0],p[1]],.24,TOIG,k=10); 
    for t in(.2,.45,.7): q=p[0].lerp(p[1],t); tube('Dai',[q,q+(p[1]-p[0]).normalized()*.16],.31,DEN,k=10)
    khop(p[1],.34,.5,ax=V((0,1,0))); tube('Loi',[p[1],p[2]],.19,DEN,k=12); giap(p[1],p[2],.56,.52,SON,.18,.52,bev=.09); giap(p[1],p[2],.62,.60,TOIG,.55,.96,bev=.08); giap(p[1],p[2],.30,.10,DDO,.64,.86,(0,0,.31),bev=.02)
    khop(p[2],.30,.56,ax=V((0,1,0))); tube('Loi',[p[2],p[3]],.17,DEN,k=12); giap(p[2],p[3],.52,.48,TOIG,.10,.45,bev=.08); giap(p[2],p[3],.56,.50,SON,.42,.92,bev=.09); khop(p[3],.25,.5,ax=V((0,1,0))); tube('Loi',[p[3],p[4]],.14,DEN,k=12); giap(p[3],p[4],.44,.40,SON,.1,.7,bev=.07); ball('Ban_tay',p[4],(.24,.24,.24),TOIG,k=16)
    for u,(dx,dy) in enumerate(((.50,-.35),(.15,-.62),(-.42,-.10))):
        q0=p[4]; q1=q0+V((g*dx*.8,dy*.8,.05)); q2=q0+V((g*dx*1.25,dy*1.25,-.45)); q3=q0+V((g*dx*.85,dy*.85,-1.25)); tube('Dot',[q0,q1],.10,TOIG,k=8); ball('Kn',q1,(.13,.13,.13),SON,k=12); Q=bez(q1,q1+V((g*dx*.5,dy*.5,-.05)),q2+V((g*dx*.3,dy*.3,-.2)),q3,16); tube('Vuot',Q,[.125,.14,.145,.145,.14,.135,.13,.12,.11,.10,.085,.07,.055,.04,.02,.003],THEPG,k=6)
    vom('Vom_sau',YS[2][0],za-L,g,1.62,2.30,1.52,48,140,TOIG,.06,.08)
    for a in(60,80,100,120): a=rad(a); d_=V((0,cos(a),sin(a))); rang('Gv',V((g*1.95,YS[2][0],za-L))+d_*1.62,d_,(0,1,0),.34,.10,THEPG,cong=0,k=6)
# sau xe, ong khoi
tube('Ong_khoi',[(.72,4.35,3.9),(.72,4.38,4.6),(.72,4.50,4.85)],[.13,.13,.16],GI,k=20); tube('Ong_khoi',[(-.72,4.35,3.9),(-.72,4.38,4.6),(-.72,4.50,4.85)],[.13,.13,.16],GI,k=20)
mieng('Cua_sau',B,'b',[(-.5,2.2),(.5,2.2),(.46,3.6),(-.46,3.6)],TOIG,.02,14,9); mieng('Kinh_sau',B,'b',[(-.36,2.95),(.36,2.95),(.33,3.45),(-.33,3.45)],CUA,.045,10,8)
for g in(1,-1): ball('Dh',(g*.85,4.55,3.5),(.12,.06,.12),DDO,k=20); ball('Dh',(g*.85,4.55,2.3),(.12,.06,.12),DDO,k=20)
box('Can_sau',(0,4.72,1.75),(2.3,.2,.28),TOIG,bev=.04)
# ---- gam 3 cau
for g in(1,-1): box('Xa',(g*.55,.45,1.72),(.20,8.0,.26),TOIG,bev=.03)
for y in(-3.2,-1,.2,2.6,4.3): box('Ng',(0,y,1.70),(1.2,.14,.18),TOIG,bev=.02)
box('May',(0,-.4,1.35),(.9,1.5,.55),TOIG,bev=.08); tube('Cd',[(0,-2.05,za-L),(0,0,1.25)],.07,THEPG); tube('Cd',[(0,.4,1.25),(0,1.25,za-L),(0,4.05,za-L)],.07,THEPG)
for y,t in YS:
    tube('Cau',[(-X+.3,y,za),(X-.3,y,za)],.17,TOIG,XE); ball('Vs',(0,y,za),(.34,.34,.34),TOIG,par=XE,k=24)
    for g,s in((1,'P'),(-1,'T')):
        for dy in(-.3,.3): a,b=V((g*1.18,y+dy*.7,za-L+.05)),V((g*.72,y+dy,1.95)); tube('Ti',[a,b],.055,THEPG,k=12); lo_xo(a.lerp(b,.1),a.lerp(b,.92),.125,.032,8,SON)
        G=banh2(g*1.38,y,g,f'Banh_{t}_{s}'); G.scale=(S,)*3; G.location=(g*X,y,za)
v_=L3('#f5b200');den_=L3('#211f22');gi=L3('#6b3418');bun=L3('#4a3220')
def fson(p,c,n):
    s=1+.16*fb(p,1.8)+.07*fb(p,16,2); m=v_*s;w=s
    k=bk(.36,.43,fb(p+V((4,1,0)),4.2,6)+.007*max(c,0)); m=m*(1-k)+(den_ if fb(p,3)>-.05 else gi)*(1+.4*fb(p,12,3))*k; w*=1-k
    e=bk(12,22,c+15*fb(p,8,3)); m=m*(1-e*.85)+den_*1.3*e*.85; w*=1-.85*e
    d=.42*bk(.15,.9,(3.4-p.z)*.25+.6*fb(p+V((0,9,0)),1.5)); m=m*(1-d)+bun*d; return m,w*(1-d)
def don(h,b,a,ns=3.,lo=-.05,hi=.4):
    h=L3(h);return lambda p,c,n:((lambda d:(h*(1-d)+b*d)*(1+.3*fb(p,8,3)))(a*bk(lo,hi,fb(p+V((3,0,1)),ns)))+h*.8*bk(14,26,c),0)
def fluoi(p,c,n): return L3('#d3121f')*(1+.5*fb(p,7,3)),0
xuat('xe_buyt',L,dict(Son=fson,Mam=fson,Thep_gi=don('#b4b5b8',gi,.75,3.4,.05,.35),Toi_gi=don('#3a3942',gi,.55,2.6,.1,.45),Gi=don('#8f7564',gi,.9,3.),Luoi=fluoi,Lop=CAO_SU(L3('#3a3532'),L3('#17171a'))))
vi_mo(['Son','Mam','Thep_gi','Toi_gi','Gi'],.10,40,.28); vi_mo(['Lop'],.25,70,.1)
TL=1.5; XE.scale=(TL,)*3; C.view_layer.update()
def them_xe_con(p,z,mau=None):
    tr=set(D.objects); bpy.ops.import_scene.gltf(filepath='xe_thuong.glb'); moi=[o for o in D.objects if o not in tr]; g_=[o for o in moi if o.parent is None][0]; g_.rotation_mode='XYZ'; g_.location=p; g_.rotation_euler=(0,0,rad(z))
    if mau:
        for o in moi:
            if o.type=='MESH':
                for s in o.material_slots:
                    if s.material.name.startswith('Son'): s.material=s.material.copy(); s.material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=lin(mau)
TT=sys.argv[1] if len(sys.argv)>1 else 'pho'
if TT=='trang':
    C.scene.view_settings.exposure=-.55
    troi([(-1,'#ffffff'),(1,'#ffffff')],1.42); vat('San',[(-300,-300,0),(300,-300,0),(300,300,0),(-300,300,0)],[(0,1,2,3)],mat('San','#ffffff',.9)); den('AREA',(-11,-15,15),(0,0,4),3900,6,'#fff8ee'); den('AREA',(14,-8,8),(0,0,4),2200,7,'#ffffff'); den('AREA',(4,15,14),(0,0,5),4500,6,'#ffffff')
    goc=[('trang',(-13.4,-18.6,5.4),(.5,-.9,4.1),36,0,0)]
else:
    troi([(-.05,'#2b2a33'),(.03,'#f0a070'),(.2,'#a98a9a'),(.5,'#4d5a80'),(1,'#27304d')],.8,.15)
    m=mat('San','#3a3a40',.7); dat(m,'#2b2b30','#4c4b50',1.2,(1,1,1),.12,.62); vat('San',[(-200,-120,0),(200,-120,0),(200,200,0),(-200,200,0)],[(0,1,2,3)],m); vg=mat('Vach','#e8e2d0',.7)
    for x in(-7.5,7.5): 
        for y in range(-40,90,7): box('V',(x,y,.008),(.22,3.2,.016),vg,bev=0)
    rg=np.random.default_rng(7); nha=[mat('Nha',h,.8) for h in('#5d5668','#6e5a58','#4c566b','#75685e')]; sang_=mat('Cs','#ffc878',.5,0,2.2)
    for s in(1,-1):
        for i in range(13):
            y=-10+i*9.5; w,h=rg.uniform(8,11),rg.uniform(10,30); x=s*(22+w/2+rg.uniform(0,2)); box('Nha',(x,y,h/2),(w,9,h),nha[i%4],bev=.1)
            for z in np.arange(2.2,h-1,2.6):
                for d in(-3,-1,1,3):
                    if rg.random()<.45: box('Cs',(x-s*w/2,y+d,z),(.1,1.2,1.5),sang_,bev=0)
        box('Via',(s*19.5,30,.12),(6,110,.24),mat('Via','#8b8788',.85),bev=.04)
    them_xe_con((-8.1,-5.2,0),6); them_xe_con((8.2,-3.0,0),-4,'#c9ced6'); them_xe_con((9.6,7.5,0),0,'#b5382c'); them_xe_con((-10.4,8,0),0,'#e6e2d8')
    den('SUN',(-7,-6,7),(0,0,0),3.0,.03,'#ffdcb4'); den('AREA',(-10,-16,9),(0,-3,4),2600,6,'#fff0dd'); den('AREA',(13,8,10),(0,0,5),3000,6,'#8fb0ff')
    goc=[('pho',(-12.5,-18.5,2.5),(-.3,-.6,4.2),34,0,0),('mat',(1.5,-24,2.2),(0,0,4.3),40,0,0),('sau',(15,18.5,8),(0,0,3.8),36,0,0)]
    if 'dep' not in sys.argv: goc=goc[:2]
TUOI=True
if TT!='trang': C.scene.view_settings.exposure=-.35
if 'glb' in sys.argv: os._exit(0)
chup('xe_buyt',goc)
