exec(open('tv2.py').read())
LOP_K='khong_lo';MAM='thung'
SON=mat('Son','#eeb01c',.55,0,0,.12); DEN2=mat('Ve_den','#1b1a20',.55,0,0,.1); VANG=mat('Mam','#d02a1e',.38,0,0,.5); DONG_=mat('Dong','#d9a032',.28,1); TRANG=mat('Trang_mat','#f8f6f0',.14,0,0,1); IRIS=mat('Iris','#3f8f4a',.2,0,0,1); MOI=mat('Moi','#c42a20',.5,0,0,.15); NUOU=mat('Nuou','#5d1626',.4,0,0,.6); CROM=mat('Crom','#cfd3da',.2,1); CAN=mat('Can','#2d6fa8',.42,0,0,.3); HAM.location=(0,-1.6,1.75); KEM=mat('Ve_kem','#f6ecd6',.55,0,0,.1)
loe=lambda v:(v.x*(1+.10*max(0,(1.95-v.z)/.5)**2),v.y-(.10*max(0,(1.95-v.z)/.5)**2 if v.y<-1.2 else 0),v.z)
CS=[(1.46,.94,-2.20,-.1),(1.8,.95,-2.22,-.1),(2.2,.91,-2.12,-.1),(2.48,.82,-1.86,-.1),(2.62,.70,-1.55,-.1)]
mn=loft('Mom',CS,SON,'z',3.6,(.03,.14),bien=loe); cat(mn,(.55,2,-1.3,1.05,.80),(-2,-.55,-1.3,1.05,.80)); BM=cay(mn)
cb=loft('Cabin',[(1.6,.90,-.85,.42),(2.4,.90,-.92,.44),(2.9,.86,-.80,.42),(3.28,.78,-.62,.34),(3.46,.70,-.48,.26)],SON,'z',4.0,(.02,.15)); B=cay(cb)
tg=loft('Than_sau',[(.30,.80,1.62,2.30),(1.1,.92,1.60,2.30),(1.9,.92,1.60,2.20),(2.45,.84,1.66,2.10)],SON,'y',5,(.02,.08)); cat(tg,(.50,2,1.45,1.25,.74),(-2,-.50,1.45,1.25,.74)); catbox(tg,(0,1.55,2.55),(1.25,1.45,1.0)); BT=cay(tg)
for g in(1,-1):
    for (y,z,r,x,BB) in((1.45,1.25,.76,.93,BT),(-1.3,1.05,.82,.95,BM)):
        Q=[]
        for a in np.linspace(rad(14),rad(166),34): h,_=ban(BB,(g*9,y+r*cos(a)*1.03,z+r*sin(a)*1.03),(-g,0,0)); h and Q.append(h)
        tube('Vien_hoc',Q,.055,MOI,k=12)
    # den pha o goc capo, vanh to
    c=V((g*.72,-1.98,2.50)); tube('O_den',[c+V((0,.30,-.03)),c+V((0,.06,0)),c+V((0,-.06,0)),c+V((0,-.10,0))],[.15,.20,.215,.19],MOI,k=40); tube('Vien',[c+V((0,-.06,0)),c+V((0,-.12,0))],[.17,.155],CROM,k=36); ball('Bong',c+V((0,-.10,0)),(.145,.05,.145),DEN_PHA)
    # mat trong kinh lai, lim dim
    c=V((g*.385,-.76,2.86)); r=V((.35,.20,.27)); ball('Mat',c,r,TRANG,k=56); n=V((-.20,-1,-.06)).normalized(); R=n.to_track_quat('-Y','Z').to_matrix(); p=c+V((n.x*r.x,n.y*r.y,n.z*r.z)); ball('Iris',p-n*.004,(.11,.03,.11),IRIS,R); ball('Dong_tu',p+n*.014,(.055,.025,.055),DONG,R); ball('Sang',p+n*.036+V((.03,0,.035)),(.02,.008,.02),TRANG,k=14)
    mi('Mi_tren',c,(.378,.225,.298),SON,-12,g*-16,.02 if g>0 else .30); mi('Mi_duoi',c,(.374,.222,.294),SON,10,g*8,-.48,duoi=True)
    # ve mat: vet den nhu soc ho, quanh mat va hai ben capo
    for q_ in([(.10,3.14),(.30,3.20),(.80,3.44),(.70,3.46)],[(.06,2.52),(.14,2.52),(.10,2.64),(.03,2.64)]): pass
    for (x0,z0),(x1,z1),w in(((.20,3.16),(.62,3.37),.075),((.50,3.12),(.78,3.24),.055)): a,b=(x0,x1) if g>0 else (-x1,-x0); qd=[(x0*g,z0-w),(x1*g,z1-.01),(x1*g,z1+.01),(x0*g,z0+w*.4)]; qd=qd if g>0 else [qd[1],qd[0],qd[3],qd[2]]; mieng('Soc',B,'f',qd,DEN2,.006,16,0,day=.014)
    for y0,z0,y1,z1,w in((-2.02,2.22,-1.20,2.36,.085),(-1.95,1.98,-1.35,2.14,.075),(-.95,2.24,-.45,2.50,.085),(-.9,1.95,-.3,2.15,.08)): mieng('Soc',cay(mn,cb),g,[(y0,z0-w*.5),(y1,z1-w),(y1+.02,z1+w),(y0,z0+w*.5)],DEN2,.008,20,0,day=.014)
    for y in(.62,1.02,1.5,1.95): mieng('Soc',BT,g,[(y,2.27),(y+.05,2.05),(y+.10,2.05),(y+.24,2.24)],DEN2,.008,14,0,day=.014)
    mieng('Kinh_hong',B,g,[(-.52,2.62),(.28,2.62),(.22,3.10),(-.42,3.10)],KINH,.004,20,6)
    tube('Sung_sat',bez((g*.66,-.22,3.30),(g*1.10,-.25,3.34),(g*1.30,-.45,3.55),(g*1.16,-.72,3.92),20),[.13*(1-(i/19)**1.6)+.004 for i in range(20)],KEM,k=24); tube('De_sung',[(g*.64,-.22,3.29),(g*.80,-.22,3.32)],[.165,.15],MOI,k=24)
    # ong xa dong thap ra sau banh truoc
    P=bez((g*.60,-.25,1.50),(g*.95,0,1.45),(g*.95,.35,1.62),(g*1.18,.62,1.78),16); 
    for dz in(0,.15): tube('Ong',[q+V((0,0,dz)) for q in P],[.058]*13+[.065,.075,.085],DONG_,k=18)
    box('Den_hau',(g*.66,2.46,1.9),(.22,.06,.12),HAU,bev=.03)
mieng('Kinh_lai',B,'f',[(-.80,2.60),(.80,2.60),(.72,3.13),(-.72,3.13)],DEN2,.004,30,4); mieng('Dau_tran',B,'f',[(-.13,3.20),(.13,3.20),(.20,3.40),(-.20,3.40)],KEM,.006,16,0,day=.014)
mieng('Soc_mui',BM,'t',[(-.05,-2.05),(.05,-2.05),(.24,-1.0),(-.24,-1.0)],DEN2,.008,22,0,day=.014)
# mieng rong, moi day, ham duoi chia nanh
Q=[]
for t in np.linspace(0,2*pi,81):
    x=.60*math.copysign(abs(cos(t))**.75,cos(t)); z=1.95+.215*math.copysign(abs(sin(t))**.85,sin(t))-.10*(x/.6)**2-.07*x; h,_=ban(BM,(x,-9,z),(0,1,0)); Q.append(h+V((0,-.015,0)))
tube('Moi',Q,.080,MOI,k=18,cap=False); mieng('Trong_mieng',BM,'f',[(-.57,1.72),(.57,1.64),(.57,2.00),(-.57,2.08)],NUOU,.012,26,3)
for g,l,r in((1,.46,.10),(-1,.34,.09)): h,_=ban(BM,(g*.36,-9,1.78),(0,1,0)); rang('Nanh',h+V((0,-.06,-.03-.02*g)),(g*.10,-.10,1),(0,-1,0),l,r,RANG,HAM,.15,24)
for x,l in((-.14,.15),(.0,.17),(.14,.14)): h,_=ban(BM,(x,-9,1.75-.05*x),(0,1,0)); box('Rang_d',h+V((0,-.05,.03)),(.125,.09,l),RANG if x else DONG_,rot(-4,x*20,0),HAM,bev=.035)
# can cau dong, bua ta
tube('Cot',[(0,.72,2.1),(0,.72,2.95)],.10,DONG_); box('Khung_cau',(0,.85,2.45),(.75,.16,.75),DONG_,bev=.04,tap=(.7,1)); tube('Truc',[(-.42,.85,2.85),(.42,.85,2.85)],.08,CROM,k=24)
for x in(-.17,.17): tube('Tay_cau',[(x*1.5,.80,2.55),(x,1.6,3.05),(x*.45,2.55,3.45)],.062,DONG_,k=14); tube('Giang',[(x*1.4,.86,2.95),(x*.45,2.45,3.44)],.026,CROM,k=8)
for t in np.linspace(.15,.9,6): p=V((.17*1.5*(1-t)+.08*t,.80+1.75*t,2.55+.90*t+.06*sin(t*pi))); tube('Ngang',[p,V((-p.x,p.y,p.z))],.028,DONG_,k=8)
tube('Rong_roc',[(-.07,2.56,3.47),(.07,2.56,3.47)],.13,MOI,k=32); tube('Cap',[(0,.85,2.95),(0,2.54,3.61),(0,2.69,3.50),(0,2.70,3.1)],.016,DEN,k=8); xich((0,2.70,3.12),(0,2.70,2.72),0,CROM,6,.05); ball('Bua',(0,2.70,2.44),(.29,.29,.29),TOI,k=40)
for i in range(18): f=(1+5**.5)/2; z=1-2*(i+.5)/18; r=math.sqrt(1-z*z); n=V((r*cos(2*pi*i/f),r*sin(2*pi*i/f),z)); rang('Gb',V((0,2.70,2.44))+n*.28,n,n.orthogonal(),.12,.05,CROM,cong=0,k=10)
# khung gam lo, cot nang cao
L,S,X,Y=1.22,1.72,1.98,1.72
gam(L,S,X,Y,1.42,10,CAN)
za=.95*S-L
for g in(1,-1):
    for yc in(-1.3,1.45): tube('Cot_nang',[(g*.60,yc,1.75),(g*.70,yc*1.12,1.0)],.12,MOI,k=24); tube('Ti_nang',[(g*.69,yc*1.11,1.05),(g*.82,yc*1.24,za)],.075,CAN,k=20); ball('Khop',(g*.82,yc*1.24,za),(.13,.13,.13),DONG_,k=20)
    Z=[1.34,.78]; ys=np.linspace(-1.35,1.35,6); tube('Dam_duoi',[(g*.46,-1.35,Z[1]),(g*.46,1.35,Z[1])],.05,DEN,k=12)
    for i in range(5): tube('Cheo',[(g*.46,ys[i],Z[i%2]),(g*.46,ys[i+1],Z[(i+1)%2])],.038,DEN,k=10)
for y in(-1.35,-.27,.27,1.35): tube('Ngang',[(-.46,y,.78),(.46,y,.78)],.038,DEN,k=10)
box('May',(0,-.1,1.05),(.6,.9,.42),TOI,bev=.06); tube('Cat_dang',[(0,-1.7,.50),(0,1.7,.50)],.06,CROM)
v_=L3('#ec9a08');bn=L3('#6a4526')
def fson(p,c,n): s=1+.12*fb(p,1.6)+.05*fb(p,18,2); d=.38*bk(.1,.9,(3.3-p.z)*.45+.5*fb(p,2.2)); return v_*s*(1-d)+bn*d,s*(1-d)
def don(h,b,a,ns=3.):
    h=L3(h);return lambda p,c,n:((lambda d:(h*(1-d)+b*d)*(1+.18*fb(p,8,3)))(a*bk(-.1,.6,fb(p+V((3,0,1)),ns))),0)
xuat('xe_can_cau',L,dict(Son=fson,Mam=don('#d42a1e',bn,.4),Moi=don('#c8281e',bn,.25),Dong=don('#dca334',L3('#6a4210'),.45),Can=don('#2d72b0',bn,.3),Lop=CAO_SU(L3('#6b5546'),L3('#211f20'))))
vi_mo(['Son','Moi','Ve_den','Ve_kem'],.05,150,.15); vi_mo(['Lop'],.25,60,.1); vi_mo(['Mam','Dong','Can'],.04,60,.2)
troi([(-.2,'#0a0a0e'),(.1,'#15161f'),(1,'#06070a')],.5)
m=mat('San','#4a4038',.8); dat(m,'#2e2824','#6b5c4e',.9,(1,1,1),.35,.85); vat('San',[(-70,-50,0),(70,-50,0),(70,70,0),(-70,70,0)],[(0,1,2,3)],m); md=mat('Da','#5a4d42',.95); da_vun(500,md,.05,((-9,9),(-8,8)),2,1.5)
rg=np.random.default_rng(1); bac=mat('Bac','#23242e',.7); xan=mat('Led','#3a6cff',.4,0,2.2)
for k in range(9):
    R=17+k*1.7; z=1.6+k*1.15; A=np.linspace(0,2*pi,97); vs=[];[vs.extend([(R*cos(a),R*sin(a),z-1.15),(R*cos(a),R*sin(a),z),((R+1.7)*cos(a),(R+1.7)*sin(a),z)]) for a in A]; vat('Bac',vs,[q for i in range(96) for q in((3*i,3*i+3,3*i+4,3*i+1),(3*i+1,3*i+4,3*i+5,3*i+2))],bac,False)
    if k in(0,4,8): tube('Led',[(R*cos(a)*.995,R*sin(a)*.995,z) for a in A],.035,xan,XE,k=6,cap=False)
ng=[mat('Kg',h,.8) for h in('#4b5068','#6a4a4a','#3f5a5a','#70624a')]
for i in range(420): k=rg.integers(0,9); a=rg.uniform(0,2*pi); R=17.8+k*1.7; ball('Kg',(R*cos(a),R*sin(a),2.05+k*1.15),(.34,.34,.5),ng[i%4],k=8)
bg=mat('Bokeh','#fff0cf',.3,0,40)
for i in range(70): a=rg.uniform(0,2*pi); R=34; ball('Bk',(R*cos(a),R*sin(a),rg.choice([13,14.5,16])),(.12,.12,.12),bg,k=8)
den('SPOT',(-7,-9,12),(0,-.5,2.4),9000,.6,'#fff2dc',48); den('SPOT',(8,-5,10),(0,0,2.4),3800,.8,'#ffd9b0',50); den('SPOT',(4,10,11),(0,0,3),9000,.5,'#9fc0ff',50); den('SPOT',(-9,7,9),(0,0,2.5),4500,.5,'#ffb37a',50); den('AREA',(3,-9,4),(0,-1,2.6),620,4,'#fff6ea'); den('AREA',(9,2,5),(0,.5,2.6),500,4,'#bcd0ff')
chup('xe_can_cau',[('truoc',(7.6,-9.2,3.1),(0,.35,2.45),37,0,1.6),('mat',(0,-13.0,2.5),(0,0,2.45),44,0,2),('sau',(-8.2,8.2,4.2),(0,.3,2.3),36,0,2)][:None if 'dep' in sys.argv else 2])
