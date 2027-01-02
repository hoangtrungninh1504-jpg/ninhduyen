exec(open('tv2.py').read())
LOP_K='duong';MAM='lo'
SON=mat('Son','#23a35c',.42,0,0,.35); TIM=mat('Loi','#6b2fa0',.38,0,0,.5); VANG=mat('Vang','#e8c81e',.42,.15,0,.3); RANG=mat('Rang','#dfe8a0',.3,0,0,.6); HONG=mat('Luoi','#b8406a',.3,0,0,.8); TOIM=mat('Hong_toi','#16041f',.6); MATV=mat('Mat_vang','#ffe11a',.25,0,1.6); NAU=mat('Xich','#9a6a2c',.42,.85); GIAP=mat('Giap','#7f93a8',.4,.55,0,.2); DO=mat('Seo','#e0301a',.45); GAI=mat('Gai','#1c7f58',.4,0,0,.4); NHOT=mat('Nhot','#4df08f',.12,0,.25,1)
LOP.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.62
H=V((0,-.45,2.28)); HAM.location=H; HT=emp('Ham_tren',H,THAN)
thon=lambda v:(v.x*(1-.16*max(0,min(1,(-v.y-.5)/2.5))),v.y,v.z)
# ---- than: nem, doc len sau, hep
th=loft('Than',[(-.62,.80,1.45,2.72),(.1,.86,1.38,2.85),(1.0,.84,1.45,2.66),(1.8,.70,1.62,2.42),(2.45,.46,1.85,2.25)],SON,'y',3.6,.12)
cb=loft('Cabin',[(2.5,.80,-.42,.95),(2.95,.74,-.30,.92),(3.4,.63,-.02,.84),(3.72,.50,.22,.74)],SON,'z',4.5,(0,.10)); B=cay(th,cb)
for g in(1,-1):
    mieng('Cua_so',B,g,[(-.16,2.78),(.38,2.78),(.40,3.40),(.10,3.36)],TOIM,.004,24,5)
    Q=[]; 
    for a in np.linspace(0,2*pi,41): y=.17+.31*math.copysign(abs(cos(a))**.6,cos(a))+.06*sin(a);z=3.08+.34*math.copysign(abs(sin(a))**.6,sin(a)); h,_=ban(B,(g*9,y,z),(-g,0,0)); Q.append(h)
    tube('Vien_cua',Q,.045,TIM,k=12,cap=False)
    # khung suon ho, ruot nhot phat sang
    mieng('Hoc',B,g,[(.50,1.72),(1.55,1.85),(1.25,2.60),(.62,3.35)],TOIM,.004,30,4)
    rg=np.random.default_rng(5)
    for i in range(16):
        t=i/15; y=.72+.55*t+rg.uniform(-.08,.08); z=3.05-1.15*t+rg.uniform(-.07,.07); h,_=ban(B,(g*9,y,z),(-g,0,0)); s=rg.uniform(.07,.14); h and ball('Ruot',h-V((g*.02,0,0)),(s*.75,s,s),NHOT,k=18)
    for i in range(6):
        t=i/5; a0=V((0,.50+.10*t,3.28-1.25*t)); b0=V((0,.98+.42*t,3.28-1.0*t)); Q=[]
        for k in np.linspace(0,1,10): p=a0.lerp(b0,k); h,_=ban(B,(g*9,p.y,p.z),(-g,0,0)); h and Q.append(h+V((g*(.02+.07*sin(k*pi)),0,0)))
        len(Q)>2 and tube('Suon',Q,.045,GAI,k=12)
    for k in range(3):  # vet cao do
        Q=[ban(B,(g*9,-.30+.09*k+.05*sin(t*5),2.62-.40*t),(-g,0,0))[0] for t in np.linspace(0,1,9)]; tube('Seo',Q,[.004,.02,.03,.034,.034,.03,.024,.014,.003],DO,k=8)
    # be gam vang dinh tan, ong xa cong nhu voi
    tube('Be',[(g*.82,-.35,1.52),(g*.88,.5,1.50),(g*.80,1.15,1.62)],[.20,.22,.18],VANG,k=28)
    P=bez((g*.80,1.1,1.66),(g*1.05,1.5,1.75),(g*.92,1.9,2.35),(g*1.18,2.05,2.72),22); tube('Voi',P,[.19-.006*i if i<15 else .105+.016*(i-15) for i in range(22)],VANG,k=28); tube('Voi_long',[P[-1],P[-1]+(P[-1]-P[-2])*.1],.17,TIM,k=28)
    for k in range(5): rang('Gai_voi',P[5+3*k]+V((g*.06,.02,.10)),(g*.5,.2,1),(0,1,0),.17,.045,VANG)
# gai lung
for i in range(8):
    t=i/7; y=.35+2.05*t; h,_=ban(B,(0,y,9),(0,0,-1)); 
    if h: rang('Gai_lung',h,(0,.55,1),(0,-1,0),.38-.16*t,.085-.03*t,GAI,cong=.35)
# ---- ham tren = nap capo
US=[(2.26,.97,-3.0,-.28),(2.45,1.0,-3.04,-.24),(2.75,.95,-2.86,-.24),(2.98,.80,-2.35,-.28)]
ut=loft('Ham_tren',US,SON,'z',4.2,(.03,.14),par=HT,bien=thon); BU=cay(ut)
loft('Mep',[(2.20,.985,-3.03,-.34),(2.33,1.01,-3.06,-.34)],VANG,'z',4.2,.03,par=HT,bien=thon)
loft('Loi',[(2.02,.90,-2.88,-.34),(2.22,.96,-2.99,-.34)],TIM,'z',4.2,(.08,0),par=HT,bien=thon); loft('Vom',[(1.99,.66,-2.55,-.34),(2.05,.68,-2.56,-.34)],TOIM,'z',4.2,.01,par=HT,bien=thon)
# giap thep tan dinh tren capo + khe gio
for x0,x1,y0,y1 in((-.50,-.02,-2.5,-1.35),(.02,.50,-2.5,-1.35),(-.56,.56,-1.28,-.62)): mieng('Giap',BU,'t',[(x0,y0),(x1,y0),(x1*1.05,y1),(x0*1.05,y1)],GIAP,.03,16,9,par=HT,day=.05)
for g in(1,-1):
    for y in(-2.4,-2.1,-1.8,-1.5,-1.18,-.75): h,_=ban(BU,(g*.45,y,9),(0,0,-1)); ball('Dinh',h+V((0,0,.05)),(.028,.028,.02),GIAP,par=HT,k=12)
    for k in range(4): h,_=ban(BU,(g*.26,-2.0+.13*k,9),(0,0,-1)); box('Khe',h+V((0,0,.055)),(.26,.05,.03),DONG,par=HT,bev=.008)
    # mat xech, be, sang
    f=lambda y,z,o: ban(BU,(g*9,y,z),(-g,0,0))[0]+V((g*o,0,0))
    mieng('Hoc_mat',BU,g,[(-2.32,2.46),(-1.50,2.60),(-1.46,2.88),(-2.10,2.74)],TOIM,.008,20,3,par=HT); mieng('Mat',BU,g,[(-2.16,2.52),(-1.66,2.62),(-1.64,2.80),(-2.04,2.70)],MATV,.035,16,2.3,par=HT,day=.04)
    ball('Dong_tu',f(-1.96,2.655,.055),(.02,.035,.075),DONG,rot(-20,0,0),HT,20)
    tube('May',[f(-2.42,2.55,.03),f(-2.15,2.76,.07),f(-1.75,2.86,.09),f(-1.35,2.90,.05)],[.03,.085,.10,.03],TIM,HT,k=16)
    ball('Lo_mui',(g*.20,-3.0,2.62),(.10,.07,.055),DONG,rot(0,g*-28,0),HT,20)
    rang('Sung_mui',(g*.34,-2.72,2.86),(g*.25,-.5,1),(0,1,0),.34,.085,GAI,HT,.3)
# ---- ham duoi
DS=[(1.28,.66,-2.55,-.25),(1.52,.90,-2.84,-.22),(1.86,.97,-2.98,-.22)]
loft('Ham',DS,SON,'z',4.2,(.12,.03),par=HAM,bien=thon); hv=loft('Giap_ham',[(1.24,.67,-2.58,-.40),(1.50,.925,-2.88,-.40),(1.72,.965,-2.96,-.40)],VANG,'z',4.2,(.10,.02),off=.02,par=HAM,bien=thon); BH=cay(hv)
loft('Loi_duoi',[(1.82,.95,-2.95,-.3),(2.02,.90,-2.86,-.3)],TIM,'z',4.2,(0,.09),par=HAM,bien=thon); loft('San',[(1.99,.66,-2.55,-.3),(2.035,.64,-2.53,-.3)],TOIM,'z',4.2,.01,par=HAM,bien=thon)
for z in(1.44,1.60):
    for y in np.arange(-2.6,-.5,.19):
        for g in(1,-1): h,_=ban(BH,(g*9,y,z),(-g,0,0)); h and ball('Lom',h,(.012,.030,.030),DEN,par=HAM,k=12)
    for x in np.arange(-.57,.6,.19): h,_=ban(BH,(x,-9,z),(0,1,0)); h and ball('Lom',h,(.030,.012,.030),DEN,par=HAM,k=12)
# rang: to, map, so le
def vong(w,yf,yb,n,y1):
    yc,h=(yf+yb)/2,(yb-yf)/2;P=[]
    for t in np.linspace(0,-pi,900): c,s=cos(t),sin(t);P.append(V(thon(V((w*math.copysign(abs(c)**(2/4.2),c),yc+h*math.copysign(abs(s)**(2/4.2),s),0)))))
    P=[p for p in P if p.y<y1]; d=np.concatenate([[0],np.cumsum([(b-a).length for a,b in zip(P,P[1:])])]); o=[]
    for t in np.linspace(.02*d[-1],.98*d[-1],n): i=min(int(np.searchsorted(d,t)),len(P)-2); q=(P[i+1]-P[i]).normalized(); o.append((P[i],V((-q.y,q.x,0))*(-1 if V((-q.y,q.x,0)).dot(V((P[i].x/w**2,(P[i].y-yc)/h**2,0)))<0 else 1)))
    return o
def rang2(p,hu,ra,l,r,par):
    hu=V(hu);ra=V(ra).normalized();ng=hu.cross(ra);pr=[(-.25,.75),(0,.92),(.22,1.05),(.45,1.0),(.66,.74),(.84,.40),(.95,.16),(1,.02)];vs=[];fs=[];k=18
    for t,s in pr:
        for j in range(k): a=2*pi*j/k; vs.append(V(p)+hu*l*t+ra*(l*.16*sin(max(t,0)*pi)+r*.78*s*cos(a))+ng*r*s*sin(a))
    for i in range(len(pr)-1):
        for j in range(k): fs.append((i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j))
    fs+=[tuple(range(k)),tuple(range((len(pr)-1)*k,len(pr)*k))]; ob('Rang',vs,fs,RANG,par)
n=19
for i,(p,ra) in enumerate(vong(.86,-2.86,-.3,n,-.85)):
    k=min(i,n-1-i); l,r=[(.26,.13),(.30,.14),(.70,.19),(.40,.15),(.38,.145),(.40,.145),(.50,.155),(.36,.14),(.34,.13),(.30,.12)][k]; rang2((p.x,p.y,2.04),(0,0,-1),ra,l,r,HT)
n=16
for i,(p,ra) in enumerate(vong(.86,-2.84,-.3,n,-.85)):
    k=min(i,n-1-i); l,r=[(.24,.13),(.30,.15),(.62,.19),(.36,.15),(.38,.155),(.56,.18),(.36,.15),(.32,.14)][k]; rang2((p.x,p.y,1.99),(0,0,1),ra,l,r,HAM)
# nga nghech: cap nga dao vang o can truoc, khoen sat
for g in(1,-1):
    tube('Nga',[(g*.50,-2.86,1.28),(g*.62,-3.08,1.34),(g*.72,-3.22,1.58),(g*.74,-3.22,1.92),(g*.68,-3.10,2.30)],[.10,.15,.145,.10,.004],VANG,HAM,k=5); tube('Khoen',[(g*.62+.10*cos(a),-3.06,1.12+.10*sin(a)) for a in np.linspace(0,2*pi,25)],.022,NAU,HAM,k=8)
tube('Can_truoc',[(-.56,-2.96,1.30),(0,-3.05,1.27),(.56,-2.96,1.30)],.11,VANG,HAM,k=6); rang('Mui_can',(0,-3.08,1.26),(0,-.5,-1),(0,-1,0),.34,.09,VANG,HAM)
# luoi, hong
box('Hong_',(0,-.62,2.3),(1.45,.10,1.5),TOIM,bev=.03); tube('Hong2',[(0,-.50,2.2),(0,-.72,2.2)],[.5,.62],TIM,k=36)
o=tube('Luoi',bez((0,-.6,1.98),(0,-1.4,2.35),(0,-2.0,2.25),(0,-2.5,2.02),24),[.11+.02*sin(i/23*pi) if i<19 else .12*math.sqrt(max(.003,1-((i-18)/5.3)**2)) for i in range(24)],HONG,HAM,k=28); o.data.transform(M.Diagonal((3.2,1,1,1)))
GT,GD=-35,11; XT=M.Translation(H)@M.Rotation(rad(GT),4,'X')@M.Translation(-H); XD=M.Translation(H)@M.Rotation(rad(GD),4,'X')@M.Translation(-H)
for g in(1,-1):
    vs=[];N=18
    for i in range(N+1):
        t=i/N;u=XT@V(thon(V((g*.90,-.30-.85*t,2.12))));d=XD@V(thon(V((g*.90,-.30-.85*t,1.94))))
        for j in range(N+1): s=j/N;p=u.lerp(d,s);p.y+=.75*t*sin(pi*s);p.x-=g*.10*sin(pi*s)*t;vs.append(p)
    o=ob('Mang',vs,[(i*(N+1)+j,i*(N+1)+j+1,(i+1)*(N+1)+j+1,(i+1)*(N+1)+j) for i in range(N) for j in range(N)],TIM);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.06
    a=XT@V(thon(V((g*.92,-1.35,2.02))));b=V((g*.92,-.10,2.25)); xich(a,b,.30,NAU,15,.068); tube('Khuyen',[a+V((.0,.09*cos(w),.09*sin(w))) for w in np.linspace(0,2*pi,25)],.026,NAU,k=8); tube('Ban_le',[(g*.80,-.42,2.28),(g*1.0,-.42,2.28)],.17,VANG,k=8)
HT.rotation_euler.x=rad(GT); HAM.rotation_euler.x=rad(GD)
gam(.42,1.12,1.5,1.5,1.40,9,GAI)
xanh,tim,vang=L3('#22a85c'),L3('#5a1f9a'),L3('#ecc91c'); bun=L3('#3d2413'); sang=L3('#b7e39a')
def fson(p,c,n):
    k=bk(.10,.17,fb(p,1.3)+.16*(p.z-3.75)); m=xanh*(1-k)+tim*k; w=(1-k); d=bk(.05,.5,fb(p+V((7,0,0)),2.6)+.35*(1.9-p.z)); m=m*(1-.75*d)+bun*.75*d; w*=1-.75*d; e=bk(6,16,c+10*fb(p,7,2)); m=m*(1-e*.7)+sang*e*.7; w*=1-.7*e; return m*(1+.35*fb(p,5,3)),w*(1+.35*fb(p,5,3))
def don(h,b=bun,a=.55,ns=2.5,dx=0):
    h=L3(h);return lambda p,c,n:((lambda d:(h*(1-d)+b*d)*(1+.3*fb(p,6,3)))(a*bk(-.1,.55,fb(p+V((3,dx,0)),ns)+dx)),0)
def frang(p,c,n): k=bk(-.25,.45,fb(p,3.)); m=L3('#f0f2c0')*(1-k)+L3('#9fbf5a')*k; return m*(1+.15*fb(p,9,2)),0
xuat('xe_ham_doc',.42,dict(Son=fson,Vang=don('#f0cc18',L3('#6b3510'),.8),Loi=don('#7434ad',L3('#2a0d45'),.6),Rang=frang,Giap=don('#8fa3b8',L3('#3a2c22'),.6),Gai=don('#1f8a5c',L3('#0c3b2a'),.6),Lop=CAO_SU(L3('#5a3a28'),L3('#1e1412')),Xich=don('#a8742e',L3('#3b1e0c'),.7)))
vi_mo(['Son','Vang','Loi','Giap'],.10,45,.3); vi_mo(['Lop'],.25,70,.1)
troi([(-.05,'#5a1d08'),(.02,'#ff8a3a'),(.12,'#e8a468'),(.28,'#8a7466'),(.55,'#3a3a3c'),(1,'#1a1b1e')],.75,.28)
m=mat('San','#4a2c1c',.8); dat(m,'#2a1710','#7d4526',1.1,(6,.18,1),.25,.75); vat('San',[(-90,-60,0),(90,-60,0),(90,90,0),(-90,90,0)],[(0,1,2,3)],m)
rg=np.random.default_rng(3); cot=mat('Cot','#d9824a',.9,0,.25); xa_=mat('Cot_xa','#b0502a',.9,0,.22)
for i in range(46):
    s=rg.choice([-1,1]); y=rg.uniform(14,70); x=s*(9+rg.uniform(0,1)*26+.0*y)+rg.uniform(-3,3); h=rg.uniform(3,11)*(1+y/90); o=box('Cot',(x,y,h/2),(rg.uniform(.8,2.2),rg.uniform(.8,2),h),cot if y<38 else xa_,rot(rg.uniform(-5,5),rg.uniform(-9,9),rg.uniform(0,60)),bev=.05)
den('SUN',(6,9,5),(0,0,1),3.2,.05,'#ffae6a'); den('AREA',(-5,-8,6.5),(0,-1,2),900,3.5,'#fff3e2'); den('AREA',(5.5,-7,1.2),(0,-1.5,2),260,3,'#ffc38f'); den('AREA',(-7,4,4),(0,0,2),500,3,'#8fb4ff')
chup('xe_ham_doc',[('truoc',(-5.4,-8.3,.95),(.1,-.75,2.35),30,12,0),('hong',(-10.4,-3.6,2.1),(0,-.5,2.35),36,-5,0),('sau',(7.2,7.8,3.4),(0,-.2,2.2),35,-6,0)][:None if 'dep' in sys.argv else 2])
