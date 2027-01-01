"""Đo độ che kín: đặt máy ngang tầm người (không nhìn từ dưới lên), đếm phần hình là quần trong hoặc đùi trên lộ ra; đo lún đất; đo chân chọc qua váy."""
import sys, math, json; G, ma, *dt = sys.argv[1:]; sys.path[:0]=[G+'/nguon',G+'/app']
import numpy as np, bpy
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from phim import *
from mathutils.bvhtree import BVHTree; from mathutils import Vector
DT={'xom':dict(nhip=[(0,dict(dang='đứng')),(1,dict(dang='ngồi xổm')),(2.5,dict(dang='ngồi xổm')),(3.5,dict(dang='đứng'))]),'bet':dict(nhip=[(0,dict(dang='đứng')),(1,dict(dang='ngồi bệt')),(2.5,dict(dang='ngồi bệt')),(3.5,dict(dang='đứng'))]),'quy':dict(nhip=[(0,dict(dang='đứng')),(1,dict(dang='quỳ')),(2.5,dict(dang='quỳ')),(3.5,dict(dang='đứng'))]),'quy1':dict(nhip=[(0,dict(dang='đứng')),(1,dict(dang='quỳ một chân')),(2.5,dict(dang='quỳ một chân')),(3.5,dict(dang='đứng'))]),'nhat':'nhặt','ngoi':'ngồi'}
for d in dt:
    p=Phim('phong',giay=5); k=p.dien_vien(ma,s=60,ngang=0); v=DT[d]; k.lam(.3, v if isinstance(v,str) else v['nhip'], **({} if isinstance(v,str) else dict(bpm=60))); p.may_theo(k); p.hoan_tat()
    than=next(o for o in k.xe.children_recursive if o.name.endswith('_than')); ten={g.index:g.name for g in than.vertex_groups}; gq=(k.t.r.get('vay') or {}).get('gau_quan')
    me=than.data; n=len(me.vertices); R=np.zeros(n*3); me.vertices.foreach_get('co',R); R=R.reshape(-1,3); w=np.array([sum(g.weight for g in q.groups if ten[g.group] in('hong','hang_T','hang_P')) for q in me.vertices]); vay=np.array([sum(g.weight for g in q.groups if ten[g.group].startswith(('vay_','phu_ta'))) for q in me.vertices]); da=[i for i,m in enumerate(me.materials) if m.name=='NG_da']
    zh=k.t.r['khop']['hong'][2] if 'khop' in k.t.r else R[:,2].max()*.5
    me.calc_loop_triangles(); TV=np.array([t.vertices[:] for t in me.loop_triangles]); TM=np.array([t.material_index for t in me.loop_triangles]); vm=set(TM[vay[TV].max(1)>.05].tolist()); tz=R[TV][:,:,2].mean(1); tren=k.t.r['khop'].get('vay_0_1',(0,0,zh))[2]
    nhom=(vay[TV].max(1)<.05)&~np.isin(TM,list(vm))&(tz<tren)&(tz>gq+.005)&(w[TV].mean(1)>.5) if gq else np.zeros(len(TV),bool); tu=[]; loi=[]; lun=0; xau=(0,)
    sc=bpy.context.scene
    for f in range(8,112,3):
        sc.frame_set(f+1); dg=bpy.context.evaluated_depsgraph_get(); V=[];F=[];Z=[];b=0
        for o in [than]+[o for o in k.xe.children_recursive if o.type=='MESH' and o is not than and not o.hide_render]:
            e=o.evaluated_get(dg); m=e.to_mesh(); m.calc_loop_triangles(); q=np.zeros(len(m.vertices)*3); m.vertices.foreach_get('co',q); M=np.array(e.matrix_world); q=q.reshape(-1,3)@M[:3,:3].T+M[:3,3]; t=np.zeros(len(m.loop_triangles)*3,int); m.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3); V.append(q);F.append(t+b); Z.append(nhom if o is than and len(t)==len(nhom) else np.zeros(len(t),bool)); b+=len(q); e.to_mesh_clear()
        V=np.concatenate(V);F=np.concatenate(F);Z=np.concatenate(Z); san=p.ven_duong(60,0,0).z if hasattr(p.ven_duong(60,0,0),'z') else 0; lun=min(lun,V[:,2].min()-san)
        T=BVHTree.FromPolygons(V.tolist(),F.tolist()); c=(V.min(0)+V.max(0))/2; cao=V[:,2].max()-san
        for g,cz in [(g,c_) for g in range(0,360,45) for c_ in (.35,1.)]:
            a=math.radians(g); d_=Vector((math.sin(a),math.cos(a),0)); r=Vector((d_.y,-d_.x,0)); tong=hien=0
            if True:
                M0=Vector(c)-d_*3; M0.z=san+cz
                for x in np.linspace(-.5,.5,34):
                    for z in np.linspace(0,cao,34):
                        D=(Vector((c[0],c[1],san+z))+r*x*max(cao,.8)*1.1-M0).normalized(); h=T.ray_cast(M0,D)
                        if h[2] is not None: tong+=1; hien+=bool(Z[h[2]])
            if hien/max(tong,1)>xau[0]: xau=(round(hien/tong,4),f,g,cz)
            if hien/max(tong,1)>.004: loi.append((f,g,cz))
    print('KIN',ma,d,'vùng',int(nhom.sum()),'nhiều nhất (phần hình, khung, góc, điểm)',xau,'số khung-góc vượt 0,4%',len(loi),'tầm mắt:',sum(c_==1. for *_,c_ in loi),'lún cm',round(lun*100,1),flush=True)
