/* NTV: máy vẽ nhanh. WebGL2 thuần, không thư viện ngoài.
   Đọc canh.json + canh.bin (định dạng ghi ở đầu nguon/xuat_nhanh.py), vẽ từng khung như một hàm thuần của số khung.
   Hệ toạ độ giữ nguyên của Blender (Z lên, mét); chỉ ma trận chiếu đổi sang OpenGL. */
'use strict';
(() => {
let NHE = false;                                           // vẽ bằng bộ xử lý (không có card dùng được): bớt chi tiết để vẫn xong trong vài phút
let BONG = 2048; const SO_TANG = 3, CHIA = [11, 46, 260];  // bóng đổ: cỡ bản đồ, khoảng cách từng tầng (mét)
let BUOC_LUOI = 114, TI_BONG = 940;                      // tâm tầng nhảy theo ô 114 texel nên bóng không rung và dùng lại được
const GAN = .25, XA = 6000;
const U = { inst: 0, vl: 1, lut: 2, b0: 3, b1: 4, b2: 5, bd: 6, long: 7, anh: 8, mau: 9, sau: 10, ao: 11, mt: 12, kv: 13 };
const KV = [128, 128, 12];                                  // khối trời thấy được quanh đường máy đi: nhà cao, tán cây che bớt ánh trời ở phố hẹp và gốc rừng
const MT = 128;                                             // ảnh môi trường quanh nhân vật cho phản chiếu: 6 mặt 128 điểm, vẽ một lần mỗi cảnh quay
const O_SOI = 24, O_LONG = .0125;                           // vân lông: 24 ô mỗi vòng lặp, mỗi ô 12,5 mm một sợi
const LUT_W = 256, LUT_H = 10;                             // hàng 0-7: phản chiếu theo độ nhám, 8: khuếch tán, 9: nền trời

// ───────────────────────── GLSL ─────────────────────────
const DAU = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp sampler2DShadow; precision highp samplerCube;
`;
const VS_CHUNG = `
layout(location=0) in vec3 aP; layout(location=1) in vec4 aN; layout(location=2) in vec4 aC;
layout(location=3) in uint aM; layout(location=4) in uint aI; layout(location=5) in vec2 aU;
#ifdef LONG
layout(location=6) in vec4 aF; uniform float uSoLop;
#endif
uniform sampler2D uInst; uniform mat4 uVP; uniform vec3 uMat;
#ifdef XUONG
layout(location=7) in uvec4 aX; layout(location=8) in vec4 aW; uniform int uHX;      // da theo xương (nguon/da_xuong.py): 4 xương và trọng số mỗi đỉnh, ma trận 3x4 nằm ở hàng uHX của uInst
mat3x4 xuongDa(){ mat3x4 m=mat3x4(0.); for(int k=0;k<4;k++){ int c=int(aX[k])*3; m+=aW[k]*mat3x4(texelFetch(uInst,ivec2(c,uHX),0),texelFetch(uInst,ivec2(c+1,uHX),0),texelFetch(uInst,ivec2(c+2,uHX),0)); } return m; }
#endif
#ifdef BD
uniform sampler2D uBD; uniform int uSoBD; uniform vec2 uTS[8];      // (texel đầu, trọng số)
void bienDang(inout vec3 p, inout vec3 n){
  for(int k=0;k<uSoBD;k++){ int i=int(uTS[k].x)+gl_VertexID*2;
    p+=texelFetch(uBD,ivec2(i&2047,i>>11),0).xyz*uTS[k].y; i++; n+=texelFetch(uBD,ivec2(i&2047,i>>11),0).xyz*uTS[k].y; } }
#endif
`;
const VS_MAU = DAU + '//DEFS\n' + VS_CHUNG + `
centroid out vec3 vW, vN; out vec3 vL, vD; centroid out vec4 vC;   // centroid: điểm mẫu ở viền nằm ngoài tam giác thì ngoại suy sai, sườn núi viền chấm đen
 flat out vec4 vT; flat out uint vM; flat out float vTinh; uniform int uHT;
#ifdef GIO
uniform vec4 uGio; uniform vec2 uGioT; uniform float uGiay; centroid out vec3 vB;      // gió: (z0, z1, biên, vòng), (chu kỳ, cờ cắm một bên?); vB: chỗ của đỉnh lúc lặng gió, khớp với lưới đã dựng bóng
#endif
#ifdef UV
out vec2 vU;
#endif
#ifdef LONG
out vec2 vH; out vec3 vT3;
#endif
#ifdef BIEN
uniform float uGiay; out vec2 vS;      // (độ sâu lúc nước lặng, nước đang dâng bao nhiêu), mét
#endif
void main(){
  vec3 p=aP, n=aN.xyz;
#ifdef BD
  bienDang(p,n);
#endif
  vL=aP;
#if defined(XUONG) && defined(LONG)
  vL*=2.2;      // nhân vật có xương cao chừng một mét rưỡi, sợi lông phải mảnh hơn thú trên xe cao ba mét
#endif
  vC=vec4(mix(aC.rgb/12.92,pow((aC.rgb+.055)/1.055,vec3(2.4)),step(.04045,aC.rgb)),aC.a);
  ivec2 o=ivec2(int(aI&255u)*4,int(aI>>8u)); vTinh=o.y<uHT?1.:0.;
  vec4 a=texelFetch(uInst,o,0),b=texelFetch(uInst,o+ivec2(1,0),0),c=texelFetch(uInst,o+ivec2(2,0),0); vT=texelFetch(uInst,o+ivec2(3,0),0);
  vec3 c0=vec3(a.x,b.x,c.x),c1=vec3(a.y,b.y,c.y),c2=vec3(a.z,b.z,c.z);
#ifdef GIO
  vB=vec3(dot(a,vec4(p,1.)),dot(b,vec4(p,1.)),dot(c,vec4(p,1.)));
  float f=6.2832*uGiay/uGioT.x+a.w*.31+b.w*.23, m=uGio.z*(.75+.25*sin(f*.31));      // mỗi bản sao lệch nhịp theo chỗ đứng
  if(uGioT.y>.5) p.y+=m*clamp((p.x-uGio.x)/(uGio.y-uGio.x),0.,1.)*sin(f-p.x*5.);
  else p.xy+=m*clamp((p.z-uGio.x-uGio.w*p.x*p.x)/(uGio.y-uGio.x),0.,1.)*vec2(sin(f),.6*sin(f*1.3+1.));
#endif
#ifdef LONG
  float h=(float(gl_InstanceID)+1.)/uSoLop; vH=vec2(h,clamp(aF.x*13.,.3,1.)); n=normalize(n);
  vec3 t=aF.yzw-n*dot(aF.yzw,n); t/=max(length(t),.2);
  p+=aF.x*1.1*(n*(.62*h-.22*h*h)+t*(.25*h+.6*h*h)); vT3=mat3(c0,c1,c2)*t;
      // đỉnh không lông (mép miệng, mép mắt) nằm yên trên da: kéo nó ra ngoài khung thì tam giác ở mép thành vệt dài
#endif
#ifdef XUONG
  mat3x4 X=xuongDa(); p=vec4(p,1.)*X; n=vec4(n,0.)*X;
#ifdef LONG
  vT3=mat3(c0,c1,c2)*(vec4(t,0.)*X);
#endif
#endif
  vW=vec3(dot(a,vec4(p,1.)),dot(b,vec4(p,1.)),dot(c,vec4(p,1.)));
#ifdef BIEN
  { float s=aC.a*5.-1.,t=uGiay,g=smoothstep(1.6,.2,s); vec2 q=vW.xy;      // ngoài khơi nhấp nhô, sát bờ cả mép nước cùng dâng lên rồi rút xuống
    float d=mix(.07*sin(q.x*.23+q.y*.09+t*1.1)+.05*sin(q.y*.27-q.x*.12+t*.8),.055*sin(t*1.25+.5*sin(q.y*.13)+.4*sin(q.x*.11)),g); vW.z+=d; vS=vec2(s,d); }
#endif
  vN=cross(c1,c2)*n.x+cross(c2,c0)*n.y+cross(c0,c1)*n.z; vN/=max(length(vN),1e-20); vM=aM;
#ifdef UV
  vU=aU;
#endif
  vD=vW-uMat;      // bản không centroid, chỉ để lấy đạo hàm: đạo hàm của biến centroid sai ở viền tam giác
  gl_Position=uVP*vec4(vW-uMat,1.);      // trừ vị trí máy trước để giữ độ chính xác
#ifndef LONG
  // sườn khuất của núi xa: ở cây số thứ hai độ sâu chỉ còn chính xác cỡ mét, đẩy lùi 1% để nó không lấm tấm qua sống núi
  if(vTinh>.5&&gl_Position.w>150.&&dot(vN,uMat-vW)<0.){ vec4 q=uVP*vec4((vW-uMat)*1.01,1.); gl_Position.z=q.z/q.w*gl_Position.w; }
#endif
}`;
const VS_BONG = DAU + '//DEFS\n' + VS_CHUNG + `
void main(){ vec3 p=aP,n=aN.xyz;
#ifdef BD
  bienDang(p,n);
#endif
#ifdef XUONG
  p=vec4(p,1.)*xuongDa();
#endif
  ivec2 o=ivec2(int(aI&255u)*4,int(aI>>8u)); vec4 q=vec4(p,1.);
  vec3 w=vec3(dot(texelFetch(uInst,o,0),q),dot(texelFetch(uInst,o+ivec2(1,0),0),q),dot(texelFetch(uInst,o+ivec2(2,0),0),q));
  gl_Position=uVP*vec4(w-uMat,1.); }`;
const FS_BONG = DAU + 'void main(){}';
// một lát của khối: từ mỗi ô nhìn ra 16 hướng trên bản đồ độ cao, lấy góc chân trời
const FS_KHOI = DAU + `out vec4 ra; uniform sampler2D uSau; uniform vec4 uK; uniform vec3 uO;     // uK: cạnh (m), z cao nhất, tầm cao, z lát ; uO: cỡ ô, cỡ bản đồ cao, lệch góc
float cao(vec2 p){ return uK.y-texelFetch(uSau,ivec2(clamp(p/uK.x,0.,.9999)*uO.y),0).r*uK.z; }
void main(){ vec2 p=gl_FragCoord.xy*uO.x; float z=uK.w; bool ok=cao(p)<z+.3;
  for(int r=1;r<9&&!ok;r++) for(int k=0;k<8;k++){ float g=float(k)*.7854+float(r); vec2 q=p+vec2(cos(g),sin(g))*float(r)*1.1; if(cao(q)<z+.3){ p=q; ok=true; break; } }
  if(!ok){ ra=vec4(.5,.5,.6,.35); return; }
  float c=0.; vec3 h=vec3(0.); for(int k=0;k<16;k++){ float g=(float(k)+uO.z)*.392699,t=.9,m=0.; vec2 d=vec2(cos(g),sin(g)); for(int j=0;j<15;j++){ m=max(m,(cao(p+d*t)-z)/t); t*=1.32; }
    float e=atan(m),s=sin(e); c+=1.-s; h+=vec3(d*(1.570796-e-s*cos(e))*.5,(1.-s*s)*.5); }
  c/=16.; h*=.392699/3.14159; ra=vec4(h*.5+.5,c); }`;

const FS_ANH_SANG = `
uniform sampler2D uVL, uLUT; uniform sampler2DShadow uB0, uB1, uB2;
uniform samplerCube uMT; uniform float uCoMT;
uniform vec3 uMat, uNang, uNangMau; uniform vec4 uBv[3]; uniform vec2 uBz[3]; uniform vec3 uLx, uLy;
uniform vec4 uTT; uniform vec4 uSuong; uniform vec2 uSuongXa; uniform float uGiay; uniform int uSoDen; uniform vec4 uDen[24]; uniform int uSoXe; uniform vec4 uXe[24];   // mỗi đèn: (vị trí, cos ngoài), (hướng, cos trong), (màu*cường độ)
const vec3 SANG=vec3(.3,.6,.1); const float PI=3.14159265,BU_MUC=.86,BU_MANH=.85;      // mức sáng tối thiểu (so với chỗ nắng), phần được bù
struct Vl { vec3 mau; float nham, kim, phu, px, che; vec3 sang; };
vec3 troi(float z, float hang){ return textureLod(uLUT,vec2((z*.5+.5)*${((LUT_W - 1) / LUT_W).toFixed(6)}+${(.5 / LUT_W).toFixed(6)},(hang+.5)/${LUT_H}.),0.).rgb; }     // Lod tường minh: hàm này nằm trong nhánh rẽ, bộ dịch của Direct3D không phải tính đạo hàm
// nhân vật phản chiếu cảnh thật quanh nó; vật tĩnh dùng dải màu trời là đủ
vec3 moiTruong(vec3 R, float r){ if(uCoMT<.5||vTinh>.5) return troi(R.z,r*7.); return pow(textureLod(uMT,R,max(0.,log2(170.*r*r+.5))).rgb,vec3(2.2)); }
// Đèn mảng như trong phòng chụp, chỉ soi lên nhân vật, xe, đồ vật: kim loại và sơn bóng có vệt sáng lớn để phản chiếu, không chỉ có trời xanh.
float mangDen(vec3 R, vec3 d, vec2 co, float r){ vec3 u=normalize(cross(vec3(0.,0.,1.),d)),v=cross(d,u); float z=dot(R,d); vec2 q=abs(vec2(dot(R,u),dot(R,v))/max(z,.05))-co; float m=.05+r*1.3; return z>0.?smoothstep(m,-m,max(q.x,q.y)):0.; }
vec3 phongChup(vec3 R, float r){ vec2 n=normalize(uNang.xy+1e-4),t=vec2(-n.y,n.x); float yeu=1./(1.+3.*r);
  return (vec3(1.,.95,.86)*2.6*mangDen(R,normalize(vec3(n*.75+t*.5,.62)),vec2(.42,.26),r)+vec3(.86,.93,1.)*1.1*mangDen(R,normalize(vec3(n*.45-t*.9,.40)),vec2(.30,.50),r)+vec3(1.,.90,.74)*2.2*mangDen(R,normalize(vec3(-n,.55)),vec2(.95,.12),r))*yeu; }
// lọc rộng ít nhất bằng một điểm ảnh trên màn hình (a, b: bước sang điểm ảnh bên cạnh, tính theo bản đồ bóng) để mép bóng không răng cưa, không bò khi máy chạy
float pcf(sampler2DShadow s, vec3 p, vec2 a, vec2 b){ const float e=1.1/BONG_; a*=.45; b*=.45;
  vec2 u=a,v=b; if(length(u)<e) u=vec2(e,0.); if(length(v)<e) v=vec2(0.,e); if(abs(u.x*v.y-u.y*v.x)<e*e*.5){ vec2 d=length(u)>length(v)?u:v; u=d; v=vec2(-d.y,d.x)*e/length(d); }
  float t=0.; t+=textureLod(s,p+vec3(u*.92+v*.38,0.),0.); t+=textureLod(s,p+vec3(v*.92-u*.38,0.),0.); t+=textureLod(s,p-vec3(u*.92+v*.38,0.),0.); t+=textureLod(s,p-vec3(v*.92-u*.38,0.),0.);
  t+=textureLod(s,p+vec3(u*.36-v*.24,0.),0.); t+=textureLod(s,p+vec3(v*.36+u*.24,0.),0.); t+=textureLod(s,p-vec3(u*.36-v*.24,0.),0.); t+=textureLod(s,p-vec3(v*.36+u*.24,0.),0.); return t*.125; }
#ifdef NHE
float bongDo(vec3 W, vec3 N, float ndl){ for(int i=0;i<3;i++){ vec4 v=uBv[i]; float tx=2.*v.w/BONG_; vec3 q=W+N*(tx*(1.5+2.*(1.-ndl)))-v.xyz; vec2 k=vec2(dot(q,uLx),dot(q,uLy))/v.w,m=abs(k);
    if(max(m.x,m.y)<.994){ vec3 p=vec3(k*.5+.5,(uBz[i].x-dot(q,uNang))/uBz[i].y); return i==0?textureLod(uB0,p,0.):i==1?textureLod(uB1,p,0.):textureLod(uB2,p,0.); } } return 1.; }
#else
float bongDo(vec3 W, vec3 N, float ndl){ vec3 dx=dFdx(vD),dy=dFdy(vD); float gh=length(W-uMat)*.012; dx*=min(1.,gh/max(length(dx),1e-6)); dy*=min(1.,gh/max(length(dy),1e-6)); float rl=max(length(dx),length(dy))*(.6*sqrt(1.-ndl*ndl)+.5);     // .5: chỗ hai mặt cắt nhau, điểm tô có thể nằm dưới mặt kia tới nửa điểm ảnh
  for(int i=0;i<3;i++){ vec4 v=uBv[i]; float tx=2.*v.w/BONG_; vec3 q=W+N*(tx*(1.2+1.6*(1.-ndl))+rl)-v.xyz;
    vec3 p=vec3(dot(q,uLx)/v.w,dot(q,uLy)/v.w,(uBz[i].x-dot(q,uNang))/uBz[i].y)*vec3(.5,.5,1.)+vec3(.5,.5,0.);
    vec2 m=abs(p.xy-.5),a=vec2(dot(dx,uLx),dot(dx,uLy))*.5/v.w,b=vec2(dot(dy,uLx),dot(dy,uLy))*.5/v.w;
    if(max(m.x,m.y)<.497){
      if(i==0) return pcf(uB0,p,a,b); if(i==1) return pcf(uB1,p,a,b);
      return mix(1.,pcf(uB2,p,a,b),clamp((.5-max(m.x,m.y))*12.,0.,1.)); } }
  return 1.; }
#endif
float ggx(float nh, float nl, float nv, float a){ a=max(a*a,1e-4); float d=nh*nh*(a-1.)+1.;
  float g=nl*sqrt(nv*nv*(1.-a)+a)+nv*sqrt(nl*nl*(1.-a)+a); return a/(PI*d*d)*.5/max(g,1e-4); }
vec3 maHoa(vec3 c){ c=clamp(c,0.,1.); return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); }
vec4 raMau(vec3 c, vec3 nen){       // alpha = phần ánh sáng nền, để bước đổ tối khe chỉ tác động phần đó
  float d=length(vW-uMat);
  if(uSuong.w>0.){ float f=clamp((d-uSuongXa.x)/max(uSuongXa.y-uSuongXa.x,.01),0.,1.)*uSuong.w; c=mix(c,uSuong.rgb,f); nen*=1.-f; }
  float l=dot(c,vec3(.3,.6,.1)); return vec4(maHoa(c),clamp(dot(nen,vec3(.3,.6,.1))/max(l,1e-3),0.,1.)); }
// hộp gầm xe che bớt ánh trời: mỗi xe (tâm đáy, nửa rộng), (trục ngang, nửa dài), (trục dọc, 0)
float gamXe(vec3 W, vec3 N){ float o=0.; if(N.z<.5) return 1.;
  for(int i=0;i<uSoXe;i++){ vec4 a=uXe[i*3],b=uXe[i*3+1],c=uXe[i*3+2]; vec3 p=W-a.xyz; float h=-dot(p,cross(b.xyz,c.xyz)); if(h<-.05||h>4.) continue;
    vec2 q=abs(vec2(dot(p,b.xyz),dot(p,c.xyz)))-vec2(a.w,b.w); float t=length(max(q,0.))-min(max(-max(q.x,q.y),0.),.5); o=max(o,.86*exp(-1.5*max(t+.3,0.))*exp(-.45*max(h,0.))); }
  return 1.-o; }
// Ánh sáng bù cho nhân vật: đứng trong bóng nhà thì mặt vẫn đọc rõ. Chỉ bù phần thiếu so với mức sáng chung của cảnh (nắng + trời), nên chỗ đang nắng giữ nguyên,
// bóng vẫn còn nhưng nông hơn, cảnh đêm tự có mức thấp. Bù mạnh ở mặt quay về máy, tắt dần trong hốc (miệng, gầm xe). co: ánh sáng đã có trên mặt này.
vec3 bu(Vl m, vec3 N, vec3 V, vec3 co){
#ifdef KHONG_BU
  return vec3(0.);
#endif
  if(vTinh>.5) return vec3(0.); const vec3 Y=vec3(.3,.6,.1); float nang=dot(uNangMau,Y);
  float muc=BU_MUC*(nang*.6/PI+dot(troi(0.,8.),Y)),thieu=max(muc-dot(co,Y)/max(dot(m.mau,Y),.02),0.);
  return m.mau*(1.-m.kim)*mix(vec3(1.),uNangMau/max(nang,1e-3),.5)*thieu*BU_MANH*(.45+.55*max(dot(N,V),0.))*smoothstep(.1,.7,m.che); }
uniform sampler3D uKV; uniform vec4 uKVg; uniform vec3 uKVz, uTroiE, uDoi;     // (góc x, góc y, 1/cạnh, bật), (z đáy, 1/cao, cạnh), trời trung bình, ánh dội từ vật che
// phần trời thấy được tại điểm này, dạng cầu hài bậc 1: (tổng, xyz)
vec4 troiThay(vec3 N){ const vec4 mo=vec4(6.28319,0.,0.,3.14159); if(uKVg.w<.5) return mo; vec3 p=vW+N*1.5,q=vec3((p.xy-uKVg.xy)*uKVg.z,(p.z-uKVz.x)*uKVz.y); vec2 e=abs(q.xy-.5); float k=clamp((.5-max(e.x,e.y))*14.,0.,1.);
  if(k<=0.) return mo; vec4 t=textureLod(uKV,q,0.); return mix(mo,vec4(t.a*6.28319,(t.rgb*2.-1.)*3.14159),k*clamp((1.6-q.z)*2.,0.,1.)); }
#ifdef NHE
// vẽ bằng bộ xử lý: nắng, bóng, ánh trời, một phản chiếu; bỏ bóng gầm mềm, lớp sơn thứ hai
vec4 chieu(Vl m, vec3 N, vec3 V){
  vec3 L=uNang; float nl=max(dot(N,L),0.),nv=max(dot(N,V),0.),s=nl*bongDo(vB,N,nl),r=m.nham; vec3 kt=m.mau*(1.-m.kim),R=reflect(-V,N),F0=mix(vec3(.08*m.px),m.mau,m.kim);
  float f1=1.-nv,f=f1*f1; f*=f*f1; vec3 F=F0+(max(vec3(1.-r),F0)-F0)*f; float che=vTinh<.5?m.che:1.;
  float mo=1.; if(uKVg.w>.5){ vec3 p=vW+N*1.5,q=vec3((p.xy-uKVg.xy)*uKVg.z,(p.z-uKVz.x)*uKVz.y); vec4 k=textureLod(uKV,q,0.); mo=clamp((k.a*1.5708+dot(k.rgb*2.-1.,N)*1.5708)/PI/max((1.+N.z)*.5,.2),0.,1.); vec2 e=abs(q.xy-.5); mo=mix(1.,mix(.4,1.,mo),clamp((.5-max(e.x,e.y))*14.,0.,1.)*clamp((1.6-q.z)*2.,0.,1.)); }
  vec3 mt=troi(R.z,(m.phu>0.?.06:r)*7.); if(vTinh<.5) mt=mix(mt,vec3(dot(mt,SANG)),.6*max(m.kim,m.phu));     // kim loại, sơn bóng bớt ám xanh trời
  vec3 nen=(kt*troi(N.z,8.)*che+(F+(.04+.6*f)*m.phu)*mt*mix(.4,1.,che)*(vTinh>.5?.5:1.))*mo;
  float g=max(dot(R,L),0.),e=2./max(r*r*r*r,.002); vec3 tt=(kt/PI+F0*min(e*.1,6.)*exp2((g-1.)*e*.7))*uNangMau*s;
  if(vTinh<.5){ vec2 n=normalize(uNang.xy+1e-4),v=normalize(V.xy+1e-4); float lo=smoothstep(.45,.85,che);     // bản rút gọn của phongChup và đèn viền
    if(m.kim+m.phu>.05){ float ro=m.phu>0.?.06:r; nen+=(F+(.04+.6*f)*m.phu)*vec3(1.,.95,.86)*2.6*smoothstep(.90-.5*ro,.96-.1*ro,dot(R,vec3(n.x*.62-n.y*.41,n.y*.62+n.x*.41,.67)))/(1.+3.*ro)*dot(uTroiE,vec3(.1))*lo; }
    tt+=(kt*.55+(F0+.04*m.phu)*2.2)*f1*f1*max(.5*N.z-dot(N.xy,v)*.87,0.)*lo*vec3(1.,.93,.80)*dot(uNangMau+uTroiE,vec3(.16)); }
  nen+=bu(m,N,V,nen+tt);
  return raMau(nen+tt+m.sang,nen); }
#else
vec4 chieu(Vl m, vec3 N, vec3 V){
  vec3 L=uNang,H=normalize(L+V); float nl=dot(N,L),nv=max(dot(N,V),1e-3),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
  float b=nl>0.?bongDo(vB,N,nl):0.; nl=max(nl,0.); float s=nl*b;
  vec4 tv=troiThay(N); vec3 am0=troi(N.z,8.); am0=mix(am0,dot(am0,vec3(.3,.6,.1))*vec3(.94,1.,1.12),smoothstep(60.,160.,vW.z-uMat.z)*smoothstep(.35,-.25,N.z));     // mây ở cao: bụng xanh nhạt chứ không ngả vàng theo đất
  float mo=(1.+N.z)*.5,thay=min(mo,max(tv.x*.25+dot(tv.yzw,N)*.5,0.)/PI),tren=(tv.x*.25+tv.w*.5)/PI;
  vec3 am=max(am0-(uTroiE-uDoi)*(mo-thay)-max(am0-uTroiE*mo,0.)*(1.-tren)*.55,am0*.12);
  vec3 kt=m.mau*(1.-m.kim),nen=kt*am,tt=kt*uNangMau/PI*s;
  vec3 F0=mix(vec3(.08*m.px),m.mau,m.kim); float r=m.nham;
  // cạnh bo nhỏ, ống crôm mảnh: pháp tuyến đổi nhanh trong một điểm ảnh thì làm nhám thêm đúng bấy nhiêu, vệt sáng mịn chứ không lấm tấm, nhấp nháy
  float gat=vTinh>.5?0.:min(.5*(dot(dFdx(N),dFdx(N))+dot(dFdy(N),dFdy(N))),.18),rp=sqrt(sqrt(1.3e-5+gat)),ap=sqrt(4.84e-4+gat); r=min(sqrt(sqrt(r*r*r*r+gat)),1.); float a=max(r*r,.02);
  vec3 R=reflect(-V,N);
  vec4 q=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a4=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; vec2 ab=vec2(-1.04,1.04)*a4+q.zw;
  bool nv_=vTinh<.5; float che_=nv_?1.:(clamp((tv.x*.25+dot(tv.yzw,R)*.75)/(PI*(.5+.75*max(R.z,0.))),0.,1.)),che=nv_?m.che:1.,duoi=nv_&&uCoMT>.5?smoothstep(mix(.1,-.12,m.kim),mix(.7,.5,m.kim),che):m.kim>.5?1.:mix(.4,1.,b);
  if(nv_&&uCoMT>.5) { vec3 e=pow(textureLod(uMT,N,5.6).rgb,vec3(2.2)),a=mix(am,mix(e,am*min(dot(e,SANG)/max(dot(am,SANG),1e-4),4.),.88),.5);     // nhà cửa quanh đó chỉ góp độ sáng tối, màu thì theo trời và đất: da, vải trắng không ám xanh cửa hiệu
    nen=kt*mix(dot(a,vec3(.3,.6,.1))*vec3(1.1,1.,.8),a,smoothstep(0.,.5,che)); }      // trong hốc chỉ thấy đất và chân trời, không thấy đỉnh trời xanh
  // phần trời thấy được đã nướng ở đỉnh; ánh sáng dội trong hốc ngả theo màu vật (miệng đỏ sẫm chứ không xám xanh)
  if(nv_) nen*=max(vec3(che),((che*(2.04*m.mau-.33)+(-4.8*m.mau+.64))*che+(2.76*m.mau+.69))*che);
  // lòng chảo kim loại (mâm bánh) soi chính nó nên đậm màu thêm
  vec3 soi=mix(vec3(1.),m.mau/max(max(m.mau.r,max(m.mau.g,m.mau.b)),.01),m.kim*(1.-che));
  // phản chiếu trên vật sáng màu hay nhám chỉ giữ sáng tối, không mang màu nhà cửa; kính tối và kim loại còn thấy cảnh, chỉ bớt ám
  float nhat=nv_?mix(.35+.55*max(smoothstep(.02,.35,dot(kt,SANG)),smoothstep(.1,.3,r)),.86,m.kim):0.,den=nv_?smoothstep(.15,.75,che)*dot(uTroiE,vec3(.1)):0.;
  vec3 xam=mix(vec3(1.),uNangMau/max(dot(uNangMau,SANG),1e-3),.5*(1.-m.kim));     // xám theo nắng: hoàng hôn vẫn ấm, tóc nâu không bạc đi
  vec3 mt=moiTruong(R,nv_?max(r,.26*m.kim):r); if(!nv_&&m.kim>.3) mt=mix(mt,vec3(dot(mt,SANG)),.6)+phongChup(R,r)*dot(uTroiE,vec3(.1)); if(nv_) mt=mix(mt,dot(mt,SANG)*xam,nhat)+phongChup(R,r)*den;
  nen+=(F0*ab.x+ab.y*min(1.,m.px*4.))*mix(uDoi,mt,che_)*soi*duoi;
  tt+=(F0+(1.-F0)*pow(1.-vh,5.))*ggx(nh,nl,nv,a)*uNangMau*s;
  for(int i=0;i<uSoDen;i++){ vec4 p=uDen[i*3],h=uDen[i*3+1]; vec3 l=p.xyz-vW; float d2=max(dot(l,l),.04); l/=sqrt(d2);
    tt+=kt*uDen[i*3+2].rgb*smoothstep(p.w,h.w,dot(-l,h.xyz))*max(dot(N,l),0.)/(d2*PI);
    if(!nv_&&uTT.x>0.&&m.phu>.1){ vec3 g=normalize(l+V); float c=max(dot(N,g),0.); tt+=uDen[i*3+2].rgb*m.phu*.05*min(ggx(c,max(dot(N,l),0.),nv,.10),6.)*max(dot(N,l),0.)/max(d2*.12,1.); } }     // đèn loang trên đường ướt
  if(m.phu>0.){ vec3 mp=moiTruong(R,rp); if(!nv_) mp=mix(mp,vec3(dot(mp,SANG)),.5)+1.2*phongChup(R,rp)*dot(uTroiE,vec3(.1))*(1.-uTT.x); if(nv_) mp=mix(mp,dot(mp,SANG)*xam,max(nhat,.6))+1.5*phongChup(R,rp)*den; float f=min((.04+.96*pow(1.-nv,5.))*m.phu,.85); nen=nen*(1.-f)+f*mix(uDoi,mp,che_)*duoi; tt=tt*(1.-f)+(.04+.96*pow(1.-vh,5.))*m.phu*ggx(nh,nl,nv,ap)*uNangMau*s; }
  if(nv_){ vec3 sl=normalize(vec3(-V.xy,.55*length(V.xy)+.2)); tt+=(kt*.55+(F0+.04*m.phu)*2.2)*pow(1.-nv,2.5)*max(dot(N,sl),0.)*smoothstep(.45,.85,che)*smoothstep(-.12,.06,dot(N,V))*vec3(1.,.93,.80)*dot(uNangMau+uTroiE,vec3(.16)); }     // đèn viền phía sau: tách nhân vật khỏi nền; không lọt vào nếp gấp (nách, cổ áo), ở đó nó thành chấm trắng li ti
  if(!nv_) nen*=gamXe(vW,N);
  nen+=bu(m,N,V,nen+tt);
  return raMau(nen+tt+m.sang,nen); }
#endif
Vl docVl(){ int i=int(vM); vec4 a=texelFetch(uVL,ivec2(0,i),0),b=texelFetch(uVL,ivec2(1,i),0),c=texelFetch(uVL,ivec2(2,i),0);
  Vl m; int co=int(b.w); m.mau=(co&1)!=0?vC.rgb:a.rgb; m.mau=vT.w<0.?mix(vT.rgb,m.mau,vC.a):m.mau*vT.rgb;
  m.nham=a.w; m.kim=b.x; m.phu=b.y; m.px=b.z; m.che=(co&16)!=0?.5:vC.a; m.sang=((co&4)!=0?m.mau*c.w*((co&16)!=0?vC.a:1.):c.rgb)*((co&8)!=0?vT.w:1.); return m; }
// thời tiết: uTT = (độ ướt, độ phủ tuyết, giây, 0); chỉ cảnh tĩnh, mặt ngửa lên trời
float bamTT(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vanTT(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(bamTT(i),bamTT(i+vec2(1.,0.)),f.x),mix(bamTT(i+vec2(0.,1.)),bamTT(i+vec2(1.,1.)),f.x),f.y); }
void thoiTiet(inout Vl m, inout vec3 N){ float d=length(vW-uMat);
  if(uTT.y>0.&&N.z>.3){ float n=vanTT(vW.xy*1.7)*.35+vanTT(vW.xy*.37)*.65,k=smoothstep(.3,.75,N.z)*smoothstep(.98-uTT.y*.5,1.12-uTT.y*.42,n+.28*uTT.y); m.mau=mix(m.mau,vec3(.62,.68,.78),k*.85); m.nham=mix(m.nham,.7,k); }
  if(uTT.x>0.&&N.z>.6){ float la=smoothstep(.03,.12,m.mau.g-.5*(m.mau.r+m.mau.b)),w=uTT.x*smoothstep(.6,.95,N.z),nen=w*(1.-la);     // cỏ lá chỉ sẫm đi, mặt cứng thì bóng
    float v=smoothstep(.50,.64,vanTT(vW.xy*.21)*.65+vanTT(vW.xy*.83)*.35)*nen*smoothstep(.97,.995,N.z);     // vũng nước nông
    m.mau*=1.-.14*w-.20*nen-.14*v; m.nham=mix(m.nham,mix(.36,.08,v),nen); m.phu=max(m.phu,nen*mix(1.1,4.5,v));
    if(d<26.&&v>.02){ vec2 g=vec2(0.); for(int j=0;j<2;j++){ vec2 q=vW.xy*(1.9+float(j)*.8)+float(j)*7.3,c=floor(q); float h=bamTT(c),t=uTT.z*1.5+h*9.; vec2 r=fract(q)-.5-(vec2(bamTT(c+floor(t)+3.1),bamTT(c-floor(t)+8.7))-.5)*.5; float l=length(r),a=fract(t); g+=r/max(l,1e-3)*sin((l-a*.45)*42.)*smoothstep(.14,0.,abs(l-a*.45))*(1.-a); }
      N=normalize(N+vec3(g*.16*v*smoothstep(26.,10.,d),0.)); } } }
vec3 phapTuyen(vec3 V){ vec3 N=normalize(vN),g=cross(dFdx(vW),dFdy(vW)); if(vTinh>.5){ float d=dot(N,V); if(abs(N.z)>.5){ vec3 T=N.z>0.?N:-N; float k=smoothstep(.05,.45,-dot(T,V)); return normalize(mix(T,-T,k)+V*1.4*k*(1.-k)); } return (abs(d)>.15?d>0.:abs(N.z)>.5?N.z>0.:gl_FrontFacing)?N:-N; }    // cảnh tĩnh: đạo hàm ở viền tam giác sai làm sống đồi lấm tấm chấm đen
  g*=dot(g,V)<0.?-1.:1.; return dot(N,g)<0.?-N:N; }
`;
function maFS(loai) {
  const vao = `centroid in vec3 vW, vN; in vec3 vL, vD; centroid in vec4 vC; flat in vec4 vT; flat in uint vM; flat in float vTinh; out vec4 ra;
#ifdef GIO
centroid in vec3 vB;
#else
#define vB vW
#endif
#ifdef UV
in vec2 vU;
#endif
#ifdef LONG
in vec2 vH; in vec3 vT3; uniform sampler3D uLong;
#endif
#ifdef ANH
uniform sampler2D uAnh;
#endif
#ifdef BIEN
in vec2 vS;
#endif
`;
  let than = '', ket = 'ra=chieu(m,N,V);';
  if (loai === 'anh') than = 'vec4 t=texture(uAnh,vU); if(t.a<.5||(!gl_FrontFacing&&(int(texelFetch(uVL,ivec2(1,int(vM)),0).w)&32)!=0)) discard; m.mau=t.rgb*texelFetch(uVL,ivec2(0,int(vM)),0).rgb*(vT.w<0.?vec3(1.):vT.rgb); m.sang*=t.rgb;';
  else if (loai === 'nuoc') than = `if(N.z>.75){ vec2 p=vW.xy; float t=uGiay;     // chỉ mặt nước nằm ngang mới gợn
      vec2 g=vec2(cos(p.x*2.1+p.y*.8+t*1.7)*.5+cos(p.x*4.7-p.y*3.1+t*2.6)*.3,cos(p.y*2.4-p.x*.6+t*1.4)*.5+cos(p.y*5.3+p.x*2.2-t*2.1)*.3);
      float xa=1./(1.+length(vW-uMat)*.03); N=normalize(N+vec3(g*.045*xa,0.));
      float k=sin(p.x*1.3+sin(p.y*.9+t*.8)*1.4+t*.6)*sin(p.y*1.1+sin(p.x*.7-t*.5)*1.6-t*.4);
      m.mau=mix(m.mau,min(m.mau*1.25+.05,vec3(1.)),smoothstep(.72,.76,k)*.4*xa); m.mau*=.86; }`;
  // biển: gợn, vân nắng ở chỗ nông, bọt mép nước dâng rút, vài lượn bọt chạy vào bờ, đốm nắng lấp lánh
  else if (loai === 'bien') than = `{ vec2 p=vW.xy; float t=uGiay,d=vS.x+vS.y,xa=length(vW-uMat),g1=1./(1.+xa*.03); m.che=1.; m.phu=0.; m.px*=.55; m.mau*=.80;
      vec2 g=vec2(cos(p.x*1.9+p.y*.8+t*1.6)*.5+cos(p.x*4.3-p.y*2.9+t*2.4)*.3,cos(p.y*2.2-p.x*.6+t*1.3)*.5+cos(p.y*4.9+p.x*2.-t*2.)*.3); N=normalize(vec3(g*.05*g1,1.));
      float n1=vanTT(p*.42+vec2(t*.05,0.)),n2=vanTT(p*1.7-vec2(0.,t*.12));
      float v=abs(sin(p.x*1.5+sin(p.y*1.2+t*.9)*1.3+t*.5)+sin(p.y*1.7+sin(p.x*1.1-t*.7)*1.3-t*.4));      // lưới nắng dưới đáy
      m.mau=mix(m.mau,min(m.mau*1.18+.05,vec3(1.)),smoothstep(.34,.14,v)*.55*smoothstep(1.6,.25,d)*smoothstep(.04,.2,d)*smoothstep(70.,20.,xa));
      float k=sin(p.x*.55+sin(p.y*.4+t*.5)*1.4+t*.4)*sin(p.y*.5+sin(p.x*.3-t*.3)*1.6-t*.3); m.mau=mix(m.mau,min(m.mau*1.16+.03,vec3(1.)),smoothstep(.66,.72,k)*.45*smoothstep(.6,1.6,d)*smoothstep(260.,60.,xa));
      float e=max(fwidth(d),.004),lo2=smoothstep(.50,.62,n2*.6+vanTT(p*4.1)*.4),b=smoothstep(e,-e,d-(.012+.045*n1)); b=max(b*(1.-lo2*smoothstep(.008,.03,d)),.38*smoothstep(e,-e,d-(.045+.07*n1))*(1.-.6*lo2));      // mép bọt có lỗ thủng, ngoài rìa còn màng bọt mỏng
      float q=d*2.7+t*.17+n1*.8,c=fract(q),eq=max(fwidth(q),.01),o=smoothstep(.72,.93,c)*smoothstep(1.,1.-max(eq,.03),c)*smoothstep(.95,.45,d)*smoothstep(.03,.12,d)*smoothstep(.34,.42,vanTT(p*.55+floor(q)*7.)); o*=1.-.75*lo2;
      float bo=clamp(max(b,o*.9)*smoothstep(.9,.2,eq),0.,1.); m.mau=mix(m.mau,vec3(.93,.98,1.),bo); m.nham=mix(m.nham,.8,bo); N=normalize(mix(N,vec3(0.,0.,1.),bo));
      float lo=max(0.,floor(log2(xa/9.))),cs=.5*exp2(lo); vec2 u=p/cs,ci=floor(u),f=fract(u)-.5; float h=bamTT(ci+lo*17.),ph=t*(.7+h)+h*20.,h2=bamTT(ci+floor(ph)*3.1);      // mỗi ô một đốm, ô to dần theo quãng xa để không rung hình
      vec2 lt=(vec2(bamTT(ci+5.3+floor(ph)),bamTT(ci+9.7-floor(ph)))-.5)*.5; f-=lt; float r=abs(f.x*f.y)*190.+dot(f,f)*30.,nang=pow(max(dot(normalize(vec3(reflect(-V,vec3(0.,0.,1.)).xy*1.6,1.)),normalize(vec3(uNang.xy*1.6,1.))),0.),3.);
      m.sang+=vec3(1.,.97,.86)*smoothstep(1.,.25,r)*sin(3.1416*fract(ph))*step(.80-.26*nang,h2)*(.9+1.6*nang)*(1.-bo)*smoothstep(.15,.5,d)*min(1.,uNangMau.g)*smoothstep(900.,250.,xa); }`;
  // trong suốt: phía sau nhân màu nhuộm (gần đúng bằng alpha), cộng phản chiếu Fresnel
  else if (loai === 'kinh') ket = `float nv=max(dot(N,V),1e-3),f=min(1.,.08+.96*pow(1.-nv,5.)),nl=max(dot(N,uNang),0.); vec3 H=normalize(uNang+V);
      vec3 s=f*troi(reflect(-V,N).z,.1)+(.04+.96*pow(1.-max(dot(V,H),0.),5.))*ggx(max(dot(N,H),0.),nl,nv,.03)*uNangMau*nl;
      float a=1.-(1.-f)*dot(m.mau,vec3(.3,.6,.1)); ra=vec4(maHoa(s),a);`;
  // mắt: màu tròng, vành, con ngươi đã nằm trong màu đỉnh; thêm đốm sáng nhỏ theo hướng nhìn để ngược nắng mắt vẫn có hồn
  else if (loai === 'mat') than = `m.phu=1.; vec3 pr=normalize(cross(V,vec3(0.,0.,1.))),tr=cross(pr,V); m.sang+=vec3(.85)*smoothstep(.9935,.9955,dot(N,normalize(V-pr*.34+tr*.40)));`;
  else if (loai === 'long') {
    than = `float h=vH.x; const vec3 ch=vec3(0.,.912,-.410); vec4 t=texture(uLong,(vL-ch*dot(vL,ch)*.62)/${(O_LONG * O_SOI).toFixed(4)});   // sợi dẹt theo chiều chải để các lớp nối liền nhau
       float bk=mix(.62,.05,h*h*.4+h*.6),w=max(fwidth(t.r),.02); float a=clamp((bk-t.r)/w+.5,0.,1.)*step(h,.55+t.b*.6);
      if(a<.08) discard; m.mau=clamp(m.mau*(1.+(t.g-.5)*.32*vH.y),0.,1.)*mix(1.-.72*vH.y,1.+.24*vH.y,smoothstep(.05,.8,h)); m.mau=mix(m.mau,m.mau*m.mau/max(max(m.mau.r,max(m.mau.g,m.mau.b)),.02),.45*vH.y*(1.-.5*h));
      N=normalize(N+vT3*.30*h+(t.gba-.5)*1.*vH.y); m.nham=.55; m.kim=0.; m.px=.4; m.phu=0.; m.sang=vec3(0.);`;
    ket = 'ra=chieu(m,N,V); ra.a=a;';
  }
  return DAU + '//DEFS\n' + vao + FS_ANH_SANG + `
void main(){ vec3 V=normalize(uMat-vW),N=phapTuyen(V); Vl m=docVl();
${than}
${loai === 'nen' ? 'if(vTinh>.5&&uTT.x+uTT.y>0.) thoiTiet(m,N);' : ''}
${ket} }`;
}
const VS_PHU = DAU + 'out vec2 vU; void main(){ vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.); vU=p*.5+.5; gl_Position=vec4(p,UZ,1.); }';
const FS_TROI = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uLUT; uniform vec3 uR,uT,uS; uniform vec4 uPhang;
vec3 maHoa(vec3 c){ c=clamp(c,0.,1.); return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); }
void main(){ if(uPhang.a>0.){ ra=vec4(uPhang.rgb,0.); return; } vec2 p=vU*2.-1.; float z=normalize(uR*p.x+uT*p.y-uS).z; vec3 c=texture(uLUT,vec2((z*.5+.5)*${((LUT_W - 1) / LUT_W).toFixed(6)}+${(.5 / LUT_W).toFixed(6)},${((9 + .5) / LUT_H).toFixed(4)})).rgb;
  float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); ra=vec4(maHoa(c)+(n-.5)/255.,0.); }`;
// Tối khe (AO) nửa độ phân giải, bán kính theo mét
const FS_AO = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uSau; uniform vec4 uCh; uniform vec2 uCo;   // uCh: tan ngang, tan dọc, A, B
float zz(ivec2 i){ float d=texelFetch(uSau,clamp(i,ivec2(0),ivec2(uCo)-1),0).r*2.-1.; return uCh.w/(d+uCh.z); }
vec3 vt(ivec2 i,float z){ vec2 p=(vec2(i)+.5)/uCo*2.-1.; return vec3(p*uCh.xy*z,-z); }
void main(){ ivec2 i=ivec2(gl_FragCoord.xy)*2; float z=zz(i); if(z>180.){ ra=vec4(1.,1.,0.,1.); return; }
  vec3 P=vt(i,z),a=vt(i+ivec2(1,0),zz(i+ivec2(1,0)))-P,b=P-vt(i-ivec2(1,0),zz(i-ivec2(1,0))),c=vt(i+ivec2(0,1),zz(i+ivec2(0,1)))-P,d=P-vt(i-ivec2(0,1),zz(i-ivec2(0,1)));
  vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(d.z)?c:d));
  float R=.55+z*.012,rp=min(R/(z*uCh.y)*uCo.y*.5,uCo.y*.11); if(rp<2.){ ra=vec4(1.,min(z/200.,1.),0.,1.); return; }
  ivec2 g=ivec2(gl_FragCoord.xy)&3; float ph=float((g.x*5+g.y*7+(g.x^g.y)*3)&15)/16.,s=0.;
  for(int k=0;k<10;k++){ float t=(float(k)+ph+.3)/10.6,q=6.2832*(t*3.+ph); ivec2 j=i+ivec2(vec2(cos(q),sin(q))*t*rp);
    vec3 v=vt(j,zz(j))-P; float vv=dot(v,v),vn=dot(v,n); float f=max(R*R-vv,0.)/(R*R); s+=f*f*max((vn-.012*z*.12-.01)/(sqrt(vv)+.02),0.); }
  ra=vec4(clamp(1.-s*.34,0.,1.),min(z/200.,1.),0.,1.); }`;
const FS_AO_MO = DAU + `out vec4 ra; uniform sampler2D uAO; void main(){ ivec2 i=ivec2(gl_FragCoord.xy),m=textureSize(uAO,0)-1; vec2 c=texelFetch(uAO,i,0).rg; float s=0.,w=0.;
  for(int y=-2;y<2;y++) for(int x=-2;x<2;x++){ vec2 t=texelFetch(uAO,clamp(i+ivec2(x,y),ivec2(0),m),0).rg; float k=max(0.,1.-abs(t.g-c.g)*200./(1.+c.g*40.))+.001; s+=t.r*k; w+=k; } ra=vec4(s/w,c.g,0.,1.); }`;
const FS_GHEP = DAU + `in vec2 vU; out vec4 ra; uniform sampler2D uMau,uAO; uniform float uCoAO;
void main(){ vec4 c=texelFetch(uMau,ivec2(gl_FragCoord.xy),0); float a=mix(1.,texture(uAO,vU).r,uCoAO); ra=vec4(c.rgb*pow(max(1.-c.a*(1.-a),0.),1./2.2),1.); }`;

// Hiệu ứng chuyển cảnh: cùng công thức với ghep_hinh() trong nguon/chuyen_canh.py, ở đó giải nghĩa từng số. Sửa một bên phải sửa bên kia.
const FS_HIEU = DAU + `out vec4 ra; uniform sampler2D uMau,uAO; uniform int uKieu; uniform float uV[7]; uniform vec3 uM[3]; uniform vec2 uCo;   // uMau: hình mới, uAO: hình cũ
const float SON[8]=float[8](.10,.02,.15,.06,.12,.0,.08,.17); const float SAO=.52;
float bc(float r,float x){ float t=clamp((x+r)/(2.*r),0.,1.); return t*t*(3.-2.*t); }
int guong(int i,int n){ i=((i%(2*n))+2*n)%(2*n); return i<n?i:2*n-1-i; }
vec4 lop(vec2 f){ float asp=uCo.x/uCo.y,r=.5/uCo.y; vec2 P=vec2((f.x/uCo.x-.5)*asp,f.y/uCo.y-.5); vec3 t;
  if(uKieu==4){ P-=vec2((uV[0]-.5)*asp,uV[1]-.5); float D=length(P);
    if(uV[5]>.5){ float g=atan(P.x,P.y)+uV[6],k=1.2566370614; g=abs(fract(g/k+.5)-.5)*k; vec2 q=SAO*vec2(sin(k*.5),cos(k*.5)); D*=(sin(g)*(1.-q.y)+cos(g)*q.x)/q.x; }
    for(int i=0;i<3;i++) t[i]=uV[2+i]>0.?bc(r,D-uV[2+i]):1.;
    return vec4(1.-t.x,t.x*(1.-t.y),t.y*(1.-t.z),t.z); }
  vec2 d=vec2(uV[0],uV[1]); float L=abs(d.x)*asp+abs(d.y),s=dot(P,d)/L+.5,q=-P.x*d.y+P.y*d.x; r/=L;
  for(int i=0;i<3;i++){ float n=0.; if(uV[6]>.5){ float o=q*6.+float(i)*.37+20.,c=floor(o),e=2.*(o-c)-1.; n=SON[(int(c)+i*3)%8]+.06*sqrt(max(0.,1.-e*e)); } t[i]=bc(r,uV[2+i]+n-s); }
  if(uV[5]>.5) return vec4((1.-t.x)*(1.-t.y)*(1.-t.z),t.x*(1.-t.y)*(1.-t.z),t.y*(1.-t.z),t.z);
  t=1.-t; return vec4((1.-t.x)*(1.-t.y)*(1.-t.z),t.x*(1.-t.y)*(1.-t.z),t.y*(1.-t.z),t.z); }
void main(){ ivec2 i=ivec2(gl_FragCoord.xy); vec3 M=texelFetch(uMau,i,0).rgb,c;
  if(uKieu==0) c=mix(M,uM[0],uV[0]);
  else if(uKieu==1) c=mix(texture(uAO,gl_FragCoord.xy/uCo).rgb,M,uV[0]);
  else if(uKieu==2){ vec2 d=vec2(uV[1],uV[2]); float asp=uCo.x/uCo.y,L=abs(d.x)*asp+abs(d.y),r=.75/uCo.y/L,s=dot(vec2((gl_FragCoord.x/uCo.x-.5)*asp,gl_FragCoord.y/uCo.y-.5),d)/L+.5,a=bc(r,uV[0]-s),b=bc(r,uV[0]+uV[3]-s);
    vec3 A=texture(uAO,gl_FragCoord.xy/uCo).rgb*(1.-.35*clamp(1.-(s-uV[0]-uV[3])/.07,0.,1.)); c=M*a+(uM[0]*b+A*(1.-b))*(1.-a); }
  else if(uKieu==3){ c=vec3(0.); ivec2 n=ivec2(uCo); for(int j=0;j<96;j++){ float d=uV[0]+((float(j)+.5)/96.-.5)*uV[1]; vec2 p=floor(gl_FragCoord.xy-d*vec2(uV[2],uV[3])*uCo); c+=texelFetch(uMau,ivec2(guong(int(p.x),n.x),guong(int(p.y),n.y)),0).rgb; } c/=96.; }
  else { vec4 w=vec4(0.); for(int j=0;j<4;j++) w+=.25*lop(vec2(i)+vec2(float(j&1),float(j>>1))*.5+.25); c=M*w.x+uM[0]*w.y+uM[1]*w.z+uM[2]*w.w; }
  ra=vec4(c,1.); }`;
const SO_HIEU = { pha: 0, hoa: 1, quet: 2, nhoe: 3, hinh: 4, dai: 5 };

// ───────────────────────── tiện ích ─────────────────────────
class Loi extends Error {}
const LOI_MAT = 'Card đồ họa ngắt giữa chừng (mất ngữ cảnh WebGL). Hãy đóng bớt ứng dụng nặng rồi vẽ lại.';
let gl, cv, S = null, MAT_NGU = null;       // S: cảnh đang nạp
const tk = {};                              // thống kê
const tron = Math.imul;
const khoCT = new Map();                    // bộ tô giữ lại khi đổi cảnh: phim nhiều đoạn khỏi biên dịch lại
/** Từ đây tới lần gọi sau, mọi thứ cấp trên card được ghi lại để khi nạp đoạn khác thì trả hết bộ nhớ. */
const LOAI_GL = ['Texture', 'Buffer', 'Framebuffer', 'Renderbuffer', 'VertexArray']; let daCap = null, goc_ = null;
function donCanh() {
  if (!goc_) { goc_ = {}; for (const k of LOAI_GL) { const t = 'create' + k; goc_[k] = gl[t].bind(gl); gl[t] = () => { const o = goc_[k](); daCap?.push([k, o]); return o; }; } }
  if (daCap) { gl.bindVertexArray(null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); for (const [k, o] of daCap) if (o !== tex2D._long) gl['delete' + k](o); }
  daCap = []; S = null; for (const c of khoCT.values()) { c.dem = -1; c.bong = null; }
}
function dungCT(vs, fs, defs = []) { const k = [vs, fs, ...defs].join('\u0001'); let c = khoCT.get(k); if (!c) khoCT.set(k, c = dichCT(vs, fs, defs)); return c; }
function dichCT(vs, fs, defs = []) {        // biên dịch song song: chỉ kiểm lỗi ở kiemCT()
  const d = [`BONG_ ${BONG}.`, ...(NHE ? ['NHE'] : []), ...(q_('bu') === '0' ? ['KHONG_BU'] : []), ...defs].map(x => `#define ${x}\n`).join(''), p = gl.createProgram(), sh = [];
  for (const [t, m] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(t); gl.shaderSource(s, m.replace('//DEFS\n', d)); gl.compileShader(s); gl.attachShader(p, s); sh.push(s); }
  gl.linkProgram(p); return { p, sh, u: null, dem: -1 };
}
function kiemCT(c) {
  if (c.u) return c;
  if (!gl.getProgramParameter(c.p, gl.LINK_STATUS)) {
    if (gl.isContextLost()) throw new Loi('Mất kết nối với card đồ họa khi biên dịch.');
    throw new Loi('Không biên dịch được bộ tô: ' + (c.sh.map(s => gl.getShaderInfoLog(s)).join(' ') + gl.getProgramInfoLog(c.p)).trim().slice(0, 600));
  }
  c.u = {}; const n = gl.getProgramParameter(c.p, gl.ACTIVE_UNIFORMS); gl.useProgram(c.p);
  const o = { uInst: U.inst, uVL: U.vl, uLUT: U.lut, uB0: U.b0, uB1: U.b1, uB2: U.b2, uBD: U.bd, uLong: U.long, uAnh: U.anh, uMau: U.mau, uSau: U.sau, uAO: U.ao, uMT: U.mt, uKV: U.kv };
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(c.p, i), t = a.name.replace('[0]', ''), l = gl.getUniformLocation(c.p, a.name); c.u[t] = l; if (t in o) gl.uniform1i(l, o[t]); }
  return c;
}
function tex2D(dv, fmtTrong, w, h, fmt, kieu, data, loc = gl.NEAREST) {
  const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + dv); gl.bindTexture(gl.TEXTURE_2D, t);
  if (data === null) gl.texStorage2D(gl.TEXTURE_2D, 1, fmtTrong, w, h); else gl.texImage2D(gl.TEXTURE_2D, 0, fmtTrong, w, h, 0, fmt, kieu, data);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, loc], [gl.TEXTURE_MAG_FILTER, loc], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  return t;
}
const sRGB = c => c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055;
const chuan = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };
const cheo = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const cham = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const muot = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ───────────────────────── mở WebGL2 ─────────────────────────
function moGL() {
  cv = document.getElementById('ve') || document.body.appendChild(document.createElement('canvas'));
  gl = cv.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false, desynchronized: false });
  if (!gl) throw new Loi('Trình duyệt hoặc card đồ họa không hỗ trợ WebGL2. Hãy cập nhật driver card màn hình và Edge/Chrome, hoặc chọn "Tả kỹ".');
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); MAT_NGU = new Loi(LOI_MAT); });
  const d = gl.getExtension('WEBGL_debug_renderer_info');
  tk.mayVe = String(d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)); tk.phanMem = /swiftshader|llvmpipe|software|basic render/i.test(tk.mayVe);
  NHE = tk.nhe = q_('nhe') === '1' || (tk.phanMem && q_('nhe') !== '0'); if (NHE) { BONG = 1024; TI_BONG = 470; BUOC_LUOI = 57; }
  gl.getExtension('EXT_color_buffer_float'); gl.getExtension('OES_texture_float_linear'); gl.getExtension('KHR_parallel_shader_compile');
}

// ───────────────────────── nạp cảnh ─────────────────────────
function troiMau(troi, chieu) {
  const nhan = (c, k) => c.map(x => x * k), t = troi || { dinh: [.07, .29, .8], chan: [.5, .78, .97], manh: 1 };
  const moc = (t.moc?.length ? t.moc : [[0, t.chan], [1, t.dinh]]).map(([z, c]) => [z, nhan(c, t.manh ?? 1)]);
  const nen = z => { if (z <= moc[0][0]) return moc[0][1]; for (let i = 1; i < moc.length; i++) if (z <= moc[i][0]) { const [a, p] = moc[i - 1], [b, q] = moc[i], k = t.moc?.length ? (z - a) / (b - a) : Math.sqrt((z - a) / (b - a)); return p.map((v, j) => v + (q[j] - v) * k); } return moc[moc.length - 1][1]; };
  if (!chieu) return nen;
  if (!t.nen) return nen; const c = nhan(t.nen.mau, t.nen.manh ?? 1); return () => c;
}
/** Bản đồ môi trường tí hon: trời chỉ đổi theo độ cao nên một dải 1D cho mỗi độ nhám là đủ. */
function dungLUT(J, dat) {
  const nen = troiMau(J.troi), ch = troiMau(J.troi, true), N = J.mat_troi, sE = N.mau.map(c => c * N.manh), se = Math.max(0, chuan(N.huong)[2]);
  const eTroi = [0, 0, 0]; for (let i = 0; i < 64; i++) ch(Math.sqrt((i + .5) / 64)).forEach((v, k) => eTroi[k] += v / 64);
  const G0 = dat.map((a, k) => a * (sE[k] * se / Math.PI * .72 + eTroi[k] * .9)), G1 = cham(G0, [.3, .6, .1]), G = G0.map(v => v + (G1 - v) * .7);   // xe chạy trên mặt đường nhạt màu hơn cỏ quanh nó
  const nhat = (a, b, k) => a.map((v, j) => v + (b[j] - v) * k), xam = cham(G, [.3, .6, .1]), chanTroi = G.map(v => (v * .6 + xam * .4) * .62);   // nhà, cây quanh xe: dải tối trên chân trời trong hình phản chiếu
  const moi = f => z => { const k = muot(-.035, .015, z); const a = f(Math.max(z, 0)); return a.map((v, j) => G[j] + (v - G[j]) * k); };
  const px = z => z <= 0 ? nhat(G, chanTroi, muot(-.7, -.05, z)).map(v => v * .8) : nhat(chanTroi, nen(z), muot(.06, .42, z)), kt = moi(z => ch(z).map(v => v * .9)), o = new Float32Array(LUT_W * LUT_H * 4), M = 96;
  for (let h = 0; h < LUT_H; h++) for (let i = 0; i < LUT_W; i++) {
    const z = i / (LUT_W - 1) * 2 - 1; let c = [0, 0, 0];
    if (h === 9) c = nen(z); else if (h === 0) c = px(z);
    else { const a = Math.max(.001, (h / 7) ** 2), sz = Math.sqrt(1 - z * z); let w = 0;
      for (let s = 0; s < M; s++) { const u = (s + .5) / M, p = s * 2.399963; let ct, k = 1;
        if (h === 8) ct = Math.sqrt(1 - u); else { const c2 = (1 - u) / (1 + (a * a - 1) * u); ct = 2 * c2 - 1; if (ct <= 0) continue; k = ct; }     // nửa véc-tơ GGX -> hướng phản xạ
        const st = Math.sqrt(Math.max(0, 1 - ct * ct)), zz = z * ct + sz * st * Math.cos(p); (h === 8 ? kt : px)(zz).forEach((v, j) => c[j] += v * k); w += k; }
      c = c.map(v => v / w); }
    o.set([...c, 1], (h * LUT_W + i) * 4);
  }
  o.troi = eTroi.map(v => v * .9); o.doi = nhat(G, [xam, xam, xam], .3).map(v => v * .3); return o;
}
/** Vân lông: ảnh khối 96^3, mỗi ô 4 voxel; kênh r = khoảng cách tới sợi gần nhất, g/b = ngẫu nhiên từng sợi. */
function dungLong() {
  const O = O_SOI, K = 4, n = O * K, r = new Float32Array(O * O * O * 5); let s = 12345; const rnd = () => (s = (tron(s, 1103515245) + 12345) >>> 0, (s >>> 8) / 16777216);
  for (let i = 0; i < r.length; i++) r[i] = rnd();
  const d = new Uint8Array(n * n * n * 4), W = O - 1;
  for (let z = 0, q = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, q += 4) {
    const fx = (x + .5) / K, fy = (y + .5) / K, fz = (z + .5) / K, ix = Math.floor(fx - .5), iy = Math.floor(fy - .5), iz = Math.floor(fz - .5); let m = 9, mi = 0;
    for (let c = 0; c < 8; c++) { const a = ix + (c & 1), b = iy + (c >> 1 & 1), e = iz + (c >> 2), i = (((e & W) * O + (b & W)) * O + (a & W)) * 5;
      const D = (a + .15 + r[i] * .7 - fx) ** 2 + (b + .15 + r[i + 1] * .7 - fy) ** 2 + (e + .15 + r[i + 2] * .7 - fz) ** 2; if (D < m) { m = D; mi = i; } }
    d[q] = Math.min(255, Math.sqrt(m) * 255); d[q + 1] = r[mi + 3] * 255; d[q + 2] = r[mi + 4] * 255; d[q + 3] = r[mi] * 255;
  }
  const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + U.long); gl.bindTexture(gl.TEXTURE_3D, t); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, n, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.generateMipmap(gl.TEXTURE_3D);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); tk.boNho += n ** 3 * 4 * 1.15; return t;
}
const q_ = k => new URLSearchParams(location.search).get(k);
/** Nướng một lần khi nạp cảnh: vẽ bản đồ độ cao nhìn từ trên xuống rồi tính phần trời thấy được cho từng ô. */
function dungKhoi(s) {
  const co = q_('kv') !== '0', P = s.may.P, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < P.length; i++) { lo[i % 3] = Math.min(lo[i % 3], P[i]); hi[i % 3] = Math.max(hi[i % 3], P[i]); }
  const D = Math.min(700, Math.max(hi[0] - lo[0], hi[1] - lo[1]) + 170), gx = (lo[0] + hi[0] - D) / 2, gy = (lo[1] + hi[1] - D) / 2, CO = 1024, z0 = lo[2] - 6, cz = Math.min(90, hi[2] - lo[2] + 44);
  const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + U.kv); gl.bindTexture(gl.TEXTURE_3D, t); gl.texStorage3D(gl.TEXTURE_3D, 1, gl.RGBA8, ...(co ? KV : [1, 1, 1])); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_3D, k, gl.LINEAR); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, k, gl.CLAMP_TO_EDGE);
  s.kv = { g: [gx, gy, 1 / D, 0], z: [z0, 1 / cz, D] }; if (!co) return;
  const ds = [], cs = []; let cao = hi[2] + 5; for (const b of s.vat) { if (!b.bong) continue; const g = []; for (let k = 0; k < b.so; k++) { const [x, y, z, r] = b.cau.subarray(k * 4, k * 4 + 4); if (r < 1.6 || Math.abs(x - gx - D / 2) > D / 2 + r || Math.abs(y - gy - D / 2) > D / 2 + r) continue; g.push(b.dau + k); if (r < 200) cao = Math.max(cao, z + r); }
    if (g.length) { ds.push([b.l, cs.length, g.length]); for (const v of g) cs.push(v); } }
  if (!cs.length) return; cao = Math.min(cao, hi[2] + 400); const tam = z0 - 40, C = [gx + D / 2, gy + D / 2, 0], m = new Float32Array(16), T = cao - tam; m[0] = m[5] = 2 / D; m[10] = -2 / T; m[14] = (cao + tam) / T; m[15] = 1;
  const f = gl.createFramebuffer(), sau = tex2D(U.sau, gl.DEPTH_COMPONENT24, CO, CO, 0, 0, null); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, sau, 0); gl.drawBuffers([gl.NONE]);
  gl.viewport(0, 0, CO, CO); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.clear(gl.DEPTH_BUFFER_BIT); const c = kiemCT(layCT(s, 'bong', [])); gl.useProgram(c.p); gl.uniformMatrix4fv(c.u.uVP, false, m); gl.uniform3fv(c.u.uMat, C);
  gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); gl.bufferData(gl.ARRAY_BUFFER, Uint32Array.from(cs), gl.STREAM_DRAW); for (const [l, o, n] of ds) { if (!l.soBong) continue; gl.bindVertexArray(l.vao); gl.vertexAttribIPointer(4, 1, gl.UNSIGNED_INT, 4, o * 4); gl.drawElementsInstanced(gl.TRIANGLES, l.soBong, gl.UNSIGNED_INT, l.c0 * 4, n); }
  const k = kiemCT(dichCT(VS_PHU.replace('UZ', '0.'), FS_KHOI)), f2 = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f2); gl.disable(gl.DEPTH_TEST); gl.viewport(0, 0, KV[0], KV[1]); gl.useProgram(k.p); gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0 + U.sau); gl.bindTexture(gl.TEXTURE_2D, sau); gl.uniform3f(k.u.uO, D / KV[0], CO, .5);
  for (let i = 0; i < KV[2]; i++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, i); gl.uniform4f(k.u.uK, D, cao, T, z0 + (i + .5) / KV[2] * cz); gl.drawArrays(gl.TRIANGLES, 0, 3); }
  gl.bindTexture(gl.TEXTURE_2D, null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteFramebuffer(f2); gl.deleteTexture(sau); gl.deleteProgram(k.p); s.kv.g[3] = 1; tk.boNho += KV[0] * KV[1] * KV[2] * 4;
}
const loaiCT = v => v.loai && !['thuong', 'long'].includes(v.loai) ? v.loai : v.anh ? 'anh' : 'nen';

async function nap(url = '/', header = {}, co = null) {
  if (!gl) moGL(); donCanh();
  tk.boNho = 0; const goc = new URL(url.endsWith('.json') ? '.' : url, new URL(url, location.href)), lay = async (t, k) => {
    const r = await fetch(new URL(t, goc), { headers: header, cache: 'no-store' }); if (!r.ok) throw new Loi(`Không tải được ${t} (${r.status})`); return r[k](); };
  const t0 = performance.now(), [J, B] = await Promise.all([lay('canh.json', 'json'), lay('canh.bin', 'arrayBuffer')]);
  if (co) Object.assign(J, co);
  if (J.phien_ban !== 1) throw new Loi(`Cảnh dùng định dạng ${J.phien_ban}, máy vẽ này chỉ hiểu định dạng 1.`);
  const F = (o, n) => { if (o % 4 || o < 0 || o + n * 4 > B.byteLength) throw new Loi(`canh.bin hỏng: đoạn ${o}+${n * 4} vượt ${B.byteLength}`); return new Float32Array(B, o, n); };
  const I = (o, n) => (F(o, n), new Uint32Array(B, o, n));
  const s = S = { J, F, N: J.khung, w: J.rong, h: J.cao, luoi: [], ct: new Map(), bongKhoa: [], t0 };
  const maxT = gl.getParameter(gl.MAX_RENDERBUFFER_SIZE); if (Math.max(s.w, s.h) > maxT) throw new Loi(`Card đồ họa chỉ vẽ được tới ${maxT} điểm.`);
  // vật liệu
  const VL = J.vat_lieu.length ? J.vat_lieu : [{ mau: [.8, .8, .8], nham: .5 }], vt = new Float32Array(VL.length * 16);
  VL.forEach((v, i) => vt.set([...(v.mau || [.8, .8, .8]).slice(0, 3), v.nham ?? .5, v.kim_loai || 0, v.phu_bong || 0, v.tham_so?.bong ?? .5, (v.dung_mau_dinh ? 1 : 0) | (v.tham_so?.tu_sang ? 4 : 0) | (v.tham_so?.theo_sang ? 8 : 0) | (v.tham_so?.sang_dinh ? 16 : 0) | (v.tham_so?.mot_mat ? 32 : 0) | (v.tham_so?.dien_vien ? 64 : 0), ...(v.phat_sang || [0, 0, 0]).slice(0, 3), v.tham_so?.tu_sang || 0], i * 16));
  if (VL.length > gl.getParameter(gl.MAX_TEXTURE_SIZE)) throw new Loi('Quá nhiều vật liệu.');
  tex2D(U.vl, gl.RGBA32F, 4, VL.length, gl.RGBA, gl.FLOAT, vt);
  const loai = VL.map(loaiCT);

  // lưới: gộp chung một bộ đệm; nhóm vật liệu thường của mỗi lưới còn đúng một lệnh vẽ
  const L = J.luoi, long = J.long || [], coLong = new Map(long.map(l => [l.luoi, l]));
  let nd = 0, nc = 0; const kq = L.map((m, li) => {
    const n = m.dinh.n, cs = I(m.chi_so.off, m.chi_so.n), nhom = m.nhom?.length ? m.nhom : [{ bat_dau: 0, so: cs.length, vat_lieu: 0 }];
    const hang = g => { const l = loai[g.vat_lieu] ?? 'nen'; return l === 'nen' ? 0 : l === 'kinh' ? 2 : 1; }, ds = nhom.filter(g => g.so > 0).sort((a, b) => hang(a) - hang(b) || a.vat_lieu - b.vat_lieu);
    const vlDinh = new Int32Array(n).fill(-1), them = [], bang = new Map(), ra = new Uint32Array(cs.length), doan = []; let q = 0;
    for (const g of ds) {
      const v = Math.min(Math.max(g.vat_lieu | 0, 0), VL.length - 1), l = loai[v], d0 = q;
      for (let i = g.bat_dau, e = Math.min(g.bat_dau + g.so, cs.length); i < e; i++) { let k = cs[i]; if (k >= n) throw new Loi(`Lưới ${m.ten}: chỉ số ${k} vượt ${n} đỉnh`);
        if (vlDinh[k] === -1) vlDinh[k] = v; else if (vlDinh[k] !== v) { const kh = k * 4096 + v; let j = bang.get(kh); if (j === undefined) { j = n + them.length; them.push([k, v]); bang.set(kh, j); } k = j; }
        ra[q++] = k; }
      const tr = doan[doan.length - 1]; if (tr && tr.loai === l && (l !== 'anh' || VL[tr.vl].anh === VL[v].anh)) tr.so += q - d0; else doan.push({ loai: l, vl: v, dau: d0, so: q - d0 });
    }
    const bd = m.bien_dang || [], rieng = !!(bd.length || m.xuong || coLong.has(li) || (m.dinh.uv != null && doan.some(d => d.loai === 'anh')));
    const kC = m.dinh.mau == null ? 0 : m.dinh.kenh_mau || 4, o = { m, n, kC, them, vlDinh, cs: ra.subarray(0, q), doan, rieng, d0: nd, c0: nc, bd }; nd += n + them.length; nc += q; return o;
  });
  const dv = new ArrayBuffer(Math.max(nd, 1) * 24), f32 = new Float32Array(dv), u32 = new Uint32Array(dv), u8 = new Uint8Array(dv), ib = new Uint32Array(Math.max(nc, 1));
  const g8 = new Uint8Array(4097); for (let i = 0; i <= 4096; i++) g8[i] = Math.round(sRGB(i / 4096) * 255); const mh = c => c > 0 ? g8[c >= 1 ? 4096 : (c * 4096 + .5) | 0] : 0;
  let tBD = 0; const bdDs = [];
  kq.forEach((o, li) => {
    const { m, n, them } = o, P = F(m.dinh.pos, n * 3), N = m.dinh.nor != null ? F(m.dinh.nor, n * 3) : null, kC = o.kC, C = kC ? F(m.dinh.mau, n * kC) : null, tong = n + them.length;
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let j = 0; j < tong; j++) { let i = j, v; if (j < n) v = o.vlDinh[j]; else [i, v] = them[j - n]; if (v < 0) v = 0;
      const b = (o.d0 + j) * 6, p = i * 3; for (let k = 0; k < 3; k++) { const x = P[p + k]; f32[b + k] = x; if (x < lo[k]) lo[k] = x; if (x > hi[k]) hi[k] = x; }
      if (N) { const l = 511 / (Math.hypot(N[p], N[p + 1], N[p + 2]) || 1); u32[b + 3] = ((N[p] * l) & 1023) | (((N[p + 1] * l) & 1023) << 10) | (((N[p + 2] * l) & 1023) << 20); } else u32[b + 3] = 511 << 20;
      const c = i * kC, e = b * 4 + 16; if (C) { u8[e] = mh(C[c]); u8[e + 1] = mh(C[c + 1]); u8[e + 2] = mh(C[c + 2]); u8[e + 3] = kC === 4 ? Math.max(0, Math.min(255, C[c + 3] * 255 + .5)) : 255; } else u32[b + 4] = 0xffffffff;
      u32[b + 5] = v; }
    if (o.rieng) ib.set(o.cs, o.c0); else for (let i = 0; i < o.cs.length; i++) ib[o.c0 + i] = o.cs[i] + o.d0;
    const tam = lo.map((a, k) => (a + hi[k]) / 2); let r2 = 0; for (let i = 0; i < n; i++) r2 = Math.max(r2, (P[i * 3] - tam[0]) ** 2 + (P[i * 3 + 1] - tam[1]) ** 2 + (P[i * 3 + 2] - tam[2]) ** 2);
    let bk = Math.sqrt(r2); o.bdT = {}; for (const b of o.bd) { o.bdT[b.ten] = tBD; bdDs.push([o, b, tBD]); tBD += tong * 2; }
    if (o.bd.length) bk = bk * 1.08 + .05; if (coLong.has(li)) bk += .2; if (m.xuong) bk = Math.max(bk, m.ban_kinh); o.tam = tam; o.bk = n ? bk : 0; o.lo = lo; o.hi = hi; o.gam = !/^DoVat_/.test(m.ten) && !m.xuong && hi[0] - lo[0] > 1.3 && hi[1] - lo[1] > 1.3;
    const kinh = o.doan.find(d => d.loai === 'kinh'); o.soBong = kinh ? kinh.dau : o.cs.length;  o.lod = m.luoi_xa != null && m.luoi_xa >= 0 && m.luoi_xa !== li ? m.luoi_xa : -1; o.xaTu = m.xa_tu || 0; o.P = P;
  });
  s.luoi = kq; s.bong_ = null;
  // hình học
  const tt = (o, k, b) => { const { n, them } = o, r = new Float32Array((n + them.length) * k); r.set(b); them.forEach(([i], j) => { for (let c = 0; c < k; c++) r[(n + j) * k + c] = b[i * k + c]; }); return r; };
  const vb = gl.createBuffer(); gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, dv, gl.STATIC_DRAW); const ibo = gl.createBuffer(); s.bInst = gl.createBuffer(); tk.boNho += dv.byteLength + ib.byteLength;
  const phuDem = (loc, k, data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); tk.boNho += data.byteLength; const tk4 = Math.min(k, 4); for (let i = 0, l = loc; i < k; i += 4, l++) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, Math.min(4, k - i), gl.FLOAT, false, k * 4, i * 4); } return tk4; };
  const vao = off => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, off); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.INT_2_10_10_10_REV, true, 24, off + 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 24, off + 16); gl.enableVertexAttribArray(3); gl.vertexAttribIPointer(3, 1, gl.UNSIGNED_INT, 24, off + 20);
    gl.enableVertexAttribArray(4); gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); gl.vertexAttribIPointer(4, 1, gl.UNSIGNED_INT, 4, 0); gl.vertexAttribDivisor(4, 1); return v; };
  gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); gl.bufferData(gl.ARRAY_BUFFER, 1024, gl.STREAM_DRAW);
  s.vaoChung = vao(0); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ib, gl.STATIC_DRAW);
  kq.forEach((o, li) => { o.vao = s.vaoChung; if (!o.rieng) return; o.vao = vao(o.d0 * 24); const m = o.m;
    if (m.dinh.uv != null) phuDem(5, 2, tt(o, 2, F(m.dinh.uv, o.n * 2)));
    if (m.xuong) o.bXuong = [m.xuong.chi_so, m.xuong.trong].map(off => { const g = new Uint8Array(B, off, o.n * 4), r = new Uint8Array((o.n + o.them.length) * 4), b = gl.createBuffer(); r.set(g); o.them.forEach(([i], j) => r.set(g.subarray(i * 4, i * 4 + 4), (o.n + j) * 4)); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, r, gl.STATIC_DRAW); tk.boNho += r.byteLength; return b; });
    const datXuong = () => { if (!o.bXuong) return; gl.bindBuffer(gl.ARRAY_BUFFER, o.bXuong[0]); gl.enableVertexAttribArray(7); gl.vertexAttribIPointer(7, 4, gl.UNSIGNED_BYTE, 4, 0); gl.bindBuffer(gl.ARRAY_BUFFER, o.bXuong[1]); gl.enableVertexAttribArray(8); gl.vertexAttribPointer(8, 4, gl.UNSIGNED_BYTE, true, 4, 0); }; datXuong();
    const l = coLong.get(li); if (l) { o.vaoLong = vao(o.d0 * 24); datXuong(); gl.vertexAttribDivisor(4, 0); gl.disableVertexAttribArray(4); const d = F(l.dai, o.n), h = l.huong != null ? F(l.huong, o.n * 3) : null, a = new Float32Array(o.n * 4);
      for (let i = 0; i < o.n; i++) { a[i * 4] = d[i]; if (h) { a[i * 4 + 1] = h[i * 3]; a[i * 4 + 2] = h[i * 3 + 1]; a[i * 4 + 3] = h[i * 3 + 2]; } else a[i * 4 + 2] = 1; } phuDem(6, 4, tt(o, 4, a));
      // bỏ sẵn các tam giác không có lông (miệng, quanh mắt) khỏi lượt vẽ lông
      const t = []; const dd = i => d[i < o.n ? i : o.them[i - o.n][0]]; for (let i = 0; i + 2 < o.cs.length; i += 3) if (dd(o.cs[i]) > .002 || dd(o.cs[i + 1]) > .002 || dd(o.cs[i + 2]) > .002) t.push(o.cs[i], o.cs[i + 1], o.cs[i + 2]);
      o.ibLong = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, o.ibLong); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(t), gl.STATIC_DRAW); o.soLong = t.length; o.daiLong = d.reduce((a, b) => Math.max(a, b), 0); }
    });
  gl.bindVertexArray(null);
  if (tBD) { const h = Math.ceil(tBD / 2048), a = new Float32Array(2048 * h * 4); if (h > gl.getParameter(gl.MAX_TEXTURE_SIZE)) throw new Loi('Biến dạng nét mặt quá lớn.');
    for (const [o, b, t] of bdDs) { const p = tt(o, 3, F(b.pos, o.n * 3)), n = b.nor != null ? tt(o, 3, F(b.nor, o.n * 3)) : null; for (let i = 0, q = t * 4; i < p.length; i += 3, q += 8) { a[q] = p[i]; a[q + 1] = p[i + 1]; a[q + 2] = p[i + 2]; if (n) { a[q + 4] = n[i]; a[q + 5] = n[i + 1]; a[q + 6] = n[i + 2]; } } }
    tex2D(U.bd, gl.RGBA32F, 2048, h, gl.RGBA, gl.FLOAT, a); tk.boNho += a.byteLength; }

  // bản sao: ma trận 3x4 + màu bản + độ sáng trong một ảnh; vật động nằm ở các hàng cuối
  const vat = (J.vat || []).filter(v => v.so > 0), dong = J.dong || [], nT = vat.reduce((a, v) => a + v.so, 0), hT = Math.ceil(nT / 256), hN = Math.ceil(dong.filter(d => d.nen).length / 256), coX = dong.filter(d => d.xuong), hX = hN + Math.max(1, Math.ceil(dong.length / 256)), hD = hX + coX.length;      // từ hàng hX: mỗi vật có xương một hàng ma trận
  if (coX.some(d => d.xuong.so > 340)) throw new Loi('Nhân vật có quá nhiều xương.');      // hN: hàng của vật nền tự chuyển động, tô như vật tĩnh
  if (hT + hD > gl.getParameter(gl.MAX_TEXTURE_SIZE)) throw new Loi('Quá nhiều vật thể.');
  const it = new Float32Array(1024 * (hT + hD) * 4), ghi = (a, i, m, o, r, g, b, sg) => { const q = i * 16; for (let k = 0; k < 3; k++) { a[q + k * 4] = m[o + k]; a[q + k * 4 + 1] = m[o + 4 + k]; a[q + k * 4 + 2] = m[o + 8 + k]; a[q + k * 4 + 3] = m[o + 12 + k]; } a[q + 12] = r; a[q + 13] = g; a[q + 14] = b; a[q + 15] = sg; };
  const cau = (m, o, l) => { const [x, y, z] = l.tam, c = k => m[o + k] * x + m[o + 4 + k] * y + m[o + 8 + k] * z + m[o + 12 + k], d = k => Math.hypot(m[o + k], m[o + k + 1], m[o + k + 2]); return [c(0), c(1), c(2), l.bk * Math.max(d(0), d(4), d(8))]; };
  let q = 0; s.vat = vat.map(v => { const M = F(v.ma_tran, v.so * 16), C = v.mau != null ? F(v.mau, v.so * 4) : null, sg = v.kieu_mau === 'tron' ? -1 : 1, l = kq[v.luoi], b = { l, dau: q, so: v.so, bong: v.bong !== false, M, cau: new Float32Array(v.so * 4) };
    if (gioCua(v.gio)) for (let x = l; x; x = kq[x.lod]) x.gio = gioCua(v.gio);
    for (let i = 0; i < v.so; i++, q++) { ghi(it, q, M, i * 16, C ? C[i * 4] : 1, C ? C[i * 4 + 1] : 1, C ? C[i * 4 + 2] : 1, sg); b.cau.set(cau(M, i * 16, l), i * 4); } return b; });
  s.hT = hT; s.hTinh = hT + hN; let iN = hT * 256, iD = s.hTinh * 256; s.itD = new Float32Array(1024 * hD * 4); s.hD = hD; s.ghi = ghi; s.cau = cau;
  s.dong = dong.map(d => ({ l: kq[d.luoi], i: d.nen ? iN++ : iD++, nen: d.nen, mau: d.mau, M: F(d.ma_tran, s.N * 16), an: d.an != null ? F(d.an, s.N) : null, sang: d.tham_so?.sang != null ? F(d.tham_so.sang, s.N) : null, bong: d.bong !== false,
    bd: Object.entries(d.bien_dang || {}).filter(([t]) => t in kq[d.luoi].bdT).map(([t, o]) => [kq[d.luoi].bdT[t], F(o, s.N), t]), cau: null, ts: [], ...(d.xuong ? { hX: hT + hX + coX.indexOf(d), xuong: F(d.xuong.ma_tran, s.N * d.xuong.so * 12), soX: d.xuong.so } : {}) }));
  for (const d of s.dong) { d.x = []; for (let x = kq[d.l.lod]; x && d.bd.every(([, , t]) => t in x.bdT); x = kq[x.lod]) d.x.push(x); }     // các bậc lưới thưa dần
  s.long = long.map(l => ({ l: kq[l.luoi], d: s.dong[l.theo], lop: Math.min(24, Math.max(4, l.lop || 16)) })).filter(x => x.d);
  s.den = (J.den || []).map(d => ({ M: F(d.ma_tran, s.N * 16), manh: F(d.manh, s.N), mau: d.mau, goc: d.goc, mem: d.mem ?? .15 }));
  s.tInst = tex2D(U.inst, gl.RGBA32F, 1024, hT + hD, gl.RGBA, gl.FLOAT, it); tk.boNho += it.byteLength; s.may = { P: F(J.may.vi_tri, s.N * 3), Q: F(J.may.quat, s.N * 4), f: F(J.may.fov_doc, s.N) };

  // chia cảnh quay: mỗi cảnh một ảnh môi trường, chụp ở chỗ nhân vật gần giữa khung nhất vào giữa cảnh
  { const { P, Q } = s.may, huong = i => { const [x, y, z, w] = chuan([...Q.subarray(i * 4, i * 4 + 4)]); return [-2 * (x * z + y * w), -2 * (y * z - x * w), 2 * (x * x + y * y) - 1]; }; s.canhMT = new Int32Array(s.N); s.quay = []; let d0 = 0; const N0 = J.khung_that ?? s.N;
    for (let i = 1; i <= N0; i++) { if (i < N0 && Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 1] - P[i * 3 - 2], P[i * 3 + 2] - P[i * 3 - 1]) < 2.5 && cham(huong(i), huong(i - 1)) > .94) continue;
      const g = (d0 + i - 1) >> 1, h = huong(g); let tot = 1e9, vt = null; for (const d of s.dong) { if (d.nen || d.l.bk < .5 || d.an?.[g] > .5) continue; const c = s.cau(d.M, g * 16, d.l), v = [0, 1, 2].map(k => c[k] - P[g * 3 + k]), l = Math.hypot(...v), co = cham(v, h) / l; if (co < .5) continue; const q = l * (1 + 4 * (1 - co)); if (q < tot) { tot = q; vt = c.slice(0, 3); } }
      s.canhMT.fill(s.quay.length, d0, i); s.quay.push(vt); d0 = i; } for (let i = N0; i < s.N; i++) s.canhMT[i] = s.canhMT[J.theo[i - N0]]; s.mtKhoa = [-1, -1]; s.mtCu = 0; s.coMT = (q_('mt') ?? (NHE ? '0' : '1')) !== '0'; }

  // trời, nắng
  J.mat_troi ??= { huong: [.5, -.5, .7], mau: [1, .95, .84], manh: 3.5 }; const n = s.nang = chuan(J.mat_troi.huong); s.nangMau = J.mat_troi.mau.map(c => c * J.mat_troi.manh); s.lx = chuan(cheo([0, 0, 1], Math.abs(n[2]) > .999 ? [1, 0, 0] : n)); s.ly = cheo(n, s.lx);
  tex2D(U.lut, gl.RGBA16F, LUT_W, LUT_H, gl.RGBA, gl.FLOAT, s.lut = dungLUT(J, J.troi?.dat || datTB(s, VL)), gl.LINEAR);
  if (!tex2D._long && s.long.length) tex2D._long = dungLong();
  await napAnh(s, VL, goc, header); khungDem(s);

  // bộ tô
  for (const o of kq) { const bd = [...(o.bd.length ? ['BD'] : []), ...(o.gio ? ['GIO'] : []), ...(o.bXuong ? ['XUONG'] : [])]; for (const d of o.doan) { const anh = d.loai === 'anh' && o.m.dinh.uv != null; if (d.loai === 'anh' && !anh) d.loai = 'nen'; d.anh = anh ? VL[d.vl].anh : null; d.ct = layCT(s, d.loai, [...bd, ...(anh ? ['UV', 'ANH'] : []), ...(d.loai === 'bien' ? ['BIEN'] : [])]); }
    o.ctBong = layCT(s, 'bong', bd.filter(k => k !== 'GIO')); if (o.vaoLong) o.ctLong = layCT(s, 'long', ['LONG', ...bd]); }
  const z = m => m.replace('UZ', '0.'); s.ctTroi = dungCT(VS_PHU.replace('UZ', '1.'), FS_TROI); s.ctAO = dungCT(z(VS_PHU), FS_AO); s.ctMo = dungCT(z(VS_PHU), FS_AO_MO); s.ctGhep = dungCT(z(VS_PHU), FS_GHEP);
  for (const c of [...s.ct.values(), s.ctTroi, s.ctAO, s.ctMo, s.ctGhep]) kiemCT(c);
  dungKhoi(s); for (const { p, u } of s.ct.values()) if (u.uKV !== undefined) { gl.useProgram(p); gl.uniform4fv(u.uKVg, s.kv.g); gl.uniform3fv(u.uKVz, s.kv.z); gl.uniform3fv(u.uTroiE, s.lut.troi); gl.uniform3fv(u.uDoi, s.lut.doi); }
  for (const b of s.vat) delete b.M; for (const o of kq) { delete o.vlDinh; delete o.P; delete o.them; delete o.cs; }
  s.hu = null; if (J.hieu_ung && window.NTVHieuUng) try { s.hu = NTVHieuUng.nap({ gl, s, F, tk, tex2D, dungCT, kiemCT, VS: VS_PHU.replace('UZ', '0.'), NHE, Loi }); } catch (e) { if (gl.isContextLost()) throw e; boHieuUng(s, e); }
  const e = gl.getError(); if (e) throw new Loi(e === gl.OUT_OF_MEMORY ? 'Card đồ họa hết bộ nhớ khi nạp cảnh.' : `Lỗi WebGL ${e} khi nạp cảnh.`);
  s.vaoRong = gl.createVertexArray(); Object.assign(tk, { nap_ms: Math.round(performance.now() - t0), boTo: s.ct.size + 4, vatTinh: nT, vatDong: dong.length, dinh: nd, tamGiacLuoi: nc / 3, khung: s.N });
  return thong_tin();
}
function layCT(s, loai, defs) {
  if (!['nen', 'bong', 'long', 'anh', 'mat', 'nuoc', 'kinh', 'bien'].includes(loai)) loai = 'nen';
  const kh = loai + defs; let c = s.ct.get(kh); if (!c) s.ct.set(kh, c = loai === 'bong' ? dungCT(VS_BONG, FS_BONG, defs) : dungCT(VS_MAU, maFS(loai), defs)); return c;
}
/** Màu nền quanh đường máy đi, để hắt sáng từ dưới lên: các mặt của vật tĩnh chiếu xuống mặt bằng, theo diện tích,
 *  gần máy nặng hơn, mái nhà và ngọn cây nhẹ hơn. */
function datTB(s, VL) {
  const t = [0, 0, 0], may = []; let w = 0; for (let k = 0; k < 12; k++) { const i = Math.round(k / 11 * (s.N - 1)) * 3; may.push([s.may.P[i], s.may.P[i + 1]]); }
  const gan = (x, y, r) => { let d = 1e9; for (const m of may) d = Math.min(d, Math.hypot(x - m[0], y - m[1])); return 1 / (1 + (Math.max(0, d - r) / 18) ** 2) ** 1.5; };
  for (const b of s.vat) { const o = b.l, C = o.kC ? s.F(o.m.dinh.mau, o.n * o.kC) : null, dinh = j => { const q = o.cs[j]; return q < o.n ? q : o.them[q - o.n][0]; }, lon = o.bk > 40, M = b.M;
    let nb = 0; if (!lon) for (let k = 0; k < b.so; k++) nb += gan(b.cau[k * 4], b.cau[k * 4 + 1], b.cau[k * 4 + 3]) * Math.hypot(M[k * 16], M[k * 16 + 1], M[k * 16 + 2]) ** 2; else nb = b.so; if (nb < 1e-3) continue;
    for (const d of o.doan) { if (d.loai === 'kinh' || d.so < 3) continue; const v = VL[d.vl], buoc = Math.max(1, Math.floor(d.so / 9000)) * 3;
      for (let j = d.dau; j + 2 < d.dau + d.so; j += buoc) { const [p, q, r] = [dinh(j) * 3, dinh(j + 1) * 3, dinh(j + 2) * 3], P = o.P; let a = Math.abs((P[q] - P[p]) * (P[r + 1] - P[p + 1]) - (P[q + 1] - P[p + 1]) * (P[r] - P[p])) / 2; if (!(a > 0)) continue;
        if (lon) { const x = (P[p] + P[q] + P[r]) / 3, y = (P[p + 1] + P[q + 1] + P[r + 1]) / 3, z = (P[p + 2] + P[q + 2] + P[r + 2]) / 3; a = Math.min(a, 2000) * gan(M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], Math.min(20, Math.sqrt(a) / 2)); } else if (P[p + 2] - o.lo[2] > 4) a *= .1;
        a *= nb * buoc / 3; const m = p / 3 * o.kC; for (let k = 0; k < 3; k++) t[k] += a * Math.min(1, v.dung_mau_dinh && C ? C[m + k] : v.mau[k]); w += a; } } }
  return w ? t.map(x => x / w) : [.35, .38, .3];
}
async function napAnh(s, VL, goc, header) {
  s.anh = {}; for (const t of new Set(VL.map(v => v.anh).filter(Boolean))) {
    const r = await fetch(new URL(t, goc), { headers: header }); if (!r.ok) throw new Loi(`Không tải được ảnh ${t}`); const b = await createImageBitmap(await r.blob(), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + U.anh); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, b); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    const a = gl.getExtension('EXT_texture_filter_anisotropic'); if (a) gl.texParameterf(gl.TEXTURE_2D, a.TEXTURE_MAX_ANISOTROPY_EXT, 8); s.anh[t] = x; tk.boNho += b.width * b.height * 5.4; b.close(); }
}
function khungDem(s) {
  const { w, h } = s; cv.width = w; cv.height = h; const fbo = () => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); return f; }, du = t => { if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Loi('Card đồ họa không tạo được bộ đệm vẽ ' + t); };
  const D = gl.DEPTH_COMPONENT24, xin = +(q_('msaa') ?? (NHE ? 0 : 4)); s.msaa = Math.min(xin, gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA8, gl.SAMPLES)?.[0] || 0, gl.getInternalformatParameter(gl.RENDERBUFFER, D, gl.SAMPLES)?.[0] || 0);
  s.fMS = fbo(); for (const [f, a] of [[gl.RGBA8, gl.COLOR_ATTACHMENT0], [D, gl.DEPTH_ATTACHMENT]]) { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, s.msaa, f, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, a, gl.RENDERBUFFER, r); } du('chính');
  const gan = (a, t) => gl.framebufferTexture2D(gl.FRAMEBUFFER, a, gl.TEXTURE_2D, t, 0);
  s.fGiai = fbo(); gan(gl.COLOR_ATTACHMENT0, s.tMau = tex2D(U.mau, gl.RGBA8, w, h, 0, 0, null)); gan(gl.DEPTH_ATTACHMENT, s.tSau = tex2D(U.sau, D, w, h, 0, 0, null)); du('trung gian');
  s.w2 = w >> 1; s.h2 = h >> 1; s.fAO = fbo(); gan(gl.COLOR_ATTACHMENT0, s.tAO1 = tex2D(U.ao, gl.RGBA8, s.w2, s.h2, 0, 0, null)); s.fAO2 = fbo(); gan(gl.COLOR_ATTACHMENT0, s.tAO2 = tex2D(U.ao, gl.RGBA8, s.w2, s.h2, 0, 0, null, gl.LINEAR));
  s.fRa = fbo(); gan(gl.COLOR_ATTACHMENT0, s.tRa = tex2D(U.ao, gl.RGBA8, w, h, 0, 0, null)); du('ra');
  s.bong = []; for (let i = 0; i < SO_TANG; i++) { const b = {}; for (const k of ['tinh', 'song']) { const t = tex2D(k === 'song' ? U.b0 + i : U.ao, D, BONG, BONG, 0, 0, null, k === 'song' ? gl.LINEAR : gl.NEAREST); if (k === 'song') { gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL); }
    b[k] = fbo(); gan(gl.DEPTH_ATTACHMENT, t); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); du('bóng đổ'); } b.khoa = ''; s.bong.push(b); }
  s.tMTs = [gl.createTexture(), gl.createTexture()]; s.tMT = s.tMTs[0]; s.tMT0 = gl.createTexture(); for (const [t, c, m] of [[s.tMT0, 1, 1], ...s.tMTs.map(t => [t, MT, Math.log2(MT) + 1])]) { gl.activeTexture(gl.TEXTURE0 + U.mt); gl.bindTexture(gl.TEXTURE_CUBE_MAP, t); gl.texStorage2D(gl.TEXTURE_CUBE_MAP, m, gl.RGBA8, c, c); gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
  s.fMT = fbo(); { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, D, MT, MT); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_CUBE_MAP_POSITIVE_X, s.tMT, 0); du('môi trường'); } tk.boNho += MT * MT * 72;
  s.coAO = (q_('ao') ?? (NHE ? '0' : '1')) !== '0'; tk.boNho += w * h * 8 * Math.max(1, s.msaa) + w * h * 12 + w * h * 2 + BONG * BONG * 4 * 6;
}

// ───────────────────────── ảnh môi trường của một cảnh quay ─────────────────────────
const MAT_MT = [[[0, 0, -1], [0, -1, 0], [1, 0, 0]], [[0, 0, 1], [0, -1, 0], [-1, 0, 0]], [[1, 0, 0], [0, 0, 1], [0, 1, 0]], [[1, 0, 0], [0, 0, -1], [0, -1, 0]], [[1, 0, 0], [0, -1, 0], [0, 0, 1]], [[-1, 0, 0], [0, -1, 0], [0, 0, -1]]];     // phải, trên, trước của từng mặt theo quy ước cubemap
/** Chỉ vật tĩnh, lưới thưa, không bóng đổ. Chỉ phụ thuộc cảnh quay nên khung nào vẽ trước cũng ra cùng hình. */
function chupMT(s, P) {
  gl.activeTexture(gl.TEXTURE0 + U.mt); gl.bindTexture(gl.TEXTURE_CUBE_MAP, s.tMT0); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fMT); gl.viewport(0, 0, MT, MT); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.colorMask(true, true, true, true); gl.clearColor(0, 0, 0, 0);
  const A = -(XA + GAN) / (XA - GAN), Z = -2 * XA * GAN / (XA - GAN), w = Math.SQRT1_2;
  MAT_MT.forEach(([R, T, F], f) => {
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_CUBE_MAP_POSITIVE_X + f, s.tMT, 0); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); s.dem = (s.dem || 0) + 1;
    const VP = new Float32Array(16); for (let k = 0; k < 3; k++) { VP[k * 4] = R[k]; VP[k * 4 + 1] = T[k]; VP[k * 4 + 2] = -F[k] * A; VP[k * 4 + 3] = F[k]; } VP[14] = Z;
    const mp = [R, R.map(v => -v), T, T.map(v => -v)].map(a => a.map((v, k) => (v + F[k]) * w)), cs = [], ds = [];
    for (const b of s.vat) { const o = [], c = b.cau; for (let k = 0, q = 0; k < b.so; k++, q += 4) { const x = c[q] - P[0], y = c[q + 1] - P[1], z = c[q + 2] - P[2], r = c[q + 3]; if (mp.some(n => x * n[0] + y * n[1] + z * n[2] < -r)) continue; const d = Math.max(Math.hypot(x, y, z) - r, GAN); if (r / d * MT < 1.5) continue; let l = b.l, j = 0; while (l.lod >= 0 && (l.xaTu ? d > l.xaTu * (r / l.bk) * MT / 3200 : r / d * MT < 120)) { l = s.luoi[l.lod]; j++; } (o[j] ??= { l, a: [] }).a.push(b.dau + k); }
      for (const x of o) if (x) { ds.push({ l: x.l, o: cs.length, n: x.a.length }); for (const v of x.a) cs.push(v); } }
    gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); gl.bufferData(gl.ARRAY_BUFFER, Uint32Array.from(cs.length ? cs : [0]), gl.STREAM_DRAW);
    // nền phẳng cả cây số nằm dưới mặt đường vài phân: vẽ trước rồi xoá độ sâu, vì cắt tam giác quá dài ở sát máy làm sai độ sâu, cỏ đè lên đường
    const nenXa = d => d.l.bk > 300 && d.l.hi[2] < 0 && d.l.hi[2] - d.l.lo[2] < 1; ds.sort((a, b) => nenXa(b) - nenXa(a)); let xoa = false;
    for (const d of ds) for (const g of d.l.doan) { if (g.loai === 'kinh') continue; if (nenXa(d)) xoa = true; else if (xoa) { gl.clear(gl.DEPTH_BUFFER_BIT); xoa = false; } const c = g.ct, u = c.u; gl.useProgram(c.p);
      if (c.dem !== s.dem) { c.dem = s.dem; gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uMat, P); gl.uniform3fv(u.uNang, s.nang); gl.uniform3fv(u.uNangMau, s.nangMau); gl.uniform4fv(u.uBv, [1e7, 0, 0, 1, 1e7, 0, 0, 1, 1e7, 0, 0, 1]); gl.uniform2fv(u.uBz, [1, 1, 1, 1, 1, 1]); gl.uniform3fv(u.uLx, [1, 0, 0]); gl.uniform3fv(u.uLy, [0, 1, 0]);
        gl.uniform4f(u.uSuong, 0, 0, 0, 0); gl.uniform4f(u.uTT, 0, 0, 0, 0); gl.uniform1f(u.uGiay, 0); gl.uniform1i(u.uSoDen, 0); gl.uniform1i(u.uHT, s.hT); gl.uniform1i(u.uSoXe, 0); gl.uniform1f(u.uCoMT, 0); if (u.uSoBD !== undefined) gl.uniform1i(u.uSoBD, 0); }
      if (g.anh && s.anh[g.anh]) { gl.activeTexture(gl.TEXTURE0 + U.anh); gl.bindTexture(gl.TEXTURE_2D, s.anh[g.anh]); } datGio(c, d.l.gio); gl.bindVertexArray(d.l.vao); gl.vertexAttribIPointer(4, 1, gl.UNSIGNED_INT, 4, d.o * 4); gl.drawElementsInstanced(gl.TRIANGLES, g.so, gl.UNSIGNED_INT, (d.l.c0 + g.dau) * 4, d.n); }
    const c = s.ctTroi; gl.useProgram(c.p); gl.uniform3fv(c.u.uR, R); gl.uniform3fv(c.u.uT, T); gl.uniform3fv(c.u.uS, F.map(v => -v)); gl.bindVertexArray(s.vaoRong); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthMask(true); });
  gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0 + U.mt); gl.bindTexture(gl.TEXTURE_CUBE_MAP, s.tMT); gl.generateMipmap(gl.TEXTURE_CUBE_MAP);
}

/** Dấu gió của một nhóm vật (bc_chung.py) thành số cho bộ tô; kiểu lạ thì đứng yên. */
const gioCua = g => g && ['la', 'co', 'treo', 'co_bay'].includes(g.kieu) ? [[g.z0, g.z1, g.bien, g.vong || 0], [g.giay || 2.6, g.kieu === 'co_bay' ? 1 : 0]] : null;
function datGio(c, g) { if (!g || c.gio === g) return; c.gio = g; gl.uniform4fv(c.u.uGio, g[0]); gl.uniform2fv(c.u.uGioT, g[1]); }

// ───────────────────────── vẽ một khung ─────────────────────────
function ve(i) {
  const s = S; if (!s) throw new Loi('Chưa nạp cảnh'); if (MAT_NGU || gl.isContextLost()) throw MAT_NGU ||= new Loi(LOI_MAT); i = Math.min(s.N - 1, Math.max(0, i | 0)); const c0 = performance.now();
  const mt = s.canhMT[i], coMT = s.coMT && s.quay[mt] ? 1 : 0; if (coMT) { let k = s.mtKhoa.indexOf(mt); if (k < 0) { k = s.mtCu ^= 1; s.tMT = s.tMTs[k]; chupMT(s, s.quay[mt]); s.mtKhoa[k] = mt; } s.tMT = s.tMTs[k]; gl.activeTexture(gl.TEXTURE0 + U.mt); gl.bindTexture(gl.TEXTURE_CUBE_MAP, s.tMT); }      // giữ hai ảnh: hòa hai cú máy cần cả hai cùng lúc
  // máy quay
  const P = [...s.may.P.subarray(i * 3, i * 3 + 3)], [x, y, z, w] = chuan([...s.may.Q.subarray(i * 4, i * 4 + 4)]), R = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)], T = [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)], B = cheo(R, T);
  const ty = Math.tan(s.may.f[i] / 2), tx = ty * s.w / s.h, A_ = -(XA + GAN) / (XA - GAN), B_ = -2 * XA * GAN / (XA - GAN);
  const VP = new Float32Array(16); for (let k = 0; k < 3; k++) { VP[k * 4] = R[k] / tx; VP[k * 4 + 1] = T[k] / ty; VP[k * 4 + 2] = B[k] * A_; VP[k * 4 + 3] = -B[k]; } VP[14] = B_;
  // mặt phẳng tầm nhìn: hướng vào trong, qua vị trí máy
  const cx = 1 / Math.hypot(1, tx), cy = 1 / Math.hypot(1, ty), mp = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, b]) => { const k = a ? cx : cy, t = a ? tx : ty; return [0, 1, 2].map(j => (R[j] * a + T[j] * b - B[j] * t) * k); });
  // vật động
  let gx = GAN; for (const d of s.dong) { const o = i * 16, M = d.M; d.hien = !(d.an && d.an[i] > .5) && Math.abs(M[o + 15]) > 0; if (!d.hien) continue; d.cau = s.cau(M, o, d.l); if (!(d.cau[3] > 0)) { d.hien = false; continue; } s.ghi(s.itD, d.i - s.hT * 256, M, o, ...(d.mau || [1, 1, 1]), d.mau ? -1 : d.sang ? d.sang[i] : 1); d.ts = d.bd.filter(([, a]) => Math.abs(a[i]) > 1e-4).map(([t, a, ten]) => [t, a[i], ten]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 8);
    if (d.xuong) s.itD.set(d.xuong.subarray(i * d.soX * 12, (i + 1) * d.soX * 12), (d.hX - s.hT) * 4096); }
  gl.activeTexture(gl.TEXTURE0 + U.inst); gl.bindTexture(gl.TEXTURE_2D, s.tInst); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, s.hT, 1024, s.hD, gl.RGBA, gl.FLOAT, s.itD);

  // lập danh sách vẽ cho mọi lượt, đẩy chỉ số bản sao lên một lần
  const cs = []; const pxK = s.h * .5 / ty;
  const gom = (nguon, loc, chon) => { const ds = []; for (const b of nguon) { const bac = []; let gan = 1e9; const c = b.cau; for (let k = 0, q = 0; k < b.so; k++, q += 4) { const r = loc(c[q], c[q + 1], c[q + 2], c[q + 3]); if (r < 0) continue; if (r < gan) gan = r; let l = b.l, j = 0; while (l.lod >= 0 && chon(r, c[q + 3], l)) { l = s.luoi[l.lod]; j++; } (bac[j] ??= { l, g: [] }).g.push(b.dau + k); }
    for (const x of bac) if (x) { ds.push({ l: x.l, o: cs.length, n: x.g.length, gan }); for (const v of x.g) cs.push(v); } } return ds; };
  const gomDong = (loc, bong, chon) => { const ds = [], nh = new Map(); for (const d of s.dong) { if (!d.hien || (bong && !d.bong)) continue; const r = loc(...d.cau); if (r < 0) continue; let l = d.l; for (const x of d.x) { if (!chon(r, d.cau[3], l)) break; l = x; } if (d.ts.length || d.xuong) { ds.push({ l, hX: d.hX, o: cs.length, n: 1, gan: r, ts: l !== d.l ? d.ts.map(([, v, t]) => [l.bdT[t], v]) : d.ts }); cs.push(d.i); } else { let g = nh.get(l); if (!g) nh.set(l, g = { l, ds: [], gan: 1e9 }); g.ds.push(d.i); g.gan = Math.min(g.gan, r); } }
    for (const g of nh.values()) { ds.push({ l: g.l, o: cs.length, n: g.ds.length, gan: g.gan }); for (const v of g.ds) cs.push(v); } return ds; };
  const nhin = (a, b, c, r) => { a -= P[0]; b -= P[1]; c -= P[2]; for (const n of mp) if (a * n[0] + b * n[1] + c * n[2] < -r) return -1; if (a * B[0] + b * B[1] + c * B[2] > r) return -1; const d = Math.max(Math.hypot(a, b, c) - r, GAN); return r / d * pxK < (NHE ? 1.5 : .6) ? -1 : d; };
  // xa_tu tính cho 1080p, góc nhìn dọc khoảng 37 độ, tỉ lệ 1: đổi sang khung hình và cỡ bản sao hiện tại
  const pxL = pxK * (NHE ? .7 : 1), xaLOD = (d, r, l) => l.xaTu ? d > l.xaTu * (r / l.bk) * pxL / 1600 : r / d * pxL < 60;
  // chế độ nhẹ: xa thì thưa sớm hơn, nhưng nhà ngay cạnh máy giữ đủ nét để đọc được biển hiệu
  const chinh = [...gomDong(nhin, false, xaLOD), ...gom(s.vat, nhin, NHE ? (d, r, l) => d > 15 && xaLOD(d * 1.6, r, l) : xaLOD)].sort((a, b) => a.gan - b.gan);
  // ba tầng bóng: tâm nhảy theo ô, tâm và bán kính chỉ phụ thuộc khung hiện tại
  const k2 = tx * tx + ty * ty, Bv = new Float32Array(12), Bz = new Float32Array(6); let veTinh = 0;
  const tang = CHIA.map((f, t) => { const n = t ? CHIA[t - 1] * .9 : GAN, d = Math.min(f, (n + f) / 2 * (1 + k2)); let r = Math.hypot(f - d, f * Math.sqrt(k2)); r = 1.04 ** Math.ceil(Math.log(r) / Math.log(1.04) - 1e-9); const tel = r / TI_BONG, g = tel * BUOC_LUOI, tw = P.map((p, k) => p - B[k] * d);
    const u = [s.lx, s.ly, s.nang].map(v => Math.round(cham(tw, v) / g) * g), c = [0, 1, 2].map(k => s.lx[k] * u[0] + s.ly[k] * u[1] + s.nang[k] * u[2]), co = tel * BONG / 2, H = Math.max(260, r * 1.1), khoa = `${r.toFixed(4)}|${u.map(v => Math.round(v / g))}`; Bv.set([...c, co], t * 4); Bz.set([H, 2 * H], t * 2);
    const m = new Float32Array(16); for (let k = 0; k < 3; k++) { m[k * 4] = s.lx[k] / co; m[k * 4 + 1] = s.ly[k] / co; m[k * 4 + 2] = -s.nang[k] / H; } m[15] = 1;
    const loc = (a, b, e, rr) => { a -= c[0]; b -= c[1]; e -= c[2]; if (rr < tel * 1.2 || Math.abs(a * s.lx[0] + b * s.lx[1] + e * s.lx[2]) > co + rr || Math.abs(a * s.ly[0] + b * s.ly[1] + e * s.ly[2]) > co + rr || Math.abs(a * s.nang[0] + b * s.nang[1] + e * s.nang[2]) > H + rr) return -1; return 1; };
    // chế độ nhẹ bỏ bóng xe ở tầng xa: ở đó mỗi ô bóng rộng nửa mét, không thấy được
    const lodB = (_, rr, l) => l.xaTu ? l.xaTu / 533 * (rr / l.bk) < tel * (NHE ? 5 : t ? 2 : 1.2) : t > 0 && rr / tel < 160;    // gộp đỉnh trong ô rộng 2 texel thì mép lệch khoảng một texel của bản đồ bóng
    const o = { t, c, m, khoa, dong: NHE && t > 1 ? [] : gomDong(loc, true, lodB), tinh: null }; if (s.bong[t].khoa !== khoa) { o.tinh = gom(s.vatBong ??= s.vat.filter(v => v.bong), loc, lodB); veTinh++; } return o; });
  gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); gl.bufferData(gl.ARRAY_BUFFER, Uint32Array.from(cs.length ? cs : [0]), gl.STREAM_DRAW);

  // lượt vẽ
  let lenh = 0, tg = 0, vaoNay = null, ctNay = null; s.dem = (s.dem || 0) + 1;
  const dungVao = v => { if (v !== vaoNay) gl.bindVertexArray(vaoNay = v); }, datBD = (c, ts, hX) => { if (hX && c.u.uHX !== undefined) gl.uniform1i(c.u.uHX, hX); if (c.u.uSoBD === undefined) return; gl.uniform1i(c.u.uSoBD, ts ? ts.length : 0); if (ts?.length) gl.uniform2fv(c.u.uTS, ts.flatMap(([t, v]) => [t, v])); };
  const veDoan = (d, dau, so) => { gl.vertexAttribIPointer(4, 1, gl.UNSIGNED_INT, 4, d.o * 4); gl.drawElementsInstanced(gl.TRIANGLES, so, gl.UNSIGNED_INT, (d.l.c0 + dau) * 4, d.n); lenh++; tg += so / 3 * d.n; };
  const veBong = (ds, m, c) => { for (const d of ds) { if (!d.l.soBong) continue; const ct = d.l.ctBong; if (ct !== ctNay || ct.bong !== m) { gl.useProgram(ct.p); ctNay = ct; if (ct.bong !== m) { gl.uniformMatrix4fv(ct.u.uVP, false, m); gl.uniform3fv(ct.u.uMat, c); ct.bong = m; } } dungVao(d.l.vao); datBD(ct, d.ts, d.hX); veDoan(d, 0, d.l.soBong); } };
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.colorMask(true, true, true, true); gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst);
  // gỡ các bản đồ sẽ ghi khỏi điểm lấy mẫu là không cần: bộ tô bóng không đọc chúng
  gl.viewport(0, 0, BONG, BONG); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2);
  for (const o of tang) { const b = s.bong[o.t]; if (o.tinh) { gl.bindFramebuffer(gl.FRAMEBUFFER, b.tinh); gl.clear(gl.DEPTH_BUFFER_BIT); veBong(o.tinh, o.m, o.c); b.khoa = o.khoa; } else if (!o.dong.length && !b.co) continue;     // không gì đổi so với khung trước
    b.co = o.dong.length; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, b.tinh); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, b.song); gl.blitFramebuffer(0, 0, BONG, BONG, 0, 0, BONG, BONG, gl.DEPTH_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, b.song); veBong(o.dong, o.m, o.c); }
  gl.disable(gl.POLYGON_OFFSET_FILL); tk.tamGiacBong = Math.round(tg); tk.cpuBong = (tk.cpuBong || 0) + performance.now() - c0;

  const xe = []; for (const d of s.dong.filter(d => d.hien && d.l.gam && Math.hypot(d.cau[0] - P[0], d.cau[1] - P[1], d.cau[2] - P[2]) < 90).sort((a, b) => b.cau[3] - a.cau[3]).slice(0, 8)) { const o = i * 16, M = d.M, { lo, hi } = d.l, truc = k => [M[o + k * 4], M[o + k * 4 + 1], M[o + k * 4 + 2]], X = truc(0), Y = truc(1), Z = truc(2), dx = Math.hypot(...X), dy = Math.hypot(...Y);
    if (Z[2] < .7 * Math.hypot(...Z)) continue; const c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]; xe.push(...[0, 1, 2].map(k => X[k] * c[0] + Y[k] * c[1] + Z[k] * c[2] + M[o + 12 + k]), (hi[0] - lo[0]) / 2 * dx, ...X.map(v => v / dx), (hi[1] - lo[1]) / 2 * dy, ...Y.map(v => v / dy), 0); }
  const den = []; let soDen = 0; for (const d of s.den) { const e = d.manh[i], o = i * 16, M = d.M; if (e < 1e-3 || soDen >= 8) continue; const h = chuan([-M[o + 8], -M[o + 9], -M[o + 10]]), c = Math.cos(d.goc / 2); den.push(M[o + 12], M[o + 13], M[o + 14], c, ...h, c + (1 - c) * Math.max(.02, d.mem), ...d.mau.map(v => v * e / (4 * Math.PI)), 0); soDen++; }
  gl.bindFramebuffer(gl.FRAMEBUFFER, s.fMS); gl.viewport(0, 0, s.w, s.h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const su = s.J.suong;
  const dat = c => { if (c === ctNay && c.dem === s.dem) return; gl.useProgram(c.p); ctNay = c; if (c.dem === s.dem) return; c.dem = s.dem; const u = c.u; gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uMat, P); gl.uniform3fv(u.uNang, s.nang); gl.uniform3fv(u.uNangMau, s.nangMau);
    gl.uniform4fv(u.uBv, Bv); gl.uniform2fv(u.uBz, Bz); gl.uniform3fv(u.uLx, s.lx); gl.uniform3fv(u.uLy, s.ly); gl.uniform4f(u.uSuong, ...(su ? su.mau.slice(0, 3) : [0, 0, 0]), su ? su.toi_da ?? 1 : 0); gl.uniform2f(u.uSuongXa, su?.gan || 0, su?.xa || 1); gl.uniform4f(u.uTT, s.J.thoi_tiet?.uot?.[i] ?? 0, s.J.thoi_tiet?.tuyet?.[i] ?? 0, i / (s.J.fps || 24), 0); gl.uniform1f(u.uGiay, ((s.J.khung_dau || 0) + (s.J.gio ? s.J.gio[i] : i)) / (s.J.fps || 24)); gl.uniform1i(u.uSoDen, soDen); if (soDen) gl.uniform4fv(u.uDen, den); gl.uniform1i(u.uHT, s.hTinh); gl.uniform1f(u.uCoMT, coMT); gl.uniform1i(u.uSoXe, xe.length / 12); if (xe.length) gl.uniform4fv(u.uXe, xe); };
  for (const lop of ['nen', 'khac']) for (const d of chinh) for (const g of d.l.doan) { if (g.loai === 'kinh' || (g.loai === 'nen') !== (lop === 'nen')) continue; dat(g.ct); if (g.anh && s.anh[g.anh]) { gl.activeTexture(gl.TEXTURE0 + U.anh); gl.bindTexture(gl.TEXTURE_2D, s.anh[g.anh]); } dungVao(d.l.vao); datBD(g.ct, d.ts, d.hX); datGio(g.ct, d.l.gio); veDoan(d, g.dau, g.so); }
  // lông: các lớp vỏ, bớt lớp theo cỡ trên màn hình
  for (const f of s.long) { if (!f.d.hien) continue; const r = nhin(...f.d.cau); if (r < 0) continue; const px = f.d.cau[3] / Math.max(r, .5) * pxK, dl = f.l.daiLong * pxK / Math.max(r, .5), n = Math.round(Math.max(NHE ? 4 : 5, Math.min(NHE ? 5 : 32, dl / 2))), c = f.l.ctLong; if (px < 9 || !f.l.soLong) continue;
    dat(c); dungVao(f.l.vaoLong); gl.vertexAttribI4ui(4, f.d.i, 0, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, f.l.ibLong); datBD(c, f.d.l === f.l ? f.d.ts : null, f.d.hX); gl.uniform1f(c.u.uSoLop, n); gl.colorMask(true, true, true, false); if (s.msaa) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
    gl.drawElementsInstanced(gl.TRIANGLES, f.l.soLong, gl.UNSIGNED_INT, 0, n); lenh++; tg += f.l.soLong / 3 * n; gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.colorMask(true, true, true, true); }
  // trời ở sau cùng, chỉ tô chỗ trống
  { const c = s.ctTroi; gl.useProgram(c.p); ctNay = null; gl.uniform3fv(c.u.uR, R.map(v => v * tx)); gl.uniform3fv(c.u.uT, T.map(v => v * ty)); gl.uniform3fv(c.u.uS, B); gl.uniform4fv(c.u.uPhang, s.phang ?? [0, 0, 0, 0]); dungVao(s.vaoRong); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, 3); lenh++; }
  gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE);
  for (let k = chinh.length - 1; k >= 0; k--) { const d = chinh[k]; for (const g of d.l.doan) if (g.loai === 'kinh') { dat(g.ct); dungVao(d.l.vao); gl.bindBuffer(gl.ARRAY_BUFFER, s.bInst); datBD(g.ct, d.ts, d.hX); datGio(g.ct, d.l.gio); veDoan(d, g.dau, g.so); } }
  gl.disable(gl.BLEND); gl.depthMask(true); gl.disable(gl.DEPTH_TEST); dungVao(s.vaoRong);
  // giải MSAA, tối khe, ghép
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, s.fMS); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, s.fGiai); gl.blitFramebuffer(0, 0, s.w, s.h, 0, 0, s.w, s.h, gl.COLOR_BUFFER_BIT, gl.NEAREST); if (s.coAO || s.hu) gl.blitFramebuffer(0, 0, s.w, s.h, 0, 0, s.w, s.h, gl.DEPTH_BUFFER_BIT, gl.NEAREST);
  gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
  const gan = (u, t) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t); }; gan(U.mau, s.tMau); gan(U.sau, s.tSau);
  if (s.coAO) { gl.viewport(0, 0, s.w2, s.h2); gan(U.ao, null); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fAO); gl.useProgram(s.ctAO.p); gl.uniform4f(s.ctAO.u.uCh, tx, ty, A_, B_); gl.uniform2f(s.ctAO.u.uCo, s.w, s.h); gl.drawArrays(gl.TRIANGLES, 0, 3); gan(U.ao, s.tAO1); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fAO2); gl.useProgram(s.ctMo.p); gl.drawArrays(gl.TRIANGLES, 0, 3); }
  gan(U.ao, s.tAO2); gl.viewport(0, 0, s.w, s.h); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fRa); gl.useProgram(s.ctGhep.p); gl.uniform1f(s.ctGhep.u.uCoAO, s.coAO ? 1 : 0); gl.drawArrays(gl.TRIANGLES, 0, 3); gan(U.mau, null); gan(U.sau, null);
  if (s.hu) { const [a, b] = s.hu.ve(i, { VP, P, R, T, B, tx, ty, A: A_, B_ }); lenh += a; tg += b; } gl.bindVertexArray(null);
  if (!s.kiem) { s.kiem = true; const e = gl.getError(); if (e) { if (s.coAO) { s.coAO = false; console.warn('Tắt tối khe vì lỗi WebGL', e); for (const b of s.bong) b.khoa = ''; s.kiem = false; return ve(i); } if (s.hu) { boHieuUng(s, `lỗi WebGL ${e}`); for (const b of s.bong) b.khoa = ''; s.kiem = false; return ve(i); } throw new Loi(`Lỗi WebGL ${e} khi vẽ khung đầu.`); } }
  tk.lenhVe = lenh; tk.tamGiacVe = Math.round(tg); tk.tongTG = (tk.tongTG || 0) + tg; tk.tongTGBong = (tk.tongTGBong || 0) + tk.tamGiacBong; tk.tangVeLai = (tk.tangVeLai || 0) + veTinh; tk.soVe = (tk.soVe || 0) + 1; tk.cpuVe = (tk.cpuVe || 0) + performance.now() - c0;
}
/** Vẽ khung i lên canvas (hàm đồng bộ, để xem thử). */
function veLen(i) { ve(i); const { w, h } = S; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, S.fRa); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
/** Card không chạy được phần hiệu ứng: vẽ phim không hiệu ứng còn hơn hỏng cả phim. */
function boHieuUng(s, e) { s.hu = null; tk.matHieuUng = String(e?.message || e).slice(0, 300); console.warn('Bỏ hiệu ứng:', tk.matHieuUng); while (gl.getError() && !gl.isContextLost()); }
function thong_tin() { return { ...tk, boNhoMB: Math.round(tk.boNho / 1048576), cpuMoiKhung: tk.soVe ? +(tk.cpuVe / tk.soVe).toFixed(2) : null, tamGiacTB: tk.soVe ? Math.round(tk.tongTG / tk.soVe) : null, tamGiacBongTB: tk.soVe ? Math.round(tk.tongTGBong / tk.soVe) : null, rong: S?.w, cao: S?.h, msaa: S?.msaa, ao: S?.coAO }; }
function anh(i) { veLen(i); return cv.toDataURL('image/png'); }

/** Ảnh PNG chỉ có nhân vật: vẽ lại khung i trên nền đen rồi nền trắng, hai ảnh lệch nhau bao nhiêu là chỗ đó trong bấy nhiêu. Cắt sát, cạnh dài tối đa canh. */
async function tachNen(i, canh = 512) {
  const s = S, { w, h, vat, dong, hu } = s, la = b => b.l.m.ten !== 'San', lay = muc => { s.phang = [muc, muc, muc, 1]; ve(i); const a = new Uint8Array(w * h * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, s.fRa); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; };
  let den, trang; try { s.vat = vat.filter(la); s.dong = dong.filter(la); s.hu = null; den = lay(0); trang = lay(1); } finally { Object.assign(s, { vat, dong, hu, phang: null }); }
  const ra = new ImageData(w, h), d = ra.data; let x0 = w, x1 = -1, y0 = h, y1 = -1;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = ((h - 1 - y) * w + x) * 4, o = (y * w + x) * 4, a = Math.max(0, Math.min(255, 255 - Math.round((trang[p] + trang[p + 1] + trang[p + 2] - den[p] - den[p + 1] - den[p + 2]) / 3))); if (a < 8) continue;
    for (let k = 0; k < 3; k++) d[o + k] = Math.min(255, den[p + k] * 255 / a); d[o + 3] = a; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 < 0) return null; const r = x1 - x0 + 1, c = y1 - y0 + 1, k = Math.min(1, canh / Math.max(r, c)), vai = (rong, cao) => Object.assign(document.createElement('canvas'), { width: rong, height: cao }), to = vai(r, c), nho = vai(Math.round(r * k), Math.round(c * k));
  to.getContext('2d').putImageData(ra, -x0, -y0); const g = nho.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(to, 0, 0, nho.width, nho.height); return new Promise(x => nho.toBlob(x, 'image/png'));
}

// ───────────────────────── xuất: đọc điểm ảnh qua PBO, không chờ card ─────────────────────────
const nghi = ms => new Promise(r => setTimeout(r, ms));
/** Phim có hiệu ứng hoặc nhiều đoạn (phim.json): hình cần cho khung i, nạp đoạn khi tới lượt. Trả về khung đệm chứa hình đã ghép. */
class Ghep {
  constructor(p, H) { Object.assign(this, { p, H, dang: -1, cat: new Map(), luc: performance.now() }); const { rong: w, cao: h } = p; if (!gl) moGL();
    const max = gl.getParameter(gl.MAX_RENDERBUFFER_SIZE); if (Math.max(w, h) > max) throw new Loi(`Card đồ họa chỉ vẽ được tới ${max} điểm.`);
    const buf = (W, H_, loc) => { const t = tex2D(U.ao, gl.RGBA8, W, H_, 0, 0, null, loc), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      const l = gl.getError(); if (l || gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Loi(l === gl.OUT_OF_MEMORY ? 'Card đồ họa hết bộ nhớ khi hòa hai cảnh.' : 'Card đồ họa không tạo được bộ đệm chuyển cảnh.'); return { t, f, w: W, h: H_ }; };
    this.ra = buf(w, h); this.buf = buf; this.vao = gl.createVertexArray(); }
  /** Báo app là trang còn sống khi lâu chưa có khung gửi đi, không thì máy chậm bị coi là treo. */
  async nhip() { if (performance.now() - this.luc > 2000) { await (await fetch('/nhip', { method: 'POST', headers: this.H })).arrayBuffer(); this.luc = performance.now(); } }
  async doan(d, tu, den) {
    if (this.dang === d) return; const p = this.p;
    await nap(p.doan[d] ? `/${p.doan[d]}/` : '/', this.H, { rong: p.rong, cao: p.cao }); this.dang = d; this.kiem = false; await this.nhip(); this.cu = this.cu2 = null;      // đổi đoạn thì mọi bộ đệm cấp sau lần nạp trước đã được trả
    await this.chep(d, tu, den);
  }
  /** Hình của đoạn d còn cần sau khi đã đổi đoạn: chép về bộ nhớ máy. Quá nhiều (4K) thì chép cỡ nhỏ hơn một chút. */
  async chep(d, tu, den) {
    const p = this.p, can = []; let du = 0; for (let i = tu; i < den; i++) { const a = p.hinh[i][2]?.a; if (a && a[0] === d && p.hinh[i][0] !== d) { du++; if (!this.chi || this.chi.has(i)) can.push(a[1]); } }      // chi: trang này chỉ vẽ một số khung (vẽ xen kẽ cùng trang khác), cỡ chép vẫn tính theo cả chỗ hòa để hình giống nhau
    if (!can.length) return;
    const k = Math.min(1, Math.sqrt(6e8 / (du * p.rong * p.cao * 4))), w = Math.max(2, Math.round(p.rong * k)), h = Math.max(2, Math.round(p.cao * k)), b = this.buf(w, h), dem = [];
    for (const f of can) { ve(f); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, S.fRa); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, b.f); gl.blitFramebuffer(0, 0, p.rong, p.cao, 0, 0, w, h, gl.COLOR_BUFFER_BIT, k < 1 ? gl.LINEAR : gl.NEAREST);
      const o = new Uint8Array(w * h * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.pixelStorei(gl.PACK_ALIGNMENT, 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, o); dem.push([f, { o, w, h }]); await this.nhip(); }
    for (const [f, o] of dem) this.cat.set(`${d}/${f}`, o);
  }
  async khung(i, tu, den) {
    const [d, f, e] = this.p.hinh[i], a = e?.a;
    if (a && a[0] !== d && !this.cat.has(`${a[0]}/${a[1]}`)) { if (this.dang === a[0]) await this.chep(a[0], tu, den); else await this.doan(a[0], tu, den); }      // chỉ vẽ vài khung: khung này nằm giữa chỗ hòa hai đoạn, đoạn trước có khi đang mở sẵn
    await this.doan(d, tu, den); if (!e) { ve(f); return S.fRa; }
    let A = null; const { rong: w, cao: h } = this.p;
    if (a && a[0] === d) { ve(a[1]); this.cu ??= this.buf(w, h, gl.LINEAR); A = this.cu.t; gl.bindFramebuffer(gl.READ_FRAMEBUFFER, S.fRa); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.cu.f); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
    else if (a) { const o = this.cat.get(`${a[0]}/${a[1]}`); this.cat.delete(`${a[0]}/${a[1]}`); if (!this.cu2) this.cu2 = gl.createTexture(); A = this.cu2; gl.activeTexture(gl.TEXTURE0 + U.ao); gl.bindTexture(gl.TEXTURE_2D, A); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, o.w, o.h, 0, gl.RGBA, gl.UNSIGNED_BYTE, o.o);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); }
    ve(f); veHieu(e, S.tRa, A, this.ra.f, w, h, S.vaoRong);
    if (!this.kiem) { this.kiem = true; const l = gl.getError(); if (l) throw new Loi(`Lỗi WebGL ${l} khi tô chuyển cảnh.`); }
    return this.ra.f;
  }
}
/** Tô một hiệu ứng từ ảnh mới M và ảnh cũ A vào khung đệm ra. */
function veHieu(e, M, A, ra, w, h, vao) {
  const c = kiemCT(dungCT(VS_PHU.replace('UZ', '0.'), FS_HIEU)), v = [...e.v]; while (v.length < 7) v.push(0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, ra); gl.viewport(0, 0, w, h); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.colorMask(true, true, true, true); gl.useProgram(c.p); gl.bindVertexArray(vao);
  gl.activeTexture(gl.TEXTURE0 + U.mau); gl.bindTexture(gl.TEXTURE_2D, M); gl.activeTexture(gl.TEXTURE0 + U.ao); gl.bindTexture(gl.TEXTURE_2D, A);
  gl.uniform1i(c.u.uKieu, SO_HIEU[e.k]); gl.uniform1fv(c.u.uV, v); gl.uniform3fv(c.u.uM, e.mau.flat()); gl.uniform2f(c.u.uCo, w, h); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.activeTexture(gl.TEXTURE0 + U.mau); gl.bindTexture(gl.TEXTURE_2D, null); gl.activeTexture(gl.TEXTURE0 + U.ao); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindVertexArray(null);
}
/** Để thử: tô hiệu ứng lên hai ảnh cho sẵn (Uint8Array RGBA, hàng đầu ở dưới), trả về ảnh cùng dạng. */
function thuHieu(e, w, h, moi, cu) {
  if (!gl) moGL(); const nap2 = (dv, o) => tex2D(dv, gl.RGBA8, w, h, gl.RGBA, gl.UNSIGNED_BYTE, o), M = nap2(U.mau, moi), A = cu ? nap2(U.ao, cu) : null, t = tex2D(U.ao, gl.RGBA8, w, h, 0, 0, null), f = gl.createFramebuffer(), v = gl.createVertexArray(), o = new Uint8Array(w * h * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); veHieu(e, M, A, f, w, h, v); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, o);
  for (const x of [M, A, t]) gl.deleteTexture(x); gl.deleteFramebuffer(f); gl.deleteVertexArray(v); const l = gl.getError(); if (l) throw new Loi(`Lỗi WebGL ${l} khi tô hiệu ứng.`); return o;
}
async function xuat(viec, tu = 0, den = null, ds = null, coPhim = false) {   // ds: chỉ vẽ những khung trong danh sách, cho bảng phân cảnh
  const H = { 'x-viec': viec }, gui = async (d, body, h = {}) => { const r = await fetch(d, { method: 'POST', body, headers: { ...H, ...h } }); if (!r.ok) throw new Loi(`Máy chủ từ chối ${d} (${r.status})`); await r.arrayBuffer(); };
  let G = null, s; if (coPhim) { const r = await fetch('/phim.json', { headers: H, cache: 'no-store' }); if (!r.ok) throw new Loi(`Không tải được phim.json (${r.status})`); const p = await r.json(); G = new Ghep(p, H); s = { w: p.rong, h: p.cao, N: p.hinh.length }; if (ds) G.chi = new Set(ds); } else { await nap('/', H); s = S; }
  const co = s.w * s.h * 4, IT = q_('it') === '1', SO = IT ? 2 : 4, GUI = IT ? 1 : 3; den = Math.min(den ?? s.N, s.N); const ro = [], cho = [], dangGui = new Set(); let hong = null, daGui = 0; const DON = q_('don') === '0' ? Infinity : q_('don') === '1' ? 0 : 128e6, t0 = performance.now(); let tDoc = 0, tCho = 0;
  for (let k = 0; k < SO; k++) { const b = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b); gl.bufferData(gl.PIXEL_PACK_BUFFER, co, gl.STREAM_READ); ro.push(b); } gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); const dem = new Uint8Array(co);
  const lay = async () => { const { b, f, i } = cho.shift(); const a = performance.now();
    for (;;) { if (MAT_NGU || gl.isContextLost()) throw MAT_NGU || new Loi(LOI_MAT); const r = gl.clientWaitSync(f, 0, 0); if (r === gl.ALREADY_SIGNALED || r === gl.CONDITION_SATISFIED) break; if (r === gl.WAIT_FAILED) throw new Loi('Card đồ họa không trả kết quả'); if (performance.now() - a > 120000) throw new Loi('Card đồ họa không vẽ xong một khung sau 2 phút'); await nghi(1); }
    tCho += performance.now() - a; gl.deleteSync(f); while (dangGui.size >= GUI) await Promise.race(dangGui); if (hong) throw hong;
    const c = performance.now(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b); gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, dem); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); if (gl.isContextLost()) throw MAT_NGU || new Loi(LOI_MAT); ro.push(b); const p = gui('/khung/' + i, dem, { 'x-lat': '1', 'content-type': 'application/octet-stream' }).catch(e => { hong ??= e; }).finally(() => dangGui.delete(p)); dangGui.add(p); tDoc += performance.now() - c;
    if ((daGui += co) > DON) { daGui = 0; window.gc?.(); } };      // mỗi lần fetch chép riêng cả khung; phim nhiều đoạn thì trình duyệt để dồn mãi không dọn, 4K là 33 MB một khung
  for (let j = 0, i; (i = ds ? ds[j] : tu + j) < den; j++) { if (!ro.length) await lay(); let f = s.fRa; if (G) f = await G.khung(i, ds ? i : tu, ds ? ds.at(-1) + 1 : den); else ve(i); const b = ro.shift(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, b); gl.pixelStorei(gl.PACK_ALIGNMENT, 4); gl.readPixels(0, 0, s.w, s.h, gl.RGBA, gl.UNSIGNED_BYTE, 0); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); cho.push({ b, i, f: gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) }); gl.flush();
    if (q_('trong')) try { const a = await tachNen(i); if (a) await gui('/trong', a); } catch (e) { console.warn('Không tách được nền:', e); } }
  while (cho.length) await lay(); await Promise.all(dangGui); if (hong) throw hong; const n = ds ? ds.length : Math.max(1, den - tu); Object.assign(tk, { tongMs: Math.round(performance.now() - t0), msMoiKhung: +((performance.now() - t0) / n).toFixed(1), choCard: +(tCho / n).toFixed(1), docMs: +(tDoc / n).toFixed(1) });
  await gui('/xong', JSON.stringify(thong_tin()), { 'content-type': 'application/json' });
}
window.NTV = { nap, ve: veLen, thong_tin, anh, xuat, thuHieu };
const q = new URLSearchParams(location.search), viec = q.get('viec');
if (viec) xuat(viec, +(q.get('tu') || 0), q.has('den') ? +q.get('den') : null, q.get('ds')?.split(',').map(Number), q.get('phim') === '1').catch(e => {
  const loi = e instanceof Loi ? e.message : `Máy vẽ nhanh gặp lỗi: ${e?.message || e}`; document.getElementById('tin').textContent = loi; console.error(e);
  fetch('/loi', { method: 'POST', headers: { 'x-viec': viec, 'content-type': 'application/json' }, body: JSON.stringify({ loi, mat: !!(MAT_NGU || gl?.isContextLost()), mayVe: tk.mayVe || null }) }).catch(() => {});
});
})();
