#!/usr/bin/python3
"""Generate the wood-derived biochar specimen. Requires NumPy, SciPy, Pillow and VTK."""
from pathlib import Path
import io
import json
import struct

import numpy as np
from PIL import Image
from scipy import ndimage
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "public" / "models" / "biochar.glb"
STEP = .012
ORIGIN = np.array([-1.92, -.87, -.94])
SIZE = np.array([321, 147, 157])


def local_axes(x, y, z):
    axis_y = .039*np.sin(2.15*x+.7) + .037*x
    axis_z = -.063*np.sin(2*x+.2) + .028*x
    taper = 1+.026*np.cos(2.5*x-.2) - .077*((x+.17)/1.65)**2
    return (y-axis_y)/taper, (z-axis_z)/taper


def end_limits(y, z):
    bundle = .031*np.sin(22*z+9*y+1.3*np.sin(7*y)) + .017*np.sin(54*y-29*z)
    facets = .049*np.tanh(4*np.sin(9*y-5*z+.8)) + .022*np.tanh(4*np.sin(13*z+2*y))
    angle = np.arctan2(y/.49,z/.61)
    fray = .11*np.maximum(0,np.cos(6*angle+.3*np.sin(angle)))**10
    right = 1.25+.29*y/.49-.19*z/.61+bundle+facets+fray
    left = -1.30+.16*y/.49+.19*z/.61-bundle*.7-.044*np.sin(10*z+5*y)-fray*.8
    return left, right


def build_field():
    axes = [(ORIGIN[i]+np.arange(SIZE[i],dtype=np.float32)*STEP).astype('f4') for i in range(3)]
    x,y,z = np.meshgrid(*axes,indexing='ij',sparse=True)
    ly,lz = local_axes(x,y,z)
    angle = np.arctan2(ly/.49,lz/.61)
    radius = np.hypot(ly,lz)
    outer = ((np.abs(ly/.49)**2.7+np.abs(lz/.61)**2.7)**(1/2.7)-1)*.5
    warp = (angle+.048*np.sin(2.5*x+2*angle)+.019*np.sin(5*x-angle)
            +.044*np.sin(5*angle-x)+.019*np.sin(11*angle+.6*x))
    # The retained bark has longitudinal furrows of several scales.
    outer -= .046*np.cos(3*angle+.9)+.028*np.sin(5*angle-2.5*x)+.021*np.cos(8*angle+.9*x)
    outer += (.028+.010*np.sin(5*warp+.8*x))*np.maximum(np.cos(15*warp+.7*np.sin(3*warp)),0)**8
    outer += .019*np.maximum(np.cos(34*warp+3*np.sin(4*warp)),0)**12
    outer += .007*np.sin(64*warp+.55*np.sin(10*x+4*warp))
    # Cleavage exposes an angular face between two torn lips.
    cut = .80*ly+.44*lz-(.434+.029*np.sin(2.6*x)+.036*x)
    cut += .012*np.sin(42*lz+3.8*ly+.9*np.sin(2*x+7*lz))+.006*np.sin(96*lz+1.3*x)
    cut += .028*np.tanh(4*np.sin(16*lz+1.5*x))
    outer = np.maximum(outer,cut)
    chips = [(-.78,.54,.28,.30,.065),(.2,.66,.68,.24,.045),(.31,.55,2.4,.32,.052),
             (-.43,.75,-.52,.21,.076),(.83,.48,1.4,.39,.072),(-1.15,.33,-2.03,.26,.060),
             (.9,.47,-.35,.22,.082),(-.19,.76,-1.72,.29,.053)]
    for center,width,phase,length,depth in chips:
        bump = np.clip(1-np.abs((x-center)/width),0,1)
        spread = np.arctan2(np.sin(angle-phase),np.cos(angle-phase))
        outer += depth*np.minimum(bump,np.clip(1-np.abs(spread)/length,0,1))
    left,right = end_limits(ly,lz)
    cut_ends = np.maximum(left-x,x-right)
    d = (np.maximum(outer,cut_ends)+np.maximum(.065-np.abs(outer-cut_ends),0)**2/.26).astype('f4')
    # Shallow bark checks and deep radial shrinkage cracks.
    for loc, phase in [(-.91,.2),(-.37,1.8),(.48,3.6),(1.09,4.8)]:
        line = loc+.15*np.sin(angle+phase)+.047*np.sin(5*angle+phase)
        skin = outer+.028+.032*np.sin(3*angle+phase)+.016*np.cos(7*angle-phase)
        d = np.maximum(d,np.minimum(.012-np.abs(x-line),skin))
    splits = [(.94,.035,-.26,1,.035),(-1.66,.095,.00,1,.024),(2.71,.15,.35,1,.030),
              (-.54,.20,.78,1,.023),(2.15,.10,-.26,-1,.035),(-2.6,.15,-.51,-1,.021)]
    for ang,depth,start,direction,width in splits:
        a = ang+.085*np.sin(2.6*x+ang)+.09*np.sin(9*radius+ang)
        perp,along = ly*np.cos(a)-lz*np.sin(a),ly*np.sin(a)+lz*np.cos(a)
        length = direction*(x-start)
        opening = width*(.20+np.clip(length,0,1.4)*.70+np.clip((radius-.18)*2.2,0,.9))
        d = np.maximum(d,np.minimum(np.minimum(opening-np.abs(perp),along-depth),length))
    # Vascular lumens occur singly and in pairs on growth rings. Their walls
    # are geometry, so the open vessels remain visible on close inspection.
    rng = np.random.default_rng(711)
    centers = []
    for r0,count in [(.108,4),(.212,8),(.315,14),(.421,17),(.515,16),(.606,10)]:
        phase = rng.uniform(0,2*np.pi)
        for j in range(count):
            a = phase+2*np.pi*j/count+rng.uniform(-.075,.075)
            r = r0+rng.uniform(-.019,.019)
            yy,zz = -.13+r*.8*np.sin(a),-.16+r*1.13*np.cos(a)
            if (np.abs(yy/.49)**2.7+np.abs(zz/.61)**2.7)**(1/2.7)>.87:
                continue
            ry = rng.uniform(.018,.041)
            rz = ry*rng.uniform(.66,1.20)
            centers.append((yy,zz,ry,rz))
            if rng.random()<.25:
                centers.append((yy+ry*1.55,zz+rz*.45,ry*.47,rz*.5))
    for j,(yy,zz,ry,rz) in enumerate(centers):
        ys,zs = np.where(np.abs(axes[1]-yy)<ry+.14)[0],np.where(np.abs(axes[2]-zz)<rz+.17)[0]
        if not len(ys) or not len(zs):
            continue
        sy,sz = slice(ys[0],ys[-1]+1),slice(zs[0],zs[-1]+1)
        py,pz = local_axes(x,y[:,sy,:],z[:,:,sz])
        dy,dz = .007*np.sin(3*x+j)+.003*np.sin(9*x+j*2),.006*np.sin(2.7*x-j)
        lumen = (1+.12*np.sin(5.3*x+j*3)-np.hypot((py-yy-dy)/ry,(pz-zz-dz)/rz))*min(ry,rz)
        if j%11:
            mouth = np.maximum(x-(.35+.48*np.sin(j*20)),-.51-x+.28*np.cos(j))
            lumen = np.minimum(lumen,mouth)
        d[:,sy,sz] = np.maximum(d[:,sy,sz],lumen)
    return d


def isosurface(field):
    image=vtk.vtkImageData()
    image.SetDimensions(*map(int,SIZE))
    image.SetOrigin(*ORIGIN)
    image.SetSpacing(STEP,STEP,STEP)
    image.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(field.ravel(order='F')),deep=False))
    surf=vtk.vtkFlyingEdges3D()
    surf.SetInputData(image)
    surf.SetValue(0,0)
    surf.ComputeNormalsOff()
    surf.Update()
    dec=vtk.vtkQuadricDecimation()
    dec.SetInputConnection(surf.GetOutputPort())
    dec.SetTargetReduction(1-46500/surf.GetOutput().GetNumberOfPolys())
    dec.VolumePreservationOn()
    dec.Update()
    out=dec.GetOutput()
    v=vtk_to_numpy(out.GetPoints().GetData()).copy()
    f=vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3)[:,::-1].copy()
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    n=np.zeros_like(v)
    for k in range(3):
        np.add.at(n,f[:,k],fn)
    n/=np.maximum(1e-8,np.linalg.norm(n,axis=1,keepdims=True))
    fn/=np.maximum(1e-8,np.linalg.norm(fn,axis=1,keepdims=True))
    return v,f,n,fn


def ambient_occlusion(field, v, n):
    coords=((v-ORIGIN)/STEP).T
    ref=np.zeros_like(n)
    ref[:,1]=1
    ref[np.abs(n[:,1])>.88]=[0,0,1]
    tangent=np.cross(ref,n)
    tangent/=np.maximum(.0001,np.linalg.norm(tangent,axis=1,keepdims=True))
    bi=np.cross(n,tangent)
    occ=np.zeros(len(v))
    for i in range(16):
        z,phi=(i+.5)/16,i*2.399963
        h=np.array([np.cos(phi)*np.sqrt(1-z*z),z,np.sin(phi)*np.sqrt(1-z*z)],dtype='f4')
        direction=h[0]*tangent+h[1]*n+h[2]*bi
        blocked=np.zeros(len(v))
        for distance,amount in [(.020,.74),(.043,.82),(.085,.72),(.17,.65),(.32,.52)]:
            sample=ndimage.map_coordinates(field,coords+n.T*.42+direction.T*(distance/STEP),
                                             order=1,mode='constant',cval=1)
            blocked=np.maximum(blocked,np.clip(-sample/.009,0,1)*amount)
        occ+=blocked
    return 1-occ/16


def noise(h,w,ny,nx,rng):
    small=rng.standard_normal((ny+2,nx+2)).astype('f4')
    y,x=np.mgrid[.5:ny+.5:complex(h),.5:nx+.5:complex(w)]
    val=ndimage.map_coordinates(small,[y,x],order=3,mode='wrap')
    return (val-val.mean())/max(.001,val.std())


def make_textures():
    rng=np.random.default_rng(73)
    w,h,sw=1280,1024,872
    row,col=np.mgrid[0:h,0:sw]
    warp=2*noise(h,sw,19,5,rng)+1.4*noise(h,sw,64,11,rng)
    grain=row+warp+4.2*np.sin(col/190+row/85)
    wide,long=noise(h,sw,42,7,rng),noise(h,sw,148,18,rng)
    fibre,mottled=noise(h,sw,490,48,rng),noise(h,sw,85,83,rng)
    pin=rng.standard_normal((h,sw)).astype('f4')
    grooves=(.5+.5*np.cos(grain*.166+2.2*np.sin(grain*.029)))**12
    threads=(.5+.5*np.sin(grain*1.18+long*.7))**9
    fractured=np.ones((h,sw),dtype='f4')
    for j in range(9):
        path=(j+.3)*sw/8+19*np.sin(row*.017+j)+5*np.sin(row*.05+j*2)
        active=np.clip(.1+np.cos(row/h*5.7+j)*.65+wide*.2,0,1)
        fractured=np.minimum(fractured,1-active*np.exp(-((col-path)/1.20)**2))
    side_h=2.70*wide+1.45*long+.72*fibre-5.8*grooves+.70*threads+.31*pin+(fractured-1)*5
    ash=np.clip(wide*.61+long*.35-.30,0,1)
    side=(50+5.4*wide+5.6*long+4.1*fibre+3.6*mottled+2.1*pin-15*grooves+7*threads+ash*19)*(.67+.33*fractured)
    cw=w-sw
    row,col=np.mgrid[0:h,0:cw]
    yy,zz=(row/h-.5)*1.55,(col/cw-.5)*1.78
    big,small=noise(h,cw,17,12,rng),noise(h,cw,141,83,rng)
    grain_r=np.hypot((yy+.14)/.80,(zz+.16)/1.13)+big*.0025+.007*np.sin(yy*17+zz*5)
    rings=(.5+.5*np.cos(grain_r*196+.6*np.sin(grain_r*51)))**5
    narrow=(.5+.5*np.cos(grain_r*594+small*.27))**7
    cap_h=1.70*big+.75*small-2*rings+.38*narrow
    cap=64+4*big+3.3*small-8*rings+4*narrow+1.8*rng.normal(size=(h,cw))
    for _ in range(2300):
        cx,cy=rng.integers(0,cw),rng.integers(0,h)
        wx,wy=rng.uniform(.45,1.75),rng.uniform(.8,3.1)
        if rings[cy,cx]<.24 and rng.random()<.62:
            continue
        x0,x1=max(0,cx-6),min(cw,cx+7)
        y0,y1=max(0,cy-10),min(h,cy+11)
        dx,dy=np.meshgrid(np.arange(x0,x1)-cx,np.arange(y0,y1)-cy)
        dots=np.exp(-1.8*((dx/wx)**2+(dy/wy)**2))
        cap[y0:y1,x0:x1]-=dots*rng.uniform(12,30)
        cap_h[y0:y1,x0:x1]-=dots*3.4
    height=np.concatenate([side_h,cap_h],axis=1)
    val=np.clip(np.concatenate([side,cap],axis=1),16,108)
    rgb=np.stack([val+1.8,val+.6,val],axis=2).astype('u1')
    dy,dx=np.gradient(ndimage.gaussian_filter(height,.52))
    normal=np.stack([-dx*.31,dy*.31,np.ones_like(dx)],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    normal=np.rint(127.5*(normal+1)).astype('u1')
    rough=np.clip(185+(67-val)*1.6,119,230).astype('u1')
    orm=np.stack([np.full_like(rough,255),rough,np.full_like(rough,1)],axis=2)
    def jpeg(arr,q):
        buffer=io.BytesIO()
        Image.fromarray(arr).save(buffer,format='JPEG',quality=q,subsampling=0,optimize=True)
        return buffer.getvalue()
    return [jpeg(rgb,87),jpeg(normal,87),jpeg(orm,76)],sw/w


def write_glb(v,n,f,fn,ao,maps,split):
    x,y,z=v.T
    ly,lz=local_axes(x,y,z)
    lo,hi=end_limits(ly,lz)
    ends=np.minimum(np.abs(x-lo),np.abs(x-hi))<.068
    end_faces=(np.sum(ends[f],axis=1)>=2)&(np.abs(fn[:,0])>.35)
    angle=np.arctan2(ly/.49,lz/.61)/(2*np.pi)+.5
    pos,norm,uv,color,tri=[],[],[],[],[]
    seen={}
    for i,face in enumerate(f):
        cap=bool(end_faces[i])
        wraps=not cap and np.ptp(angle[face])>.5
        for orig in face:
            j=int(orig)
            seam=bool(wraps and angle[j]<.5)
            key=(j,cap,seam)
            if key not in seen:
                seen[key]=len(pos)
                pos.append(v[j]);norm.append(n[j])
                if cap:
                    u=split+(1-split)*np.clip(.5+lz[j]/1.78,.005,.995)
                    t=np.clip(.5+ly[j]/1.55,.005,.995)
                else:
                    u=split*(.018+.964*((x[j]+1.93)/3.86))
                    t=1.0 if seam else .008+.985*angle[j]
                uv.append((u,t))
                tone=round(np.clip(.10+.93*ao[j]**1.63,.14,1)*255)
                color.append([tone,tone,tone,255])
            tri.append(seen[key])
    ca,sa=np.cos(.19),np.sin(.19)
    tilt=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]],dtype='f4')
    pos=np.asarray(pos,'f4')@tilt.T
    norm=np.asarray(norm,'f4')@tilt.T
    low,high=pos.min(axis=0),pos.max(axis=0)
    pos-=(low+high)*.5
    pos*=3.2/(high[0]-low[0])
    tri=np.asarray(tri,'<u2')
    binary=bytearray();views=[];accessors=[]
    def raw(data,target=None):
        binary.extend(bytes((-len(binary))%4))
        start=len(binary);binary.extend(data)
        view={'buffer':0,'byteOffset':start,'byteLength':len(data)}
        if target:
            view['target']=target
        views.append(view)
        return len(views)-1
    def accessor(arr,component,typ,target,bounds=False,normalized=False):
        acc={'bufferView':raw(np.ascontiguousarray(arr).tobytes(),target),'componentType':component,'count':len(arr),'type':typ}
        if bounds:
            acc.update(min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist())
        if normalized:
            acc['normalized']=True
        accessors.append(acc)
        return len(accessors)-1
    at={'POSITION':accessor(pos,5126,'VEC3',34962,True),'NORMAL':accessor(norm,5126,'VEC3',34962),
        'TEXCOORD_0':accessor(np.asarray(uv,'<f4'),5126,'VEC2',34962),
        'COLOR_0':accessor(np.asarray(color,'u1'),5121,'VEC4',34962,normalized=True)}
    idx=accessor(tri,5123,'SCALAR',34963)
    names=['Burnt fibre and end grain','Fibre microrelief','Char roughness']
    imgs=[{'bufferView':raw(blob),'mimeType':'image/jpeg','name':name} for blob,name in zip(maps,names)]
    material={'name':'Ash on woody biochar','normalTexture':{'index':1,'scale':.65},
              'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':1,
                                      'metallicRoughnessTexture':{'index':2}}}
    data={'asset':{'version':'2.0','generator':'Origin Carbon — procedural biochar specimen'},
          'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Woody crop residue biochar','mesh':0}],
          'meshes':[{'name':'Split fibres and vascular channels','primitives':[{'attributes':at,'indices':idx,'material':0}]}],
          'materials':[material],'images':imgs,'textures':[{'source':i,'sampler':0} for i in range(3)],
          'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],
          'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':accessors}
    js=json.dumps(data,separators=(',',':')).encode()
    js+=b' '*((-len(js))%4)
    binary.extend(bytes((-len(binary))%4))
    size=28+len(js)+len(binary)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_bytes(struct.pack('<4sII',b'glTF',2,size)+struct.pack('<I4s',len(js),b'JSON')+js+
                       struct.pack('<I4s',len(binary),b'BIN\0')+binary)
    print(f'{OUTPUT}: {len(pos):,} vertices, {len(tri)//3:,} triangles, {size:,} bytes')


if __name__ == '__main__':
    field=build_field()
    v,f,n,fn=isosurface(field)
    ao=ambient_occlusion(field,v,n)
    maps,split=make_textures()
    write_glb(v,n,f,fn,ao,maps,split)
