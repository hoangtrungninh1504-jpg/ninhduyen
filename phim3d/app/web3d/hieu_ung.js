/* NTV: hiệu ứng cho máy vẽ nhanh. Đọc khoá hieu_ung của canh.json (định dạng ở đầu nguon/hieu_ung.py).
   Chạy sau khi khung 3D đã ghép xong: nhòe chuyển động, mờ nền -> hạt -> quầng sáng, nắng, màu -> chữ.
   Mỗi khung chỉ dựa vào số khung đó (và khung liền kề để lấy vận tốc) nên vẽ lại lúc nào cũng ra cùng hình. */
'use strict';
(() => {
const SDF = 14, KHOI = 15, MAU = 9, SAU = 10, PHU = 11;     // điểm lấy mẫu: 9 và 11 dùng chung với ve.js, 10 là độ sâu
const DAU = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DArray;
`;
const SAU_Z = `uniform sampler2D uSau; uniform vec4 uCh; float zz(float d){ return uCh.w/(d*2.-1.+uCh.z); }     // uCh: tan ngang, tan dọc, A, B
`;

// ── lượt 1: nhòe chuyển động (máy, xe, bánh quay), nhòe tỏa khi bứt tốc, mờ hậu cảnh
const FS_NHOE = (tap, xe) => DAU + SAU_Z + `in vec2 vU; out vec4 ra; uniform sampler2D uMau, uMo; uniform mat4 uCu; uniform vec3 uR, uT, uB; uniform vec4 uN;     // uN: độ nhòe, nhòe tỏa, lấy nét, mờ nền
uniform int uSoXe; uniform mat4 uNguoc[${xe}], uTruoc[${xe}]; uniform vec3 uLo[${xe}], uHi[${xe}]; uniform vec4 uBanh[${xe * 4}]; uniform float uQuay[${xe}]; uniform vec3 uDich; uniform vec2 uCo;
void main(){ ivec2 I=ivec2(gl_FragCoord.xy); vec3 g=texelFetch(uMau,I,0).rgb; float z=min(zz(texelFetch(uSau,I,0).r),6000.); vec2 v=vec2(0.); float ti=1.,tran=.045;
  if(uN.x!=0.){ vec2 p=vU*2.-1.; vec3 X=(uR*p.x*uCh.x+uT*p.y*uCh.y-uB)*z,Y=X+uDich;     // X: tính từ máy khung này; Y: từ máy khung trước
    if(z<70.) for(int k=0;k<uSoXe;k++){ vec3 q=(uNguoc[k]*vec4(X,1.)).xyz; if(any(lessThan(q,uLo[k]))||any(greaterThan(q,uHi[k]))) continue; ti=.12; tran=.003;      // thân và mặt nhân vật luôn nét; chỉ bánh quay và nền mới nhòe
      for(int j=0;j<4;j++){ vec4 b=uBanh[k*4+j]; vec2 d=vec2(q.y-b.y,q.z-b.z); if(abs(q.x-b.x)<b.w&&dot(d,d)<b.z*b.z*1.02){ float a=uQuay[k]/b.z,c=cos(a),s=sin(a); q.yz=vec2(b.y,b.z)+vec2(d.x*c-d.y*s,d.x*s+d.y*c); ti=.45; tran=.02; break; } }
      Y=(uTruoc[k]*vec4(q,1.)).xyz; break; }
    vec4 c=uCu*vec4(Y,1.); if(c.w>.05) v=(vU-(c.xy/c.w*.5+.5))*uN.x*ti; }
  vec2 e=vU-.5; v+=e*uN.y*smoothstep(.1,.5,length(e)); float l=length(v*uCo)/uCo.y; v*=min(1.,tran/max(l,1e-5));
  if(l>.0012){ float h=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); vec3 t=g; float w=1.;
    for(int i=0;i<${tap};i++){ vec2 q=clamp(vU+v*((float(i)+h)/${tap}.-.5),vec2(.001),vec2(.999)); float s=zz(textureLod(uSau,q,0.).r),k=smoothstep(z*.72-.6,z*.86-.3,s); t+=textureLod(uMau,q,0.).rgb*k; w+=k; }     // không kéo màu vật ở gần ra nền phía sau
    g=t/w; }
  if(uN.w>0.){ float c=clamp((z-uN.z-3.5)/(uN.z*1.1+4.),0.,1.)*uN.w; if(c>.01){ vec4 m=textureLod(uMo,vU,0.); g=mix(g,m.rgb/max(m.a,1e-3),min(1.,c*1.6)*step(.004,m.a)); } }
  ra=vec4(g,1.); }`;
// nửa cỡ: chỉ lấy phần hậu cảnh, nhân sẵn trọng số để viền nhân vật không loang ra
const FS_XA = DAU + SAU_Z + `in vec2 vU; out vec4 ra; uniform sampler2D uMau; uniform vec4 uN; void main(){ float c=clamp((zz(textureLod(uSau,vU,0.).r)-uN.z-3.5)/(uN.z*1.1+4.),0.,1.); ra=vec4(textureLod(uMau,vU,0.).rgb,1.)*step(.02,c); }`;
const FS_MO = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uMau; uniform vec2 uB; void main(){ vec4 t=vec4(0.); float w=0.; for(int i=0;i<22;i++){ float r=sqrt((float(i)+.5)/22.),a=float(i)*2.39996; vec4 c=textureLod(uMau,vU+vec2(cos(a),sin(a))*r*uB,0.); t+=c; w+=1.; } ra=t/w; }`;
// một phần tư cỡ: phần sáng chói
const FS_CHOI = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uMau; uniform vec2 uB; void main(){ vec3 t=vec3(0.); for(int y=0;y<2;y++) for(int x=0;x<2;x++){ vec3 c=textureLod(uMau,vU+(vec2(x,y)-.5)*uB*2.,0.).rgb; float m=max(c.r,max(c.g,c.b)),n=min(c.r,min(c.g,c.b)); t+=c*(smoothstep(.9,1.,m)*(.25+.75*smoothstep(.12,.5,m-n))); } ra=vec4(t*.25,1.); }`;     // màu chói rực (lửa, đèn) tỏa mạnh, tường trắng chỉ tỏa nhẹ
const FS_LOC = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uMau; uniform vec2 uB; void main(){ vec3 t=textureLod(uMau,vU,0.).rgb*.20; t+=(textureLod(uMau,vU+uB*1.4,0.).rgb+textureLod(uMau,vU-uB*1.4,0.).rgb)*.17; t+=(textureLod(uMau,vU+uB*3.3,0.).rgb+textureLod(uMau,vU-uB*3.3,0.).rgb)*.13; t+=(textureLod(uMau,vU+uB*5.6,0.).rgb+textureLod(uMau,vU-uB*5.6,0.).rgb)*.07; t+=(textureLod(uMau,vU+uB*8.2,0.).rgb+textureLod(uMau,vU-uB*8.2,0.).rgb)*.03; ra=vec4(t,1.); }`;

// ── lượt cuối: quầng sáng, nắng, vạch tốc độ, màu, viền tối, lóe
const FS_CUOI = DAU + SAU_Z + `in vec2 vU; out vec4 ra; uniform sampler2D uMau, uChoi; uniform vec4 uM[6]; uniform vec4 uNang; uniform vec3 uNangMau; uniform float uTi, uKhung;     // uNang: chỗ mặt trời trên hình, độ mạnh, tia
float bam(float x){ return fract(sin(x*127.1+311.7)*43758.5453); }
void main(){ vec3 c=texelFetch(uMau,ivec2(gl_FragCoord.xy),0).rgb; vec2 p=(vU-.5)*vec2(uTi,1.);
  if(uM[1].z>0.) c=1.-(1.-c)*(1.-min(textureLod(uChoi,vU,0.).rgb*uM[1].z,1.));
  if(uNang.z>0.){ vec2 s=uNang.xy*vec2(uTi,1.); float d=length(p-s),h=.36*exp(-d*2.1)+.30*exp(-d*7.); vec2 u=(p-s)/max(d,1e-3);
    float g=atan(u.y,u.x),t=.5+.5*sin(g*9.+1.3)*sin(g*5.-.7),x=0.; if(uNang.w>0.){ for(int i=0;i<10;i++){ vec2 q=vU+(uNang.xy+.5-vU)*(float(i)+.5)/10.; x+=step(.99995,textureLod(uSau,clamp(q,.001,.999),0.).r); } x=x/10.*uNang.w*exp(-d*1.5)*(.55+.45*t); }
    vec2 m=uNang.xy+.5; float ho=0.; for(int i=0;i<16;i++){ float a=float(i)*2.39996; ho+=step(.99995,textureLod(uSau,clamp(m+vec2(cos(a)/uTi,sin(a))*.035*sqrt((float(i)+.5)/16.),.001,.999),0.).r)/16.; }
    ho=mix(mix(.25,1.,ho),1.,smoothstep(.5,.62,max(abs(uNang.x),abs(uNang.y))));     // nhà, cây che mặt trời thì quầng nhạt đi; mặt trời ngoài khung thì không biết, để nguyên
    c=1.-(1.-c)*(1.-uNangMau*clamp(h*ho*uNang.z+x*.34,0.,.85));
    for(int i=0;i<3;i++){ float k=float(i); vec2 o=-s*(.35+.42*k); float r=.035+.03*k; c+=uNangMau.bgr*vec3(.6,.9,1.)*.05*ho*uNang.w*smoothstep(r,r*.82,length(p-o)); } }
  if(uM[1].w>0.){ vec2 q=p-uM[4].xy; float d=length(q),g=(atan(q.y,q.x)/6.2832+.5)*110.,n=floor(g),f=fract(g),b=bam(n+uKhung*17.); float r=mix(.50,.86,bam(n*1.7+uKhung*5.)); 
    c=mix(c,vec3(1.),uM[1].w*step(.62,b)*smoothstep(r,r+.30,d)*smoothstep(0.,.35,f)*smoothstep(1.,.65,f)*.62); }
  float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,uM[0].x); c=(c-.5)*uM[0].y+.5; c*=vec3(uM[0].zw,uM[1].x);
  float v=length(vU-.5)*2.; v=clamp((v-.75)/.75,0.,1.); c*=1.-uM[1].y*v*v*(3.-2.*v); c=mix(c,uM[2].rgb,uM[2].w); ra=vec4(clamp(c,0.,1.),1.); }`;

// ── hạt
const VS_HAT = DAU + `layout(location=0) in vec4 a0; layout(location=1) in vec4 a1; layout(location=2) in vec4 a2; layout(location=3) in vec4 a3; layout(location=4) in vec4 a4; layout(location=5) in vec4 a5; layout(location=6) in vec4 a6;
uniform mat4 uVP; uniform vec3 uMat, uR, uT, uB; uniform float uGio, uGioThat; uniform vec4 uNeo[9]; uniform vec4 uCh;
out vec2 vQ; out vec4 vM; out vec3 vM2; flat out ivec2 vK; out float vZ; flat out vec4 vX; flat out vec2 vG;     // vX: tuổi 0..1, viền, cỡ (m), số ngẫu nhiên
float han(float x){ x=clamp(x,0.,1.)-1.; return 1.+2.7*x*x*x+1.7*x*x; }
void main(){ gl_Position=vec4(2.,2.,2.,1.); int K=int(a5.y); float u=(K==4?uGioThat:uGio)-a0.w,k=u/a1.w; vK=ivec2(K,int(a5.z)); vQ=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.; vM=vec4(0.); vM2=vec3(0.); vZ=0.; vX=vec4(k,a6.z,1.,a6.y); vG=vec2(1.,0.);
  if(u<0.||k>=1.) return; float c=a2.y,e=c>.01?(1.-exp(-c*u))/c:u; vec3 P=a0.xyz;
  vec3 V=a1.xyz; float roi=c>.01?(u-e)/c:u*u*.5; vec3 D=V*e; D.z-=a2.x*roi; if(K!=3&&K!=6) P+=D; vec3 W=V*(c>.01?exp(-c*u):1.); W.z-=a2.x*e;
  float s=mix(a2.z,a2.w,1.-(1.-k)*(1.-k)),mo=a3.w,g=a4.w+a5.x*u; int neo=int(a5.w); vec4 N=uNeo[neo]; if(neo>0){ float co=cos(N.w),si=sin(N.w); if(K==${4}) P+=N.xyz; else { P=N.xyz+vec3(P.x*co-P.y*si,P.x*si+P.y*co,P.z); W=vec3(W.x*co-W.y*si,W.x*si+W.y*co,W.z); } }
  bool nam=P.z<a6.x+s*.35&&K!=3&&K!=6; if(nam){ P.z=a6.x+(K==1?.02:s*.35); if(K==1) g=a4.w+a5.x*.6; }
  if(K==7){ vec3 H=vec3(20.,20.,11.),O=uMat-uB*8.; O.z+=1.5; P=a0.xyz*H+V*u+vec3(sin(u*1.3+a6.y*40.),cos(u*1.1+a6.y*60.),0.)*.35; P=O+mod(P-O+H*.5,H)-H*.5; vec3 q=abs(P-O)/(H*.5); mo*=smoothstep(1.,.8,max(q.x,max(q.y,q.z)))*min(1.,u*3.)*min(1.,(a1.w-u)*3.); s=a2.w; if(P.z<a6.x) return; float g_=-dot(P-uMat,uB); mo*=smoothstep(2.2,4.5,g_); s=min(s,g_*min(uCh.y,uCh.x*.5625)*.045); if(a6.z<0.) mo*=.12+.88*pow(.5+.5*sin(u*(1.4+2.2*a6.y)+a6.y*60.),1.6); }
  if(K==8){ vec3 H=vec3(18.,18.,12.),O=uMat-uB*7.; O.z+=1.; P=a0.xyz*H+V*u; P=O+mod(P-O+H*.5,H)-H*.5; vec3 q=abs(P-O)/(H*.5); float g_=-dot(P-uMat,uB); mo*=smoothstep(1.,.85,max(q.x,q.y))*min(1.,u*1.5)*min(1.,(a1.w-u)*1.5)*smoothstep(1.4,3.6,g_); }     // sát ống kính thì bỏ, khỏi che mặt nhân vật
  if(K==9){ float c=u/.55+a6.y*7.,n=floor(c); k=fract(c); vec2 b=fract(sin(vec2(n*12.9+a6.y*78.2,n*39.3+a6.y*11.1))*43758.5); P.xy=a0.xy+(b-.5)*1.4; P.z=a0.z; mo*=(1.-k)*min(1.,u*1.5)*min(1.,(a1.w-u)*1.5); vX.x=k; vK.x=9; }
  vec3 L=P-uMat; float z=-dot(L,uB); if(z<.35&&K!=4) return; vec3 X=uR,Y=uT; vec2 q=vQ;
  if(K==0||K==5) mo*=smoothstep(.6,2.6,z);
  if(K==8){ Y=normalize(V)*a2.w; X=normalize(cross(uB,V))*max(a2.z,z*uCh.y*.0013); s=1.; }
  else if(K==9){ float r=mix(a2.z,a2.w,sqrt(k)); X=vec3(max(r,z*.004),0.,0.); Y=vec3(0.,max(r,z*.004),0.); s=1.; mo*=smoothstep(34.,12.,z); }
  else if(K==3||K==6){ X=vec3(V.xy,0.); if(K==3){ X=normalize(X)*length(V.xy)*.5; Y=normalize(vec3(-V.y,V.x,0.))*s; mo*=1.-smoothstep(.55,1.,k); } else { float r=mix(a2.z,a2.w,1.-(1.-k)*(1.-k)*(1.-k)); X=vec3(r,0.,0.); Y=vec3(0.,r,0.); mo*=1.-k; } s=1.; X.z=0.; }
  else if(K==2&&a6.z<.5&&K!=7){ vec3 h=W; h-=uB*dot(h,uB); float l=length(h); if(l>.3){ X=h/l*(1.+min(l*.045/max(s,.01),7.)); Y=normalize(cross(uB,h)); } mo*=1.-k*k; }
  else if(K==4){ float vao=han(u/.22),ra_=smoothstep(0.,.18,(a1.w-u)); s=min(s,min(uCh.y,uCh.x*.5625)*z*.19)*vao*ra_; float lac=g+.16*sin(u*7.)*exp(-u*1.6); X=uR*cos(lac)+uT*sin(lac); Y=uT*cos(lac)-uR*sin(lac); vec3 Q=vec3(dot(L,uR),dot(L,uT),z); if(z<1.||abs(Q.x)>uCh.x*z+s||Q.y<-uCh.y*z-2.*s) return; vec2 bi=vec2(uCh.x,uCh.y)*z-s*1.05; Q.xy=clamp(Q.xy,-bi,bi); L=uR*Q.x+uT*Q.y-uB*z; P=uMat+L; }
  else { float co=cos(g),si=sin(g); X=uR*co+uT*si; Y=uT*co-uR*si; if(K==1||K==7){ float n=a5.x!=0.&&(vK.y==9||vK.y==10||vK.y==12)?cos(u*abs(a5.x)*1.7+a6.y*9.):1.; if(nam&&vK.y==12){ X=vec3(co,si,0.); Y=vec3(-si,co,0.); } else X*=abs(n)<.18?.18:n; vX.w=n; if(K==1) mo*=1.-smoothstep(.75,1.,k); } }
  vG=vec2(dot(X,uR),dot(X,uT)); vG=normalize(vG+1e-5);
  L+=(X*q.x+Y*q.y)*s; vM=vec4(a3.rgb,mo); vM2=a4.rgb; vX.z=s; vZ=-dot(L,uB); gl_Position=uVP*vec4(L,1.); }`;
const FS_HAT = DAU + SAU_Z + `in vec2 vQ; in vec4 vM; in vec3 vM2; flat in ivec2 vK; in float vZ; flat in vec4 vX; flat in vec2 vG; out vec4 ra; uniform sampler2DArray uSDF, uKhoi; uniform vec2 uNangMh; uniform float uTam; uniform vec2 uCo;
void main(){ int K=vK.x; float s=zz(texelFetch(uSau,ivec2(gl_FragCoord.xy),0).r),d=s-vZ,a=vM.w; vec2 q=vQ; vec3 c=vM.rgb;
  if(K==9){ float r=length(q),e=vX.x; a*=smoothstep(-.08-vZ*.010,-.01-vZ*.004,d)*(smoothstep(1.,.90,r)*smoothstep(.66,.84,r)+.9*smoothstep(.34,.0,r)*(1.-smoothstep(0.,.3,e))); if(a<.004) discard; ra=vec4(c*a,a); return; }
  if(K==8){ a*=(1.-abs(q.x))*smoothstep(1.,.35,abs(q.y))*clamp(d*8.+.5,0.,1.); if(a<.004) discard; ra=vec4(c*a,a*.8); return; }
  if(K==3||K==6){ a*=smoothstep(-.10-vZ*.012,-.02-vZ*.006,d); if(a<.004) discard;
    if(K==3) a*=smoothstep(1.,.62,abs(q.y)); else { float r=length(q),k=vX.x; a*=smoothstep(1.,.93,r)*smoothstep(.62+.3*k,.86+.1*k,r); }
    ra=vec4(c*a,a); return; }
  if(K==4){ if(vX.y<.5) discard; } else { float m=K==0||K==5?vX.z*.45:K==2&&vX.z>.6?vX.z*.5:.03; a*=clamp(d/m+(K==0||K==5?0.:m>.04?.1:.5),0.,1.); if(a<.004) discard; }
  if(K==0||K==5){ vec4 t=texture(uKhoi,vec3(q.x*.5+.5,.5-q.y*.5,float(vK.y))); vec2 n=t.rg*2.-1.; n=vec2(n.x*vG.x-n.y*vG.y,n.x*vG.y+n.y*vG.x); float k=vX.x;     // pháp tuyến quay theo cụm khói
    float an=t.a; float tan_=K==5?k*k:k; an*=smoothstep(tan_*.95-.12,tan_*.95+.10,t.b*.75+.30*(1.-tan_)+.02); if(an*a<.004) discard; 
    float ndl=dot(vec3(n,sqrt(max(0.,1.-dot(n,n)))),normalize(vec3(uNangMh*.75,.62))),b=smoothstep(-.05,.95,ndl);
    if(K==0){ c=mix(c,vM2,k)*mix(vec3(.70,.75,.90),vec3(1.05,1.04,1.),b); a*=an*(1.-smoothstep(.55,1.,k)); }
    else { float h=clamp(k*1.15+(1.-t.b)*.42-.05,0.,1.); bool to=vX.y>.5; vec3 loi=vec3(1.,.98,.80),nong=vM.rgb,lua=to?vec3(1.,.36,.06):vM2,tro=to?mix(vM2,vM2*1.9,b):vM2*.8;
      c=h<.28?loi:h<.5?mix(loi,nong,smoothstep(.28,.42,h)):mix(nong,lua,smoothstep(.5,.66,h)); if(to) c=mix(c,tro,smoothstep(.26,.52,k+(.5-t.b)*.25)); a*=an*(1.-smoothstep(.72,1.,k)); }
    ra=vec4(c*a,a); return; }
  if(K==2&&vX.y>1.5){ float r=length(q),k=vX.x; a*=smoothstep(1.,.9,r)*smoothstep(.55+.3*k,.9,r)*(1.-k); ra=vec4(mix(vM2,vec3(1.),.5)*a,a*.35); return; }     // vòng sóng quay về ống kính
  if(K==2||(K==7&&vX.y<0.)){ float r=length(q),h=max(0.,1.-r); h=h*h*(3.-2.*h); float loi=smoothstep(.55,.95,h); a*=K==7?h*h*.6+.4*h:h; bool dam=K==2&&vX.y>.2&&vX.y<.6; ra=dam?vec4(mix(mix(vM2,c,h),vec3(1.),loi*.35)*min(a*1.5,1.),min(a*1.5,1.)*.96):vec4(mix(mix(vM2,c,h),vec3(1.),loi*(K==7?.4:.8))*a*1.15,a*.25); return; }     // dam: tia pháo hoa ban ngày, che nền trời sáng
  vec2 e=q*.5+.5; float t=(texture(uSDF,vec3(e.x,1.-e.y,float(vK.y))).r-.5)*2.*uTam,w=max(fwidth(t),1e-4),day=vX.y*.05;
  if(vX.y>0.){ float bo=clamp((t+day+.03)/w+.5,0.,1.),vi=clamp((t+day)/w+.5,0.,1.),lo=clamp(t/w+.5,0.,1.); vec3 m=mix(vM2,c,smoothstep(-.55,.5,q.y)); m=mix(m,vec3(1.),.55*smoothstep(.035,.06,t)*smoothstep(.1,.55,q.y-q.x*.4)*step(.5,vX.y)); c=mix(mix(vec3(.16,.09,.20),vec3(1.),vi),m,lo); a*=bo; }
  else { a*=clamp(t/w+.5,0.,1.); float sg=vK.y==13?1.:.80+.25*abs(vX.w); c=mix(vM2,c,.5+.5*q.y)*sg; if(vK.y==13){ float r=length(q)/.7; a*=.22+.75*smoothstep(.72,1.,r)+.9*smoothstep(.22,.05,length(q-vec2(-.24,.28))); c=mix(c,vec3(1.),.5); } }
  if(a<.004) discard; ra=vec4(c*a,a); }`;

// ── chữ
const VS_CHU = DAU + `layout(location=0) in vec4 a0; layout(location=1) in vec4 a1; layout(location=2) in vec4 a2; uniform vec2 uCo; uniform float uEm; out vec3 vE; flat out vec3 vA; flat out int vB;
void main(){ vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1); float U=min(uCo.y,uCo.x*.5625); vec2 k=a1.xy*U*uEm,d=(q-vec2(.5,.25))*k; float c=cos(a1.z),s=sin(a1.z); vec2 p=a0.xy*uCo*.5+a0.zw*U+vec2(d.x*c-d.y*s,d.x*s+d.y*c);
  vE=vec3(q.x,1.-q.y,a2.x); vA=vec3(a1.w,1./min(k.x,k.y),a2.z); vB=int(a2.y); gl_Position=vec4(p/uCo*2.,0.,1.); }`;
const FS_CHU = DAU + `in vec3 vE; flat in vec3 vA; flat in int vB; out vec4 ra; uniform sampler2DArray uSDF; uniform vec4 uKieu[96]; uniform float uTam, uEm; uniform int uLuot;
float lay(float y){ return (texture(uSDF,vec3(vE.x,vE.y-y,vE.z)).r-.5)*2.*uTam; }
void main(){ vec4 A=uKieu[vB*4],B=uKieu[vB*4+1],V=uKieu[vB*4+2],N=uKieu[vB*4+3]; float px=vA.y,t=lay(0.),v=V.w*1.15/uEm;
  if(uLuot==0){ float d=t; if(N.w>0.) for(int i=1;i<5;i++) d=max(d,lay(N.w/uEm*float(i)/4.)); float a=clamp((d+v)/px+.5,0.,1.)*vA.x,b=clamp((t+v)/px+.5,0.,1.); if(a<.003) discard; ra=vec4(mix(N.rgb,V.rgb,b)*a,a); return; }
  float a=clamp((t+.012)/px+.5,0.,1.)*vA.x; if(a<.003) discard; float y=clamp((.75-vE.y)*uEm/.72,0.,1.); vec3 c=mix(B.rgb,A.rgb,y); c=mix(c,vec3(1.),.5*smoothstep(.016,.028,t)*smoothstep(.62,.70,y)*smoothstep(.98,.9,y)); ra=vec4(c*a,a); }`;

function nap({ gl, s, F, tk, tex2D, dungCT, kiemCT, VS, NHE, Loi }) {
  const H = s.J.hieu_ung, { w, h, N } = s, bt = (o, n) => { const f = F(o, Math.ceil(n / 4)); return new Uint8Array(f.buffer, f.byteOffset, n); }, SM = H.so_man;
  const o = { nhom: F(H.nhom, N * 6), man: F(H.man, N * SM), neo: F(H.neo, N * 32), dau: F(H.chu.dau, N * 2), xe: H.xe.map(x => ({ M: F(x.ma_tran, N * 16), q: F(x.quay, N), lo: x.hop[0], hi: x.hop[1], banh: x.banh })) };
  const mang = (dv, fmt, f2, d, co, k) => { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + dv); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(co) | 0, fmt, co, co, d.n); gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, co, co, d.n, f2, gl.UNSIGNED_BYTE, bt(d.off, co * co * k * d.n)); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); for (const v of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D_ARRAY, v, gl.CLAMP_TO_EDGE); tk.boNho += co * co * k * d.n * 1.33; return t; };
  if (H.sdf.n > gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS)) throw new Loi('Chữ trên hình dùng quá nhiều ký tự khác nhau.');
  o.tS = mang(SDF, gl.R8, gl.RED, H.sdf, H.sdf.co, 1); o.tK = mang(KHOI, gl.RGBA8, gl.RGBA, H.khoi, H.khoi.co, 4);
  const vao = (off, n, k) => { const v = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, n ? F(off, n * k) : new Float32Array(k), gl.STATIC_DRAW); for (let i = 0; i < k / 4; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribDivisor(i, 1); } gl.bindVertexArray(null); tk.boNho += n * k * 4; return { v, b, k, datDau: d => { gl.bindBuffer(gl.ARRAY_BUFFER, b); for (let i = 0; i < k / 4; i++) gl.vertexAttribPointer(i, 4, gl.FLOAT, false, k * 4, d * k * 4 + i * 16); } }; };
  o.hat = vao(H.hat.off, H.hat.n, 28); o.hatSo = H.hat.n ? F(H.hat.off, H.hat.n * 28) : new Float32Array(28);
  { let m = 1; for (let i = 0; i < N; i++) m = Math.max(m, o.nhom[i * 6 + 3] - o.nhom[i * 6 + 2]); o.xepSo = new Float32Array(m * 28); o.xepB = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, o.xepB); gl.bufferData(gl.ARRAY_BUFFER, m * 112, gl.DYNAMIC_DRAW); }
  /** Hạt còn sống trong [a, b) xếp xa trước gần sau (khói gần phải che khói xa). Trả về số hạt. */
  const xepHat = (a, b, u, P, B, neo) => {
    const S = o.hatSo, ds = [];
    for (let i = a; i < b; i++) {
      const q = i * 28, t = u - S[q + 3]; if (t < 0 || t >= S[q + 7]) continue;
      const c = S[q + 9], e = c > .01 ? (1 - Math.exp(-c * t)) / c : t, k = S[q + 23] * 4; let x = S[q] + S[q + 4] * e, y = S[q + 1] + S[q + 5] * e, z = S[q + 2] + S[q + 6] * e - S[q + 8] * (c > .01 ? (t - e) / c : t * t / 2);
      if (k) { const co = Math.cos(neo[k + 3]), si = Math.sin(neo[k + 3]); [x, y] = [neo[k] + x * co - y * si, neo[k + 1] + x * si + y * co]; z += neo[k + 2]; }
      ds.push([-((x - P[0]) * B[0] + (y - P[1]) * B[1] + (z - P[2]) * B[2]), i]);
    }
    ds.sort((p, q) => q[0] - p[0] || p[1] - q[1]); ds.forEach(([, i], j) => o.xepSo.set(S.subarray(i * 28, i * 28 + 28), j * 28)); return ds.length;
  };
  o.chu = vao(H.chu.off, H.chu.n, 12);
  const den = (rw, rh) => { const t = tex2D(PHU, gl.RGBA8, rw, rh, 0, 0, null, gl.LINEAR), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Loi('Card đồ họa không tạo được bộ đệm hiệu ứng'); tk.boNho += rw * rh * 4; return { t, f, w: rw, h: rh }; };
  o.A = den(w, h); o.n1 = den(w >> 1, h >> 1); o.n2 = den(w >> 1, h >> 1); o.c1 = den(w >> 2, h >> 2); o.c2 = den(w >> 2, h >> 2);
  gl.activeTexture(gl.TEXTURE0 + PHU); gl.bindTexture(gl.TEXTURE_2D, s.tRa); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
  const XE = 4, ct = { nhoe: dungCT(VS, FS_NHOE(NHE ? 5 : 9, XE)), xa: dungCT(VS, FS_XA), mo: dungCT(VS, FS_MO), choi: dungCT(VS, FS_CHOI), loc: dungCT(VS, FS_LOC), cuoi: dungCT(VS, FS_CUOI), hat: dungCT(VS_HAT, FS_HAT), chu: dungCT(VS_CHU, FS_CHU) };
  for (const c of Object.values(ct)) { kiemCT(c); gl.useProgram(c.p); for (const [k, v] of [['uSau', SAU], ['uMau', MAU], ['uMo', PHU], ['uChoi', PHU], ['uSDF', SDF], ['uKhoi', KHOI]]) if (c.u[k]) gl.uniform1i(c.u[k], v); }
  gl.useProgram(ct.chu.p); if (H.kieu.length) gl.uniform4fv(ct.chu.u.uKieu, H.kieu.flat()); gl.uniform1f(ct.chu.u.uTam, H.sdf.tam); gl.uniform1f(ct.chu.u.uEm, H.sdf.em); gl.uniform2f(ct.chu.u.uCo, w, h); gl.useProgram(ct.hat.p); gl.uniform1f(ct.hat.u.uTam, H.sdf.tam * 2);
  tk.hatTong = H.hat.n; tk.mucHieuUng = H.muc;
  const gan = (u, t, k = gl.TEXTURE_2D) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(k, t); };
  const phepNguoc = (M, k, P) => {     // nghịch đảo của ma trận gốc xe, tính từ chỗ máy đứng
    const a = [0, 1, 2].map(c => [M[k + c * 4], M[k + c * 4 + 1], M[k + c * 4 + 2]]), x = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], r = [x(a[1], a[2]), x(a[2], a[0]), x(a[0], a[1])], d = a[0][0] * r[0][0] + a[0][1] * r[0][1] + a[0][2] * r[0][2], t = [0, 1, 2].map(c => M[k + 12 + c] - P[c]);
    const m = new Float32Array(16); for (let i = 0; i < 3; i++) { for (let c = 0; c < 3; c++) m[c * 4 + i] = r[i][c] / d; m[12 + i] = -(r[i][0] * t[0] + r[i][1] * t[1] + r[i][2] * t[2]) / d; } m[15] = 1; return m; };

  /** Vẽ hiệu ứng khung i lên s.fRa. Trả về [số lệnh vẽ, số tam giác]. */
  const ve = (i, { VP, P, R, T, B, tx, ty, A, B_ }) => {
    const m = o.man.subarray(i * SM, i * SM + SM), ch = c => { gl.useProgram(c.p); if (c.u.uCh) gl.uniform4f(c.u.uCh, tx, ty, A, B_); return c.u; }, phu = (f, c) => { gl.bindFramebuffer(gl.FRAMEBUFFER, f.f || f); gl.viewport(0, 0, f.w || w, f.h || h); const u = ch(c); lenh++; tam++; return u; }, tam3 = () => gl.drawArrays(gl.TRIANGLES, 0, 3); let lenh = 0, tam = 0;
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.bindVertexArray(s.vaoRong); gan(SAU, s.tSau); gan(SDF, o.tS, gl.TEXTURE_2D_ARRAY); gan(KHOI, o.tK, gl.TEXTURE_2D_ARRAY); gan(PHU, null);
    const net = [m[14], m[18], m[12], m[13]], coMo = m[13] > .02;
    if (coMo) { gan(MAU, s.tRa); let u = phu(o.n1, ct.xa); gl.uniform4fv(u.uN, net); tam3(); gan(MAU, o.n1.t); u = phu(o.n2, ct.mo); const r = .012 * Math.min(1.4, m[13]); gl.uniform2f(u.uB, r * h / w, r); tam3(); gan(PHU, o.n2.t); }
    // khung liền kề cùng cảnh quay để biết vận tốc
    const cung = j => j >= 0 && j < N && s.canhMT[j] === s.canhMT[i] && o.man[j * SM + 21] === m[21], j = cung(i - 1) ? i - 1 : cung(i + 1) ? i + 1 : i, dau = j > i ? -1 : 1;
    { const u = phu(o.A, ct.nhoe); gan(MAU, s.tRa); gl.uniform4f(u.uN, j === i ? 0 : net[0] * dau, net[1], net[2], coMo ? net[3] : 0); gl.uniform2f(u.uCo, w, h); gl.uniform3fv(u.uR, R); gl.uniform3fv(u.uT, T); gl.uniform3fv(u.uB, B);
      if (j !== i && net[0] > 0) {
        const cu = mayQuay(s, j), PJ = cu.P; gl.uniformMatrix4fv(u.uCu, false, cu.VP); gl.uniform3f(u.uDich, P[0] - PJ[0], P[1] - PJ[1], P[2] - PJ[2]);
        const ds = o.xe.map(x => [Math.hypot(x.M[i * 16 + 12] - P[0], x.M[i * 16 + 13] - P[1], x.M[i * 16 + 14] - P[2]), x]).filter(x => x[0] < 60).sort((a, b) => a[0] - b[0]).slice(0, XE), ng = new Float32Array(16 * XE), tr = new Float32Array(16 * XE), lo = new Float32Array(3 * XE), hi = new Float32Array(3 * XE), ba = new Float32Array(16 * XE), qu = new Float32Array(XE);
        ds.forEach(([, x], k) => { ng.set(phepNguoc(x.M, i * 16, P), k * 16); const M = x.M.slice(j * 16, j * 16 + 16); M[12] -= PJ[0]; M[13] -= PJ[1]; M[14] -= PJ[2]; tr.set(M, k * 16); lo.set([x.lo[0] - .05, x.lo[1] - .1, Math.max(x.lo[2], 0) + .05], k * 3); hi.set([x.hi[0] + .05, x.hi[1] + .1, x.hi[2] + .3], k * 3); x.banh.forEach((b, e) => ba.set([b[0], b[1], b[2], b[3] + .03], k * 16 + e * 4)); qu[k] = Math.max(-1.1 * x.banh[0][2], Math.min(1.1 * x.banh[0][2], x.q[j] - x.q[i])); });
        gl.uniform1i(u.uSoXe, ds.length); gl.uniformMatrix4fv(u.uNguoc, false, ng); gl.uniformMatrix4fv(u.uTruoc, false, tr); gl.uniform3fv(u.uLo, lo); gl.uniform3fv(u.uHi, hi); gl.uniform4fv(u.uBanh, ba); gl.uniform1fv(u.uQuay, qu); }
      tam3(); }
    // hạt: màu đã nhân độ đậm nên khói (che) và lửa (cộng) vẽ chung một lượt
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); let soHat = 0;
    { const u = ch(ct.hat), n = o.nhom, neo = new Float32Array(36); neo.set(o.neo.subarray(i * 32, i * 32 + 32), 4); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uMat, P); gl.uniform3fv(u.uR, R); gl.uniform3fv(u.uT, T); gl.uniform3fv(u.uB, B); gl.uniform1f(u.uGio, m[19]); gl.uniform1f(u.uGioThat, m[20]); gl.uniform4fv(u.uNeo, neo); const L = s.nang, c = v => v[0] * L[0] + v[1] * L[1] + v[2] * L[2]; gl.uniform2f(u.uNangMh, c(R), c(T)); gl.bindVertexArray(o.hat.v);
      for (let g = 0; g < 3; g++) { const a = n[i * 6 + g * 2], b = n[i * 6 + g * 2 + 1]; if (b <= a) continue; let sl = b - a;
        if (g !== 1) o.hat.datDau(a);
        else { sl = xepHat(a, b, m[19], P, B, neo); if (!sl) continue; gl.bindBuffer(gl.ARRAY_BUFFER, o.xepB); gl.bufferSubData(gl.ARRAY_BUFFER, 0, o.xepSo, 0, sl * 28); for (let j = 0; j < 7; j++) gl.vertexAttribPointer(j, 4, gl.FLOAT, false, 112, j * 16); }
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, sl); lenh++; tam += sl * 2; soHat += sl; } }
    gl.disable(gl.BLEND); gl.bindVertexArray(s.vaoRong); tk.hat = Math.max(tk.hat || 0, soHat);
    if (m[6] > 0) { gan(PHU, null); gan(MAU, o.A.t); let u = phu(o.c1, ct.choi); gl.uniform2f(u.uB, 1 / w, 1 / h); tam3(); const kq = Math.min(h, w * .5625) / 1080;     // độ tỏa theo cỡ hình; hình to thì lọc thêm một lượt hẹp cho khỏi sọc
      for (const q of kq > 1.2 ? [kq, kq * .4] : [kq]) { gan(MAU, o.c1.t); u = phu(o.c2, ct.loc); gl.uniform2f(u.uB, q / o.c1.w, 0); tam3(); gan(MAU, o.c2.t); u = phu(o.c1, ct.loc); gl.uniform2f(u.uB, 0, q / o.c1.h); tam3(); }
      gan(PHU, o.c1.t); }
    gan(MAU, o.A.t);
    { const u = phu(s.fRa, ct.cuoi), L = s.nang, z = -(B[0] * L[0] + B[1] * L[1] + B[2] * L[2]), x = (R[0] * L[0] + R[1] * L[1] + R[2] * L[2]) / tx, y = (T[0] * L[0] + T[1] * L[1] + T[2] * L[2]) / ty; let nx = 0, ny = 0, d = 0, tia = 0;
      if (z > .05) { nx = x / z / 2; ny = y / z / 2; const xa = Math.max(Math.abs(nx), Math.abs(ny)) * 2; d = m[15] * Math.min(1, Math.max(0, (3.2 - xa) / 2)); tia = m[15] * Math.min(1, Math.max(0, (1.7 - xa) / .7)); }
      gl.uniform4fv(u.uM, m); gl.uniform4f(u.uNang, nx, ny, d, tia); gl.uniform3f(u.uNangMau, 1, .93, .74); gl.uniform1f(u.uTi, w / h); gl.uniform1f(u.uKhung, (i >> 1) % 97); tam3(); }
    const a = o.dau[i * 2], n = o.dau[i * 2 + 1];
    if (n) { gl.enable(gl.BLEND); const u = ch(ct.chu); gl.bindVertexArray(o.chu.v); o.chu.datDau(a); for (const l of [0, 1]) { gl.uniform1i(u.uLuot, l); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); lenh++; tam += n * 2; } gl.disable(gl.BLEND); }
    gan(MAU, null); gan(SAU, null); gan(PHU, null); return [lenh, tam];
  };
  /** Máy quay ở khung k: cùng công thức với ve.js. */
  function mayQuay(s, k) {
    const P = s.may.P.subarray(k * 3, k * 3 + 3), q = [...s.may.Q.subarray(k * 4, k * 4 + 4)], l = Math.hypot(...q), [x, y, z, t] = q.map(v => v / l), R = [1 - 2 * (y * y + z * z), 2 * (x * y + z * t), 2 * (x * z - y * t)], T = [2 * (x * y - z * t), 1 - 2 * (x * x + z * z), 2 * (y * z + x * t)], B = [2 * (x * z + y * t), 2 * (y * z - x * t), 1 - 2 * (x * x + y * y)], ty = Math.tan(s.may.f[k] / 2), tx = ty * s.w / s.h;
    const VP = new Float32Array(16); for (let c = 0; c < 3; c++) { VP[c * 4] = R[c] / tx; VP[c * 4 + 1] = T[c] / ty; VP[c * 4 + 2] = B[c]; VP[c * 4 + 3] = -B[c]; } return { P, VP }; }
  return { ve };
}
window.NTVHieuUng = { nap };
})();
