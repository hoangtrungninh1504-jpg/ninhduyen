exec(open('tv2.py').read())
LOP_K='may_cay';MAM='dap'
SON=mat('Son','#b3161b',.34,0,0,.55); VANG=mat('Mam','#a3151a',.42,0,0,.3); CROM=mat('Crom','#c9ccd2',.2,1); TRANG=mat('Trang_mat','#f4f1ec',.16,0,0,1); IRIS=mat('Iris','#6d7680',.2,0,0,1); MIM=mat('Mi','#b9b2aa',.4,0,0,.4); GI=mat('Gi','#7a3b1e',.8,.2); SUT=mat('Su','#9a968e',.5)
HAM.location=(0,-1.7,1.6)
mui=loft('Mui',[(-2.20,.66,2.0,2.40),(-1.9,.73,1.9,2.52),(-1.1,.79,1.85,2.62),(-.45,.84,1.8,2.68)],SON,'y',3.0,(.16,0))
# hong truoc + chan bun lien khoi
ht=loft('Hong_truoc',[(-2.30,.90,1.62,2.16),(-2.05,.99,1.56,2.27),(-1.5,1.03,1.5,2.34),(-.5,.98,1.48,2.34)],SON,'y',4.2,(.16,.02)); cat(ht,(.60,2,-1.5,1.30,.92),(-2,-.60,-1.5,1.30,.92))
cb=loft('Cabin',[(1.5,.95,-.62,.74),(2.35,.97,-.70,.76),(2.8,.95,-.66,.76),(3.15,.88,-.50,.70),(3.44,.77,-.33,.58)],SON,'z',4.2,(.05,.20)); B=cay(cb)
tg=loft('Thung',[(.82,.86,1.55,2.40),(2.35,.86,1.58,2.40)],SON,'y',9,(.02,.06)); catbox(tg,(0,1.6,2.55),(1.50,1.30,1.2)); tube('Mep_thung',[(-.84,2.28,2.40),(-.84,.86,2.40)],.035,SON); tube('Mep_thung',[(.84,2.28,2.40),(.84,.86,2.40)],.035,SON); tube('Mep_thung',[(-.84,2.3,2.40),(.84,2.3,2.40)],.035,SON)
tube('Gan_capo',[ban(cay(mui),(0,y,9),(0,0,-1))[0] for y in np.linspace(-2.1,-.72,20)],.022,SON,k=10)
for g in(1,-1):
    vom('Vom_sau',1.5,1.10,g,.84,1.40,.93,8,172,SON,.05,.13)
    tube('Vanh_hoc',[(g*1.02,-1.5+.925*cos(a),1.30+.925*sin(a)) for a in np.linspace(rad(18),rad(162),40)],.035,SON,k=10)
    tube('Duong_dap',[ban(cay(ht,cb),(g*9,y,2.12),(-g,0,0))[0] for y in np.linspace(-2.1,.70,40)],.016,SON,k=8)
    Q=[]
    for y,z in((-.44,2.68),(-.44,1.85),(-.30,1.62),(.56,1.62),(.64,1.75),(.64,2.68)): Q.append(ban(B,(g*9,y,z),(-g,0,0))[0])
    tube('Khe_cua',Q,.012,DEN,k=8); box('Tay_cua',(g*1.0,.42,2.28),(.06,.24,.05),CROM,bev=.02); mieng('Kinh_hong',B,g,[(-.36,2.56),(.56,2.56),(.50,3.08),(-.26,3.08)],KINH,.004,22,7)
    Q=[]
    for a in np.linspace(0,2*pi,41): h,_=ban(B,(g*9,.11+.45*math.copysign(abs(cos(a))**.45,cos(a))+.03*sin(a),2.82+.27*math.copysign(abs(sin(a))**.45,sin(a))),(-g,0,0)); Q.append(h)
    tube('Gioang',Q,.022,DEN,k=8,cap=False); tube('Be_buoc',[(g*1.02,-.55,1.50),(g*1.02,.72,1.50)],.06,GI,k=10)
    # den pha am trong chan bun
    c=V((g*.73,-2.26,1.98)); tube('Vien_den',[c+V((0,.08,0)),c,c+V((0,-.05,0))],[.19,.185,.165],CROM,k=36); ball('Bong',c+V((0,-.03,0)),(.145,.05,.145),DEN_PHA); 
    tube('Khung',[(g*.45,-2.1,1.5),(g*.45,-2.44,1.5)],.06,TOI); box('Den_hau',(g*.72,2.36,2.1),(.12,.06,.2),HAU,bev=.03)
    # mat to choan kinh lai
    c=V((g*.40,-.52,2.90)); r=V((.385,.27,.34)); ball('Mat',c,r,TRANG,k=56); n=V((g*-.05+.03,-1,-.02)).normalized(); R=n.to_track_quat('-Y','Z').to_matrix(); p=c+V((n.x*r.x,n.y*r.y,n.z*r.z))
    ball('Iris',p-n*.004,(.135,.03,.135),IRIS,R); ball('Dong_tu',p+n*.014,(.092,.028,.092),DONG,R); ball('Sang',p+n*.040+V((.04,0,.05)),(.028,.01,.028),TRANG,k=14)
    mi('Mi_tren',c,(.41,.295,.365),MIM,-14,g*-10,.52 if g>0 else .44); mi('Mi_duoi',c,(.405,.29,.36),MIM,10,g*5,-.74,duoi=True)
mieng('Kinh_lai',B,'f',[(-.85,2.56),(.85,2.56),(.76,3.24),(-.76,3.24)],DEN,.004,30,6); mieng('Kinh_sau',B,'b',[(-.55,2.62),(.55,2.62),(.46,3.08),(-.46,3.08)],KINH)
# vien kinh, vanh che nang
Q=[]
for a in np.linspace(0,2*pi,61): h,_=ban(B,((.83-.05*sin(a))*math.copysign(abs(cos(a))**.35,cos(a)),-9,2.90+.35*math.copysign(abs(sin(a))**.4,sin(a))),(0,1,0)); Q.append(h)
tube('Gioang',Q,.03,DEN,k=8,cap=False)
Q=[V((x,-.53-.17+.20*(abs(x)/.84)**3,3.30-.05*(abs(x)/.84)**2)) for x in np.linspace(-.84,.84,31)]; o=tube('Vanh_che',Q,.055,SON,k=14)
for x,s in((-.45,.055),(0,.08),(.45,.055)): h,_=ban(B,(x,-.12,9),(0,0,-1)); ball('Den_noc',h,(s*1.3,s*1.5,s),SON if x==0 else CROM,k=20)
# mieng: khe cong tren mui + rang crom ngan
dai('Hoc_mieng',1.74,2.02,-2.30,.30,DEN,w=.56,ex=(-.04,-.06),cong=.06,bev=.05)
Q=[V((x,-2.33+.06*(abs(x)/.6)**2.5,2.07-.07*(abs(x)/.6)**2+.03*cos(x*9))) for x in np.linspace(-.60,.60,33)]; tube('Moi',Q,.050,SON,k=14)
for i,x in enumerate((-.45,-.30,-.15,0,.15,.30,.45)):
    l=(.20,.24,.20,.25,.21,.24,.19)[i]; z=2.03-.06*(abs(x)/.6)**2; y=-2.36+.05*(abs(x)/.6)**2; tube('Rang',[(x,y,z+.02),(x,y-.02,z-l*.35),(x,y-.02,z-l*.75),(x,y-.005,z-l)],[.062,.072,.064,.030],CROM,k=20)
dai('Can_truoc',1.50,1.70,-2.46,.16,SON,HAM,w=1.03,ex=(.0,.0),bev=.03,cong=.10); dai('Gi_can',1.485,1.52,-2.475,.16,GI,HAM,w=1.03,ex=(0,0),bev=.01,cong=.10)
# den can lo xo, guong, ong ruot ga, giam xoc ngoai
def can_den(P,to,mt):
    tube('Can',P,.03,TOI)
    for i in range(len(P)-1): tube('Vong',[P[i].lerp(P[i+1],.15),P[i].lerp(P[i+1],.65)],.058,CROM,k=16)
    c=P[-1]; d=V((-.18*(1 if c.x>0 else -1),-1,-.02)).normalized(); tube('Chup',[c-d*.10,c-d*.02,c+d*.14,c+d*.17],[.05,to*.85,to,to*.92],CROM,k=36); ball('Trang',c+d*.13,(to*.86,)*3,SUT,k=32); ball('Long_den',c+d*(.13+to*.80),(to*.38,to*.10,to*.38),mt,d.to_track_quat('-Y','Z').to_matrix(),k=24)
can_den(bez((.97,.55,2.45),(1.28,.50,2.7),(1.20,.40,3.3),(1.26,.25,4.0),34),.215,DONG); can_den(bez((-.93,-.50,2.60),(-1.22,-.55,2.68),(-1.24,-.58,2.9),(-1.28,-.62,3.12),14),.15,DONG)
P=bez((.70,1.05,2.3),(.72,1.1,2.8),(.76,1.15,3.2),(.80,1.25,3.62),34); 
for i in range(33): tube('Ruot_ga',[P[i].lerp(P[i+1],.1),P[i].lerp(P[i+1],.7)],.062,SUT,k=16)
tube('Long',P,.045,DEN)
for g in(1,-1): lo_xo((g*.98,.86,1.35),(g*.94,.84,2.38),.085,.024,9,CROM); tube('Ti',[(g*.98,.86,1.3),(g*.94,.84,2.42)],.035,TOI)
box('Hop',(-.35,1.5,2.15),(.6,.7,.5),GI,rot(0,0,7),bev=.02); tube('Binh',[(.38,1.35,1.98),(.38,1.35,2.62)],.19,SUT,k=28); tube('Can_sau',[(-.95,2.48,1.62),(.95,2.48,1.62)],.08,GI); tube('Den_treo',[(-.42,-2.30,1.28),(-.42,-2.44,1.27)],[.07,.11],CROM,k=28); ball('Bd',(-.42,-2.44,1.27),(.09,.03,.09),HAU); tube('Gia',[(-.42,-2.3,1.5),(-.42,-2.34,1.28)],.025,TOI)
gam(.30,1.06,1.62,1.5,1.46,10,GI)
do,cam=L3('#b5121a'),L3('#8a0c12');gi=L3('#6e3217');bui=L3('#8a5a42');lot=L3('#c9b7a8')
def fson(p,c,n):
    s=1+.28*fb(p,2.2)+.10*fb(p,16,2); m=do*s; w=s
    k=bk(.34,.44,fb(p+V((4,1,0)),3.4,6)+.10*(2.3-p.z)+.006*max(c,0)); m=m*(1-k)+gi*(1+.5*fb(p,12,3))*k; w*=1-k
    e=bk(13,24,c+14*fb(p,9,3)); m=m*(1-e*.75)+lot*.55*e*.75; w*=1-.75*e
    d=.62*bk(.05,.75,(2.35-p.z)*.55+.55*fb(p+V((0,9,0)),1.8)+.22*max(n[2],0)); m=m*(1-d)+bui*d; w*=1-d; return m,w
def don(h,b,a,ns=3.,dx=0.):
    h=L3(h);return lambda p,c,n:((lambda d:(h*(1-d)+b*d)*(1+.3*fb(p,8,3)))(a*bk(-.1,.5,fb(p+V((3,0,1)),ns)+dx)),0)
xuat('xe_co_gia',.30,dict(Son=fson,Mam=don('#a81218',bui,.7),Crom=don('#c9ccd2',L3('#6b4a38'),.55),Mi=don('#b9b2aa',L3('#6b5548'),.6),Gi=don('#7a3b1e',L3('#3a2015'),.8),Su=don('#a39f96',L3('#5e4a3c'),.6),Trang_mat=don('#f6f3ee',L3('#c9b8a8'),.25),Lop=CAO_SU(L3('#7d5340'),L3('#1c1b1c'))))
vi_mo(['Son','Mam','Crom','Gi'],.07,55,.3); vi_mo(['Lop'],.3,80,.1)
troi([(-.1,'#3a2018'),(.0,'#8a6a58'),(.35,'#c8b6a8'),(1,'#e8e2dc')],.55)
m=mat('San','#7a4632',.95); dat(m,'#4d281b','#a5654a',1.6,(1,1,1),.5,.95); N=150; vs=[]
for i in range(N+1):
    for j in range(N+1): x,y=-16+32*i/N,-12+32*j/N; q=max(0,1-max(0,(math.hypot(x,y)-3.0))/2); vs.append((x,y,(.16*NZ.noise(V((x*.5,y*.5,0)))+.05*NZ.noise(V((x*2,y*2,3)))+ (.9*max(0,NZ.noise(V((x*.25,y*.25,8)))+.2) if y>3.5 else 0))*(1-q)-.03*q))
vat('San',vs,[(i*(N+1)+j,(i+1)*(N+1)+j,(i+1)*(N+1)+j+1,i*(N+1)+j+1) for i in range(N) for j in range(N)],m); md=mat('Da','#8a5240',.95); dat(md,'#5c3023','#b07058',3,(1,1,1),.5,.95); da_vun(900,md,.085,((-9,9),(-8,6)),4,1.9)
tg_=mat('Tuong','#8a4a3c',.85); dat(tg_,'#6b3429','#9c5a4a',.9,(1,1,.25),.2,.85); vat('Tuong',[(-90,8.5,-1),(90,8.5,-1),(90,8.5,30),(-90,8.5,30)],[(0,1,2,3)],tg_)
for x in np.arange(-60,61,2.5): box('Cot',(x,8.4,5),(.22,.2,13),tg_,bev=.03)
for x,y,h in((-5.2,6.3,'#3f6a68'),(-6.3,6.8,'#54605c')): tube('Phuy',[(x,y,0),(x,y,1.9)],.62,mat('Phuy',h,.6,.3),k=32); [tube('Dai',[(x,y,z),(x,y,z+.06)],.66,D.materials[-1],k=32) for z in(.55,1.25)]
box('Container',(6.2,7,1.1),(3.2,1.8,2.2),mat('Cont','#3b4f62',.6,.3),bev=.05); tube('Banh_hong',[(4.0,5.8,.75),(4.0,6.2,.75)],.75,LOP,k=40)
den('AREA',(-5,-6,8),(0,0,1.5),1100,5,'#fff6ec'); den('AREA',(7,-3,5),(0,0,1.8),420,4,'#ffe3cf'); den('AREA',(1,6.5,7),(0,0,2.5),700,3,'#fff0e0'); den('AREA',(0,-8,1.5),(0,-2,1.8),90,3,'#ffffff')
chup('xe_co_gia',[('truoc',(-5.0,-8.2,1.8),(.10,-.1,2.05),37,0,1.8),('hong',(-8.6,-5.4,2.3),(0,0,2.0),40,0,2.2),('mat',(0,-10.4,2.0),(0,0,1.95),46,0,2.2)][:None if 'dep' in sys.argv else 2])
