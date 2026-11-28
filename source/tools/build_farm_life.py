"""Rebuild Origin Carbon's original PBR scale-model farmers, stock and farmyard.

Run from anywhere with Python 3, NumPy and Pillow. Coordinates follow glTF +Y up.
All meshes, illustrations and textures are generated locally.
"""
import io
import json
import math
import random
import struct
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
TAU=math.tau
rng=random.Random(44803)
PALETTE={
 'plaster':('ddae72','earth'), 'chalk':('e7dfbe','earth'),'clay':('b7764c','earth'),
 'earth':('614635','earth'),'tile':('aa5535','earth'),'tileSun':('be6b40','earth'),
 'tileDark':('8d462e','earth'),'tileRose':('b86447','earth'),'beam':('47362a','wood'),
 'wood':('956e47','wood'),'bamboo':('bea063','wood'),'slat':('af8960','wood'),
 'still':('5e7671','zinc'),'zinc':('9eaaa1','zinc'),'ridge':('73877f','zinc'),
 'steel':('aeb4a8','metal'),'iron':('424844','metal'),'soot':('302e2b','soot'),
 'rust':('a16343','rust'),'red':('c0472e','paint'),'redSide':('963c2a','paint'),
 'ivory':('e6d8aa','paint'),'rubber':('2e302d','rubber'),'tread':('363834','rubber'),
 'green':('667744','leaf'),'leaf':('83924d','leaf'),'sprout':('9ca75e','leaf'),
 'soil':('62503a','earth'),'straw':('d0a753','fiber'),'strawSun':('e4c77c','fiber'),
 'strawShade':('aa853e','fiber'),'twine':('9b7850','fiber'),'sack':('b19a69','cloth'),
 'indigo':('46737b','cloth'),'goldShirt':('c79a52','cloth'),'saffron':('ca793b','cloth'),
 'sari':('b44833','cloth'),'hem':('d5a659','cloth'),'linen':('e2d6b8','cloth'),
 'teal':('4d7168','cloth'),'skin':('ad754e','skin'),'skinLight':('b98059','skin'),
 'hair':('392d28','skin'),'horn':('aa9b78','horn'),'hoof':('51483c','horn'),
 'cow':('e5ddc6','cow'),'cowWhite':('ded5b6','coat'),'calf':('b98151','calf'),
 'calfGold':('cda478','coat'),'muzzle':('a97e72','skin'),'coal':('363836','soot'),
 'shale':('727467','earth'),'brass':('b99951','metal'),'cask':('67857c','paint'),
 'lichen':('a49964','leaf'),'warmBlack':('4a4136','coat'),'sandals':('75513a','skin'),
 'petal':('d4ab65','leaf'),'dirtRed':('84523a','rust'),'newsteel':('c3c6b9','metal'),
 'gasket':('252b27','rubber'),'pewter':('727971','paint'),'duckBlue':('63858b','cloth'),
 'dust':('cec098','earth')}
SLOTS={name:i for i,name in enumerate(PALETTE)}


def atlases():
    n=112;h=n*8;rs=np.random.RandomState(90121)
    Y,X=np.mgrid[:n,:n].astype(float)/n
    color=np.zeros((h,h,3),np.uint8);orm=np.zeros_like(color);norm=np.zeros_like(color)
    for k,(name,(hexcol,typ)) in enumerate(PALETTE.items()):
        c=np.array([int(hexcol[i:i+2],16) for i in (0,2,4)])
        grain=rs.normal(0,1.8,(n,n))
        d=grain+1.45*(np.sin(X*14+2*np.sin(Y*5))+np.sin(X*13+Y*18+.9)+np.cos(Y*9+2*np.sin(X*8)))
        if typ=='wood':d+=3*np.sin(TAU*(Y*23+X*.24+np.sin(X*7.5)*.58))+1.8*np.sin(TAU*Y*42)
        elif typ in ('fiber','cloth'):d+=2.6*np.sin(TAU*X*34)*np.sin(TAU*Y*32)+1.6*np.sin(TAU*Y*24)
        elif typ in ('earth','soot','rust','zinc'):d+=grain*.8-(rs.rand(n,n)>.978)*rs.uniform(4,13,(n,n))
        elif typ=='leaf':d+=2*np.sin(75*Y+2*X)
        al=c+d[:,:,None]
        if typ in ('cow','calf'):
            patch=np.zeros_like(X)
            for a,b,w,v in [(0.11,.44,.20,.14),(.27,.68,.16,.17),(.59,.53,.18,.13),(.85,.68,.12,.12),(.39,.20,.12,.12),(.69,.07,.11,.085),(.85,.92,.15,.16),(.06,.9,.16,.13)]:
                dv=np.minimum(abs(Y-b),1-abs(Y-b))
                patch=np.maximum(patch,1-((X-a)/w)**2-(dv/v)**2)
            spot=np.clip((patch+.11*np.sin(21*X+11*Y)+.07*np.sin(47*Y-16*X))*16,0,1)[:,:,None]
            alt=np.array([70,62,49] if typ=='cow' else [226,204,161])
            al=al*(1-spot)+(alt+d[:,:,None])*spot
        gy,gx=np.gradient(d/255);rough,metal={'metal':(.54,.52),'zinc':(.71,.34),'paint':(.63,.19),'rust':(.85,.23),'skin':(.83,0),'leaf':(.78,0)}.get(typ,(.92,0))
        nrm=np.stack([-gx,-gy,np.ones_like(gx)],axis=-1);nrm/=np.linalg.norm(nrm,axis=-1,keepdims=True)
        sl=np.s_[(k//8)*n:(k//8+1)*n,(k%8)*n:(k%8+1)*n,:]
        color[sl]=np.clip(al,0,255).astype(np.uint8)
        orm[sl]=np.stack([np.ones_like(X)*255,255*rough+d*.15,255*metal*np.ones_like(X)],axis=-1).clip(0,255).astype(np.uint8)
        norm[sl]=((nrm*.5+.5)*255).clip(0,255).astype(np.uint8)
    result=[]
    for arr,quality in [(color,91),(orm,84),(norm,87)]:
        out=io.BytesIO();Image.fromarray(arr).save(out,format='JPEG',quality=quality,subsampling=0,optimize=True);result.append(out.getvalue())
    return result


def unit(v):
    n=np.linalg.norm(v)
    return v/n if n>1e-10 else np.array([0.,1.,0.])


def yaw(a):
    a=math.radians(a);c,s=math.cos(a),math.sin(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])


class Buffer:
    def __init__(self):self.p=[];self.n=[];self.uv=[];self.i=[];self.count=0


groups={};section='';T=np.eye(4)


@contextmanager
def place(name,x,y,z,angle=0,scale=1):
    global section,T
    old,oldT=section,T
    if name is not None:section=name;groups.setdefault(name,defaultdict(Buffer))
    m=np.eye(4);m[:3,:3]=yaw(angle)*scale;m[:3,3]=[x,y,z];T=T@m
    try:yield
    finally:section,T=old,oldT


def mesh(verts,faces,paint,uv=None,normals=None,smooth=False,category='paint',center=None):
    v=np.array(verts,dtype=float);f=[]
    for face in faces:
        a,*rest=face
        for b,c in zip(rest,rest[1:]):
            if center is not None and np.dot(np.cross(v[b]-v[a],v[c]-v[a]),np.mean(v[[a,b,c]],axis=0)-center)<0:b,c=c,b
            f.append((a,b,c))
    if not f:return
    f=np.array(f)
    if uv is None:
        axes=np.argsort(np.ptp(v,axis=0))[::-1][:2];coords=v[:,axes]
        uv=(coords-coords.min(axis=0))/(np.ptp(coords,axis=0)+1e-10)
    else:uv=np.array(uv)
    if normals is None:
        crossed=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        if smooth:
            normals=np.zeros_like(v)
            for j in range(3):np.add.at(normals,f[:,j],crossed)
        else:
            ids=f.reshape(-1);v=v[ids];uv=uv[ids];normals=np.repeat(crossed,3,axis=0);f=np.arange(len(v)).reshape(-1,3)
    pig=SLOTS[paint];uv=(np.clip(uv,0,1)*.95+.025+[pig%8,pig//8])/8
    n=np.asarray(normals)@T[:3,:3].T;ln=np.linalg.norm(n,axis=1);n[ln<1e-9]=[0,1,0];n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    g=groups[section][category];g.p.append((v@T[:3,:3].T+T[:3,3]).astype('<f4'));g.n.append(n.astype('<f4'));g.uv.append(uv.astype('<f4'));g.i.append((f+g.count).reshape(-1));g.count+=len(v)


def box(c,sz,mat,rot=None):
    c=np.array(c);v=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])*np.array(sz)/2
    if rot is not None:v=v@rot.T
    mesh(v+c,[[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3],[0,4,5,1],[2,3,7,6]],mat,center=c)


def poly(v,mat,category='paint'):mesh(v,[list(range(len(v)))],mat,category=category)


def ell(c,r,mat,nx=12,ny=7):
    v=[];n=[];uv=[];f=[];c=np.array(c);r=np.array(r)
    for j in range(ny+1):
        t=math.pi*(j/ny-.5)
        for i in range(nx+1):
            a=TAU*i/nx;q=np.array([math.cos(t)*math.cos(a),math.sin(t),math.cos(t)*math.sin(a)])
            v.append(c+r*q);n.append(unit(q/r));uv.append((i/nx,j/ny))
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            if j>0:f.append([k,k+nx+2,k+1])
            if j<ny-1:f.append([k,k+nx+1,k+nx+2])
    mesh(v,f,mat,uv,n)


def sweep(points,radii,mat,n=8,caps=True):
    pts=np.asarray(points,float);r=np.asarray(radii,float)
    if r.ndim==1:r=np.repeat(r[:,None],2,axis=1)
    v=[];norm=[];uv=[];f=[];last=None
    for j,p in enumerate(pts):
        t=unit(pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)]);ref=np.eye(3)[np.argmin(abs(t))]
        e=np.cross(t,ref) if last is None else last-t*np.dot(last,t)
        if np.linalg.norm(e)<1e-7:e=np.cross(t,ref)
        e=unit(e);h=np.cross(t,e);last=e
        for i in range(n+1):
            a=TAU*i/n;co,si=math.cos(a),math.sin(a)
            v.append(p+r[j,0]*co*e+r[j,1]*si*h);norm.append(unit(e*co/max(r[j,0],1e-8)+h*si/max(r[j,1],1e-8)));uv.append((j/(len(pts)-1),i/n))
    for j in range(len(pts)-1):
        for i in range(n):
            k=j*(n+1)+i;f.append([k,k+1,k+n+2,k+n+1])
    mesh(v,f,mat,uv,norm)
    if caps:poly(v[:n][::-1],mat);poly(v[-n-1:-1],mat)


def beam(a,b,r,mat,r2=None,n=8):sweep([a,b],[r,r if r2 is None else r2],mat,n)


def ring(c,r,t,axis,mat,n=20):
    axis=unit(np.asarray(axis,float));e=unit(np.cross(axis,np.eye(3)[np.argmin(abs(axis))]));h=np.cross(axis,e);c=np.array(c)
    p=[c+r*(e*math.cos(TAU*j/n)+h*math.sin(TAU*j/n)) for j in range(n+1)];sweep(p,[t]*len(p),mat,n=6,caps=False)
    return e,h


def band(x,y,z,rx,rz,w,mat,n=16):
    a=np.linspace(0,TAU,n+1);sweep([(x+rx*math.cos(t),y,z+rz*math.sin(t)) for t in a],[w]*(n+1),mat,n=5,caps=False)


def bar(a,b,w,d,mat):
    a,b=np.asarray(a),np.asarray(b);k=unit(b-a);i=unit(np.cross(k,np.eye(3)[np.argmin(abs(k))]));j=np.cross(k,i)
    box((a+b)/2,[w,d,np.linalg.norm(b-a)],mat,rot=np.column_stack([i,j,k]))


def loft(rows,mat,n=16,fold=0):
    v=[];f=[];uv=[]
    for j,(y,x,z,rx,rz) in enumerate(rows):
        for i in range(n+1):
            a=TAU*i/n;wave=1+fold*math.cos(a*5+j*.27);v.append([x+rx*math.cos(a)*wave,y,z+rz*math.sin(a)*wave]);uv.append((i/n,j/(len(rows)-1)))
    for j in range(len(rows)-1):
        for i in range(n):
            k=j*(n+1)+i;f.append([k,k+n+1,k+n+2,k+1])
    mesh(v,f,mat,uv,smooth=True);poly(v[:n],mat);poly(v[-n-1:-1][::-1],mat)


def window(x,y,z,w,h,side=False):
    with place(None,x,y,z,90 if side else 0):
        box([0,0,0],[w+.085,h+.08,.05],'beam');box([0,0,.028],[w,h,.026],'soot')
        for s in (-1,1):
            box([s*(w/2+.09),0,.037],[.15,h+.036,.045],'teal')
            for k in (-.25,.23):box([s*(w/2+.09),h*k,.061],[.148,.023,.012],'wood')
        for off in (-.2,.2):box([off*w,0,.045],[.021,h,.023],'bamboo')
        box([0,-h/2-.055,.06],[w+.23,.064,.16],'slat')


def house():
    box([0,.08,0],[2.67,.16,2.08],'shale');box([0,.82,0],[2.52,1.48,1.91],'plaster');box([0,.22,0],[2.54,.23,1.93],'clay')
    for s in (-1,1):poly([(s*1.26,1.55,-.955),(s*1.26,1.55,.955),(s*1.26,2.23,0)],'chalk')
    box([0,1.47,.967],[2.55,.10,.07],'beam');box([-.38,.69,.969],[.58,1.10,.075],'beam')
    for i in range(5):box([-.602+i*.112,.687,1.014],[.104,1.03,.046],'wood' if i%3 else 'slat')
    for h in (.4,.96):box([-.38,h,1.042],[.53,.064,.025],'beam')
    ell([-.20,.71,1.067],[.027,.03,.018],'brass',7,4);box([-.38,.105,1.1],[.72,.12,.34],'tileDark')
    window(.71,.94,.972,.47,.53);window(1.27,.97,.15,.55,.55,True)
    for x in (-1.18,1.14):
        beam([x,.04,1.28],[x,1.51,1.22],.05,'wood',.042);beam([x,1.27,1.26],[x+(.22 if x<0 else -.22),1.51,1.23],.031,'bamboo')
    for i in range(14):
        x=-1.29+(i+.5)*2.58/14
        poly([[x-.09,1.59,.94],[x+.09,1.59,.94],[x+.09,1.41,1.45],[x-.09,1.41,1.45]],['tile','tileRose','tileSun'][i%3]);beam([x-.09,1.6,.94],[x-.09,1.42,1.45],.017,'tileDark',n=6)
    # Each overlapping rounded terracotta tile is modeled as a half-cylinder.
    w,d,base,peak=2.94,2.33,1.56,2.27
    box([0,base-.02,0],[w,.06,d*.95],'beam')
    for s in (-1,1):
        poly([[-w/2,peak,0],[w/2,peak,0],[w/2,base,s*d/2],[-w/2,base,s*d/2]],'tileDark')
        for row in range(6):
            y0=base+(peak-base)*row/6;y1=base+(peak-base)*min((row+1.14)/6,1);z0=s*d/2*(1-row/6);z1=s*d/2*(1-min((row+1.14)/6,1))
            for col in range(17):
                x=-w/2+(col+.5)*w/17;v=[];f=[]
                for z,y,frac in [(z0,y0,1),(z1,y1,.88)]:
                    for i in range(6):
                        u=i*2/5-1;cr=math.sqrt(max(0,1-u*u));v.append([x+u*w/17*.49*frac,y+.014+.031*cr,z+s*.016*cr])
                v.append([x,y0+.008,z0])
                for i in range(5):f.extend([[i,i+1,7+i,6+i],[12,i+1,i]])
                mesh(v,f,rng.choices(['tile','tileSun','tileDark','tileRose'],[.49,.22,.12,.17])[0],smooth=True)
    for i in range(12):
        x=(i/12-.5)*w;beam([x,peak+.03,0],[x+w/12+.008,peak+.03,0],.066,'tileSun' if i%3 else 'tile',.058,10)
    for x,z,sc in [(1.05,1.06,.78),(-1.04,1.08,1)]:
        with place(None,x,0,z,scale=sc):
            loft([(.02,0,0,.085,.085),(.11,0,0,.15,.15),(.23,0,0,.14,.14),(.30,0,0,.074,.074),(.32,0,0,.083,.083)],'tile',14)
            band(0,.318,0,.079,.079,.009,'tileSun');ell([0,.319,0],[.059,.003,.059],'earth',10,4)


def drum(x,z,r,h,mat):
    loft([(.025,x,z,r*.91,r*.91),(.07,x,z,r,r),(h-.04,x,z,r,r),(h,x,z,r*.96,r*.96)],mat,18)
    for y in [.08,h*.5,h-.05]:band(x,y,z,r,r,.013,'iron')
    ell([x+.06,h+.005,z+.035],[.033,.014,.033],'soot',8,4)


def shed():
    w,d=2.45,1.7
    for x in (-1.08,0,1.06):
        for z in (-.71,.71):beam([x,.04,z],[x,1.44 if z>0 else 1.70,z],.054,'beam',.046)
    for i in range(19):box([-1.11+i*.124,.84,-.70],[.11,1.52,.09],['slat','wood','wood','bamboo'][i%4])
    for i in range(8):box([-1.09,.70,-.7+i*.18],[.09,1.22,.16],['wood','slat','beam'][i%3])
    for z,h in [(-.71,1.68),(.71,1.43)]:box([0,h,z],[2.36,.095,.084],'wood')
    for x in [-.83,.45,1.03]:bar([x,1.18,.70],[x+.25,1.45,.70],.054,.051,'wood')
    for sl in range(4):
        v=[];f=[]
        for i in range(21):
            x=-w/2+(sl+i/20)*w/4
            for z,y in [(-d/2-.1,1.78),(d/2+.13,1.41)]:v.append([x,y+.012+.025*math.cos(i*math.pi/2),z])
        for i in range(20):f.append([2*i,2*i+1,2*i+3,2*i+2])
        mesh(v,f,['ridge','zinc','still','zinc'][sl],smooth=True)
    box([.39,.59,-.27],[1.18,.10,.55],'slat')
    for x in (-.1,.88):
        for z in (-.47,-.08):box([x,.30,z],[.07,.60,.07],'beam')
    for z in (-.36,-.02,.32):
        for j in range(2):
            box([-.61,.15+.28*j,z],[.66,.24,.28],'strawShade');box([-.61,.15+.28*j,z],[.047,.249,.296],'twine')
    for x in (.5,.7,.88):beam([x,.04,.78],[x-.13,1.03,.59],.018,'bamboo',.015,6)
    box([.41,.05,.79],[.19,.09,.10],'iron');drum(.73,.65,.36,.54,'cask')


def polyhouse():
    w,l,h,rise=1.96,3.24,.39,1.13
    def arch(a,z,extra=0):return [-(w/2+extra)*math.cos(math.pi*a),h+(rise+extra)*math.sin(math.pi*a),z]
    for s in (-1,1):box([s*w/2,.115,0],[.07,.19,l+.06],'wood')
    for x in (-.51,.50):
        box([x,.101,0],[.60,.18,l-.24],'soil')
        for z in np.linspace(-1.3,1.3,8):
            for dx in (-.15,.15):
                xx=x+dx+rng.uniform(-.035,.035)
                for k in range(4):
                    t=TAU*k/4+.24;a=.077*math.cos(t);b=.077*math.sin(t)
                    poly([[xx,.17,z],[xx+a*.7-b*.6,.26,z+b*.7+a*.6],[xx+a*1.35,.30,z+b*1.35],[xx+a*.7+b*.6,.26,z+b*.7-a*.6]],'leaf' if k%2 else 'green')
    for z in np.linspace(-l/2,l/2,7):
        path=[[-w/2,.04,z]]+[arch(i/18,z) for i in range(19)]+[[w/2,.04,z]];sweep(path,[.026]*len(path),'ivory',7)
    for a in (0,.22,.50,.78,1):beam(arch(a,-l/2),arch(a,l/2),.023,'steel',n=7)
    for x in (-w/2,w/2):beam([x,.18,-l/2],[x,.18,l/2],.022,'steel',n=6)
    for end in (-1,1):
        z=end*l/2
        for x in (-.33,.33):beam([x,.06,z],[x,1.33,z],.029,'ivory',n=7)
        beam([-.33,1.33,z],[.33,1.33,z],.029,'ivory',n=7)
        if end==-1:poly([[-.32,.09,z],[-.32,1.3,z],[.32,1.3,z],[.32,.09,z]],'chalk','film')
    v=[arch(i/24,z,.014) for i in range(25) for z in (-l/2+.04,l/2-.14)]
    mesh(v,[[2*i,2*i+1,2*i+3,2*i+2] for i in range(24)],'chalk',smooth=True,category='film')
    for s in (-1,1):
        x=s*(w/2+.01);poly([[x,.11,-l/2+.03],[x,.39,-l/2+.03],[x,.39,l/2-.15],[x,.11,l/2-.15]],'chalk','film')


def sheaf(x,y,z,length=.72,r=.13,angle=0):
    with place(None,x,y,z,angle):
        sweep([[-length/2,.017,0],[-length*.18,0,0],[length*.21,0,0],[length/2,-.009,0]],[r*.92,r*.85,r,r*.97],'straw',11)
        for i in range(11):
            t=TAU*i/11+.18;a,b=math.sin(t),math.cos(t)
            curves=[[-length/2-rng.uniform(0,.04),a*r*.99,b*r*.99],[-length*.2,a*r*.84,b*r*.84],[length*.16,a*r,b*r],[length/2+rng.uniform(0,.07),a*r*1.04-.015,b*r*1.05]]
            sweep(curves,[.008,.009,.009,.002],('strawSun','strawShade','straw')[i%3],4,False)
        for xx in (-length*.21,length*.17):beam([xx-.016,0,0],[xx+.016,0,0],r*(.92 if xx<0 else 1.05),'twine',n=11)


def wheel(x,y,z,r,w,side):
    profile=[(.58,-.52),(.72,-.56),(.90,-.47),(.967,-.30),(1,-.05),(.98,.28),(.90,.46),(.73,.55),(.56,.52),(.52,.38),(.52,-.38)]
    n=24;v=[];f=[];uv=[]
    for k,(dr,dz) in enumerate(profile):
        for i in range(n+1):
            a=TAU*i/n;v.append([x+dr*r*math.cos(a),y+dr*r*math.sin(a),z+dz*w]);uv.append([i/n,k/(len(profile)-1)])
    for k in range(len(profile)):
        l=(k+1)%len(profile)
        for i in range(n):
            a=k*(n+1)+i;b=l*(n+1)+i;f.append([a,a+1,b+1,b])
    mesh(v,f,'rubber',uv,smooth=True)
    beam([x,y,z-w*.48],[x,y,z+w*.48],r*.59,'redSide',n=18)
    beam([x,y,z+side*w*.46],[x,y,z+side*w*.58],r*.43,'ivory',r*.34,15)
    beam([x,y,z+side*w*.52],[x,y,z+side*w*.65],r*.14,'redSide',n=12)
    for i in range(5):
        a=TAU*i/5;ell([x+r*.25*math.cos(a),y+r*.25*math.sin(a),z+side*w*.58],[r*.039,r*.039,r*.025],'iron',6,4)
    cnt=13 if r>.3 else 10
    for i in range(cnt):
        a=TAU*i/cnt
        for s in (-1,1):
            p=[]
            for v,lat in [(-.115*s,-.02),(.09*s,.42)]:
                p.append([x+(r+.003)*math.cos(a+v),y+(r+.003)*math.sin(a+v),z+s*w*lat])
            bar(*p,r*.095,r*.1,'tread')


def tractor():
    box([.04,.31,0],[1.31,.15,.46],'iron')
    for x,r,w,sep in [(-.43,.378,.22,.35),(.61,.255,.177,.33)]:
        beam([x,r,-sep],[x,r,sep],.065,'soot',n=10)
        for s in (-1,1):wheel(x,r,s*sep,r,w,s)
    v=[];f=[]
    for x,hi,lo,w in [(-.05,.78,.39,.24),(.46,.78,.41,.24),(.86,.71,.4,.207)]:
        v += [(x,lo,-w*.86),(x,lo,w*.86),(x,lo+.055,w),(x,hi-.062,w),(x,hi,w*.78),(x,hi,-w*.78),(x,hi-.062,-w),(x,lo+.055,-w)]
    for j in range(2):
        for i in range(8):
            k=j*8;i2=(i+1)%8;f.append([k+i,k+i2,k+i2+8,k+i+8])
    f.extend([list(reversed(range(8))),list(range(16,24))]);mesh(v,f,'red',center=[.40,.57,0])
    box([.864,.557,0],[.034,.239,.301],'gasket')
    for i in range(8):box([.885,.557,-.126+i*.036],[.014,.214,.011],'steel')
    for s in (-1,1):
        box([.4,.631,s*.241],[.74,.029,.014],'ivory');box([.10,.487,s*.246],[.18,.12,.022],'redSide')
        for i in range(4):box([.45+i*.058,.508,s*.242],[.022,.1,.012],'redSide')
        ell([.775,.685,s*.232],[.064,.062,.049],'iron',10,6);ell([.812,.688,s*.245],[.038,.047,.043],'ivory',10,6)
        angles=np.radians(np.linspace(8,173,14))
        v=[[-.43+.421*math.cos(a),.376+.422*math.sin(a),s*zz] for a in angles for zz in (.23,.485)]
        mesh(v,[[j*2,j*2+1,j*2+3,j*2+2] for j in range(13)],'red',smooth=True)
        sweep(v[1::2],[.022]*14,'redSide',5)
    box([-.31,.441,0],[.54,.065,.47],'iron');beam([-.4,.45,0],[-.46,.59,0],.061,'iron')
    box([-.43,.591,0],[.28,.08,.33],'gasket');box([-.552,.693,0],[.068,.2,.32],'rubber')
    beam([-.015,.476,0],[-.18,.78,0],.022,'iron')
    e,h=ring([-.18,.78,0],.109,.014,[-.47,.88,0],'gasket',16)
    for i in range(3):
        a=TAU*i/3;p=np.array([-.18,.78,0]);beam(p,p+.1*(e*math.cos(a)+h*math.sin(a)),.007,'iron',n=6)
    beam([.31,.74,-.091],[.31,1.12,-.091],.021,'iron',n=9);beam([.31,.87,-.091],[.31,1.067,-.091],.036,'soot',n=10);beam([.31,1.12,-.091],[.332,1.165,-.091],.021,'iron')
    for s in (-1,1):
        sweep([[-.63,.68,.28*s],[-.67,1.17,.28*s],[-.58,1.26,.28*s]],[.019,.018,.018],'iron',7)
        beam([-.02,.71,s*.225],[-.1,1.25,s*.28],.013,'steel',n=6)
    loft([(1.234,-.38,0,.44,.36),(1.260,-.38,0,.48,.39),(1.295,-.38,0,.43,.36)],'ivory',8)
    box([.925,.342,0],[.095,.081,.53],'steel');beam([-.73,.29,0],[-1.17,.3,0],.045,'beam')
    box([-1.57,.33,0],[1.09,.071,.68],'beam')
    for i in range(6):box([-2.018+i*.178,.393,0],[.164,.08,.70],'slat')
    for s in (-1,1):
        wheel(-1.61,.228,s*.35,.228,.108,s)
        for xx in (-2.07,-1.55,-1.07):box([xx,.526,.34*s],[.048,.35,.044],'iron')
        for h in (.475,.602):box([-1.57,h,s*.35],[1.05,.085,.036],'cask' if h>.5 else 'wood')
    for xx in (-2.07,-1.065):box([xx,.493,0],[.041,.15,.66],'wood')
    for z,a in [(-.176,2),(.142,-5)]:sheaf(-1.58,.582,z,.77,.108,a)
    sheaf(-1.57,.746,.015,.70,.102,-6)


def jute(x,z,s):
    with place(None,x,0,z,rng.uniform(-20,20),s):
        loft([(.025,0,0,.131,.104),(.09,-.009,0,.181,.14),(.27,.016,0,.166,.121),(.385,.023,0,.106,.083),(.413,.021,0,.064,.058),(.46,.025,0,.084,.061)],'sack',14,.055)
        band(.023,.41,0,.062,.056,.011,'twine',12)


def kiln():
    box([0,.051,0],[1.45,.10,1.17],'shale')
    for x in (-.37,.37):
        for z in (-.28,.28):box([x,.184,z],[.10,.27,.10],'iron')
    loft([(.27,0,0,.51,.46),(.32,0,0,.57,.50),(1.03,0,0,.56,.49),(1.08,0,0,.52,.47)],'iron',24)
    for h in (.34,.72,1.025):band(0,h,0,.56,.495,.028,'rust' if h<1 else 'pewter',24)
    loft([(1.045,0,0,.573,.505),(1.099,0,0,.553,.485),(1.31,0,0,.22,.20),(1.35,0,0,.158,.15)],'rust',24)
    beam([0,1.30,0],[0,2.06,0],.099,'soot',.088,16);beam([0,1.73,0],[0,1.77,0],.107,'pewter',n=16);beam([0,2.055,0],[0,2.09,0],.098,'iron',n=16)
    for i in range(3):
        x=.076*math.cos(TAU*i/3);z=.076*math.sin(TAU*i/3);beam([x,2.08,z],[x,2.15,z],.007,'iron',n=5)
    loft([(2.15,0,0,.158,.158),(2.209,0,0,.037,.037)],'iron',16)
    box([0,.585,.497],[.56,.41,.053],'dirtRed');box([0,.58,.536],[.46,.31,.061],'soot')
    for x in (-.244,.244):box([x,.584,.558],[.042,.345,.046],'iron')
    for x in (-.161,.142):box([x,.447,.573],[.12,.035,.05],'rust')
    sweep([[.084,.632,.567],[.084,.634,.623],[.21,.632,.623]],[.019]*3,'steel',7)
    sweep([[-.48,.43,0],[-.67,.43,0],[-.68,.89,0],[-.49,.98,0]],[.047]*4,'rust',10)
    jute(.86,.24,.92);jute(.88,-.14,.77)
    for i in range(15):
        a=TAU*rng.random();r=.33*math.sqrt(rng.random());ell([.55+r*math.cos(a),.075+(1-r/.35)*.18,.61+r*.55*math.sin(a)],[.062+rng.random()*.04,.058,.046+rng.random()*.045],'coal' if i%3 else 'soot',6,4)
    for z,x,y,l in [(-.22,-.95,.12,.86),(.01,-.94,.12,.87),(-.13,-.93,.32,.77)]:sheaf(x,y,z,l,.110,-6)
    beam([-.67,.07,.43],[-.54,.98,.26],.018,'bamboo',n=7);box([-.67,.105,.45],[.26,.039,.050],'iron')
    for x in np.linspace(-.1,.1,5):beam([-.67+x,.105,.45],[-.67+x,.024,.49],.009,'iron',n=5)


def cow(calf=False):
    coat='calf' if calf else 'cow';light='calfGold' if calf else 'cowWhite'
    rings=[(-.76,.803,.09,.085),(-.67,.794,.235,.212),(-.50,.773,.310,.280),(-.28,.747,.322,.302),(0,.746,.320,.298),(.25,.786,.331,.268),(.41,.829,.335,.241),(.56,.809,.245,.196),(.635,.841,.158,.147)]
    v=[];f=[];uv=[];n=22
    for j,(x,y,ry,rz) in enumerate(rings):
        for i in range(n+1):
            a=TAU*i/n;yy=math.sin(a);v.append([x,y+ry*yy,rz*math.cos(a)*(1-.07*max(0,yy))]);uv.append([j/(len(rings)-1),i/n])
    for j in range(len(rings)-1):
        for i in range(n):
            k=j*(n+1)+i;f.append([k,k+n+1,k+n+2,k+1])
    mesh(v,f,coat,uv,smooth=True);poly(v[:n],coat);poly(v[-n-1:-1],coat)
    for fore in (-1,1):
        for side in (-1,1):
            z=.19*side;x=(.398 if fore>0 else -.51)+(.035 if side<0 else -.025)
            if fore>0:pts=[[x,.71,z],[x+.05,.53,z+.009*side],[x+.01,.36,z+.018*side],[x+.055,.19,z+.017*side],[x+.032,.091,z+.025*side]];rs=[.116,.081,.062,.045,.045]
            else:pts=[[x,.76,z],[x+.055,.559,z+.015*side],[x-.075,.369,z+.02*side],[x-.131,.28,z+.023*side],[x-.095,.085,z+.023*side]];rs=[.135,.102,.07,.057,.048]
            sweep(pts,rs,light,10);hx,_,hz=pts[-1];ell([hx+.015,.058,hz],[.078,.057,.063],'hoof',10,5)
            if fore<0 and side<0:sweep(pts[1:3],[rs[1]*1.014,rs[2]*1.015],'warmBlack',10)
    sweep([[.449,.809,0],[.56,.918,0],[.67,1.019,0],[.764,1.06,0]],[(.235,.208),(.203,.18),(.162,.165),(.132,.151)],light,14)
    poly([[.49,.76,.086],[.65,.717,.075],[.752,.909,.09],[.846,1.039,.09],[.61,.97,.13]],light)
    ell([.787,1.061,0],[.188,.189,.164],light,16,9);ell([.912,.994,0],[.198,.137,.134],light,16,9);ell([1.046,.948,0],[.106,.092,.128],'muzzle',14,7)
    for s in (-1,1):
        ell([1.122,.968,.068*s],[.012,.018,.026],'warmBlack',8,5);ell([.856,1.099,s*.147],[.040,.037,.015],'warmBlack',10,6);ell([.88,1.108,s*.158],[.008,.01,.006],'ivory',7,4)
        sweep([[.722,1.119,.102*s],[.702,1.087,.196*s],[.659,1.048,.293*s],[.616,1.021,.338*s]],[(.052,.043),(.071,.052),(.058,.039),(.008,.007)],light,10)
        sweep([[.703,1.100,.183*s],[.658,1.067,.265*s],[.631,1.049,.29*s]],[.019,.02,.007],'muzzle',7)
        if not calf:
            sweep([[.720,1.196,.11*s],[.685,1.277,.151*s],[.657,1.355,.183*s],[.685,1.413,.205*s]],[.052,.042,.026,.003],'horn',9)
            sweep([[.657,1.355,.183*s],[.685,1.413,.205*s]],[.027,.002],'hoof',8)
    ell([.741,1.174,.012],[.113,.056,.092],light,10,6)
    sweep([[-.658,.908,.031],[-.773,.858,.092],[-.786,.597,.119],[-.782,.416,.131],[-.738,.348,.171]],[.03,.022,.016,.017,.031],light)
    ell([-.724,.318,.170],[.043,.078,.042],'warmBlack',10,6)
    if not calf:
        ring([.621,.938,0],.168,.018,[.67,.76,0],'sari');loft([(.747,.65,0,.048,.041),(.80,.65,0,.03,.026)],'brass',9);ell([.652,.742,0],[.014,.019,.014],'iron',7,4)


def face(x,y,z,skin,woman=False,hat='saffron'):
    loft([(y-.126,x,z+.006,.055,.056),(y-.092,x,z+.009,.079,.071),(y-.037,x,z+.005,.10,.088),(y+.052,x,z,.111,.101),(y+.099,x,z-.006,.099,.089),(y+.13,x,z-.012,.058,.059)],skin,14)
    for s in (-1,1):
        ell([x+s*.10,y-.009,z],[.02,.036,.026],skin,8,5);ell([x+s*.045,y+.012,z+.087],[.016,.007,.006],'hair',8,4)
        if woman:ell([x+s*.107,y-.036,z+.012],[.01,.01,.008],'brass',6,4)
    ell([x,y-.008,z+.091],[.021,.043,.024],skin,8,5);ell([x,y-.059,z+.084],[.029,.005,.003],'dirtRed',8,4);ell([x,y+.072,z-.01],[.11,.072,.103],'hair',14,7)
    if woman:
        ell([x,y+.014,z-.098],[.072,.069,.062],'hair',12,6)
        v=[];f=[]
        for j in range(5):
            for i in range(11):
                a=math.pi*(.02+.95*i/10);t=-.57+1.43*j/4
                v.append([x+.119*math.cos(a),y+.136*math.sin(a)*math.cos(t)+.013,z-.119*math.sin(a)*math.sin(t)-.01])
        for j in range(4):
            for i in range(10):
                k=j*11+i;f.append([k,k+1,k+12,k+11])
        mesh(v,f,'sari',smooth=True)
        poly([[x-.101,y+.06,z+.03],[x-.084,y-.01,z-.061],[x-.12,y-.18,z-.13],[x-.136,y-.195,z+.005]],'sari')
        ell([x,y+.042,z+.093],[.009,.009,.003],'sari',6,4)
    else:
        loft([(y+.058,x,z,.109,.099),(y+.076,x-.004,z-.005,.126,.113),(y+.126,x+.001,z-.005,.120,.111),(y+.156,x+.013,z-.007,.096,.091),(y+.17,x+.018,z-.011,.057,.059)],hat,16,.015)
        for j in range(2):
            p=[[x+.121*math.cos(a),y+.081+j*.036+.016*math.cos(a+.5),z+.109*math.sin(a)-.004] for a in np.linspace(0,TAU,19)]
            sweep(p,[.007]*len(p),'linen' if hat=='linen' else 'hem',5,False)
        poly([[x+.077,y+.084,z-.065],[x+.118,y+.084,z-.035],[x+.13,y-.091,z-.082],[x+.083,y-.067,z-.091]],hat)
        for s in (-1,1):sweep([[x,y-.043,z+.09],[x+s*.023,y-.046,z+.089],[x+s*.04,y-.052,z+.081]],[.005,.006,.002],'hair',5)


def arm(path,skin,shirt,bangle=False):
    h,e,w=map(lambda p:np.array(p,float),path);half=h+(e-h)*.55
    sweep([h,(h+half)/2,half],[.064,.064,.056],shirt,10);sweep([half,e,w],[.045,.043,.03],skin,9)
    if bangle:sweep([e+.77*(w-e),e+.86*(w-e)],[.035,.034],'brass',9)
    d=unit(w-e);b=w+d*.059;sweep([w,b,b+d*.013],[.028,.032,.017],skin,8);ell(w+d*.03+[.019,0,.003],[.013,.022,.013],skin,7,4)


def foot(x,z,skin):
    ell([x,.039,z+.036],[.055,.034,.114],'sandals',10,5);ell([x,.067,z+.048],[.049,.031,.087],skin,10,5)
    sweep([[x-.043,.073,z+.041],[x,.09,z+.061],[x+.043,.074,z+.042]],[.009,.012,.009],'sandals',6)


def paddy_worker():
    skin='skin';foot(-.092,-.05,skin);foot(.083,.103,skin)
    loft([(.106,0,.005,.174,.154),(.145,0,.005,.184,.158),(.40,-.01,.019,.161,.149),(.60,-.007,-.01,.183,.149),(.722,0,.015,.17,.147)],'sari',25,.065)
    loft([(.133,0,.006,.186,.162),(.167,0,.008,.183,.159)],'hem',25,.06)
    for i in range(4):
        x=(i-1.5)*.039;sweep([[x,.148,.164],[x+.009,.31,.158],[x+.017,.55,.133],[x+.03,.698,.134]],[.004,.009,.008,.003],'saffron',5)
    loft([(.677,0,.012,.154,.128),(.749,0,.087,.141,.126),(.831,-.01,.144,.163,.134),(.891,0,.225,.166,.128),(.909,.011,.278,.109,.082)],'teal',16)
    sweep([[-.113,.706,.076],[-.05,.792,.187],[.045,.861,.269],[.107,.904,.268]],[(.035,.032),(.053,.026),(.058,.027),(.04,.03)],'sari',10)
    sweep([[.025,.896,.252],[.034,.952,.331],[.032,.99,.364]],[.059,.059,.054],skin,10);face(.028,1.086,.368,skin,True)
    arm([[.138,.863,.23],[.175,.70,.42],[.241,.59,.51]],skin,'teal',True);arm([[-.138,.865,.19],[-.213,.703,.27],[-.185,.547,.398]],skin,'teal',True)
    sweep([[.248,.584,.52],[.252,.50,.591],[.241,.444,.625]],[.016,.020,.015],'wood',7)
    sweep([[.240,.439,.622],[.16,.40,.658],[.051,.404,.666],[-.026,.452,.66]],[(.023,.009),(.027,.009),(.024,.008),(.002,.003)],'steel',7)
    for i in range(8):
        x=-.19+(i-3.5)*.013;sweep([[x-.02,.36,.436],[x,.525,.421],[x+.029,.696,.446],[x+.055,.717,.47]],[.004,.005,.004,.003],'strawSun' if i%3 else 'strawShade',5,False)


def farmer(herder=False):
    skin='skinLight' if herder else 'skin';shirt='indigo' if herder else 'goldShirt';dhoti='linen' if herder else 'teal'
    a,b=(-.129,.113) if herder else (-.158,.143)
    for s,x,z in [(-1,a,-.046),(1,b,.106)]:
        foot(x,z,skin);sweep([[x,.083,z],[x+.018*s,.224,z-.038],[x+.014*s,.393,z-.032],[x*.8,.673,.008]],[(.042,.044),(.058,.061),(.056,.054),(.103,.10)],skin,10)
        loft([(.337 if s<0 else .40,x+.013*s,z-.023,.084,.094),(.414 if s<0 else .467,x+.02*s,z-.024,.092,.101),(.647,x*.78,.014,.117,.123),(.758,x*.61,.017,.102,.112)],dhoti,16,.057)
    loft([(.64,0,.012,.171,.155),(.764,0,.017,.155,.135)],dhoti,17,.07);loft([(.724,0,.025,.163,.142),(.777,0,.027,.161,.139)],'saffron',16,.04)
    fwd=.005 if herder else .095;c=.049+fwd
    loft([(.754,0,.025,.155,.125),(.829,0,.026,.144,.119),(.991,0,.034+fwd*.7,.171,.135),(1.089,0,.04+fwd,.177,.123),(1.145,0,.047+fwd,.087,.079)],shirt)
    for s in (-1,1):poly([[s*.063,1.139,c+.038],[0,1.098,c+.102],[s*.075,1.064,c+.10],[s*.104,1.12,c+.056]],'duckBlue' if herder else 'hem')
    sweep([[0,1.109,c],[0,1.205,c+.007]],[.059,.056],skin,10);face(0,1.301,c+.009,skin,hat='saffron' if herder else 'linen')
    if herder:
        arm([[-.151,1.075,.049],[-.223,.902,.031],[-.224,.806,.166]],skin,shirt);arm([[.15,1.079,.048],[.228,.92,.105],[.285,.991,.20]],skin,shirt)
        sweep([[.34,.032,.24],[.312,.588,.223],[.284,1.01,.208],[.298,1.335,.188]],[.024,.021,.021,.015],'bamboo')
        poly([[-.155,1.084,.026],[-.095,1.151,.031],[-.082,1.11,.128],[-.105,.798,.147],[-.163,.789,.121],[-.122,1.082,.121]],'linen')
        for i in range(4):beam([-.108-i*.015,.8,.14],[-.109-i*.015,.78,.14],.003,'linen',n=4)
    else:
        arm([[-.158,1.077,.118],[-.203,.899,.23],[-.132,.841,.312]],skin,shirt);arm([[.157,1.074,.133],[.215,.911,.204],[.226,.862,.302]],skin,shirt)
        sweep([[-.513,.238,.522],[-.13,.839,.308],[.224,.86,.306],[.434,1.168,.19]],[.022,.024,.022,.018],'wood')
        poly([[-.518,.25,.53],[-.62,.168,.594],[-.757,.19,.465],[-.68,.256,.377]],'steel')


def rail(a,b,h=.49):
    a=np.array(a,float);b=np.array(b,float)
    for t in np.linspace(0,1,max(2,math.ceil(np.linalg.norm(b-a)/.81)+1)):
        p=a+(b-a)*t;beam(p,p+[.035,h+.02,.012],.041,'bamboo',.034,7)
    for y in (.22,h-.09):beam(a+[0,y,0],b+[0,y+.02,0],.026,'bamboo',n=7)


def basket(x,z,r):
    loft([(.03,x,z,r*.67,r*.67),(.115,x,z,r*.92,r*.92),(.215,x,z,r,r)],'twine',14,.018)
    for h,s in [(.06,.71),(.12,.90),(.18,.99),(.218,1)]:band(x,h,z,r*s,r*s,.01,'bamboo',13)
    for j in range(10):
        a=TAU*j/10;ell([x+math.cos(a)*r*.58,.212+(j%2)*.028,z+math.sin(a)*r*.58],[.05,.041,.046],['green','sari','leaf'][j%3],7,5)


def yard():
    for z in (-3.69,-3.48,-3.27):
        beam([4.93,.096,z],[5.87,.096,z+.021],.084,'wood',n=9)
        for x in (4.93,5.87):beam([x-.007,.096,z],[x+.006,.096,z],.077,'bamboo',n=9)
    for z in (-3.58,-3.38):beam([4.94,.229,z],[5.82,.229,z+.015],.086,'wood',n=9)
    beam([5.01,.358,-3.48],[5.8,.358,-3.47],.082,'slat',n=9);rail([5.81,0,-1.47],[7.21,0,-1.52]);rail([8.0,0,-1.52],[9.1,0,-1.68]);basket(3.42,2.47,.205);basket(3.86,2.58,.14)
    c=np.array([4.01,.347,-4.33]);e,h=ring(c,.32,.03,[0,.14,1],'beam',17)
    for i in range(8):
        a=TAU*i/8;beam(c,c+(e*math.cos(a)+h*math.sin(a))*.315,.012,'wood',n=6)
    with place(None,-.50,0,1.1,-7):
        box([0,.043,0],[.31,.087,.26],'shale')
        loft([(.075,0,0,.093,.087),(.12,0,0,.075,.072),(.13,0,0,.055,.055),(.61,0,0,.050,.05),(.688,0,0,.069,.066),(.729,0,0,.052,.05)],'cask',12)
        sweep([[0,.51,0],[.078,.51,0],[.162,.46,0],[.162,.419,0]],[.042,.04,.036,.036],'cask',8);sweep([[.043,.686,0],[-.117,.718,0],[-.237,.661,0],[-.32,.516,0]],[.018,.019,.021,.023],'iron',8)


def hen(pigment):
    for s in (-1,1):
        sweep([[.045,.17,.055*s],[.062,.101,.06*s],[.044,.033,.068*s]],[.016,.009,.008],'brass',6)
        for v in (-1,0,1):beam([.044,.033,s*.069],[.103,.019,s*.069+v*.018],.005,'brass',n=5)
    ell([0,.227,0],[.15,.12,.098],pigment,11,6)
    for s in (-1,1):sweep([[-.124,.22,.06*s],[-.047,.246,s*.082],[.047,.238,s*.074]],[.013,.053,.049],'tileDark' if pigment=='saffron' else 'dust',8)
    sweep([[.057,.257,0],[.087,.315,0],[.115,.377,0]],[.076,.064,.048],pigment,9);ell([.123,.377,0],[.061,.058,.052],pigment,9,5)
    for s in (-1,1):ell([.15,.389,s*.039],[.009,.009,.005],'hair',6,4)
    sweep([[.167,.373,0],[.211,.364,0]],[.022,.001],'hem',7)
    for i in range(3):ell([.092+.026*i,.43+(.006 if i==1 else 0),0],[.019,.025,.012],'sari',7,4)
    ell([.148,.333,0],[.018,.027,.01],'sari',7,4)
    for j in range(5):
        z=(j-2)*.016;sweep([[-.083,.249,z*.8],[-.145,.273,z],[-.201,.328+.012*(j%2),z*1.3],[-.232,.357+.023*(2-abs(j-2)),z*1.51]],[.022,.029,.02,.002],'earth' if j%2==0 else pigment,7)


def goat():
    ell([0,.456,0],[.313,.172,.139],'cowWhite',13,7)
    for x in (-.199,.188):
        for s in (-1,1):
            z=s*.095;sweep([[x,.453,z],[x+.023,.291,z+.008*s],[x-.023,.168,z],[x-.003,.049,z]],[.057,.043,.026,.021],'cowWhite',7);ell([x+.01,.042,z],[.041,.028,.034],'hoof',8,4)
    sweep([[.201,.496,0],[.264,.59,0],[.304,.684,0]],[.108,.08,.062],'cowWhite',10);ell([.332,.695,0],[.106,.092,.074],'calfGold',11,6);ell([.414,.656,0],[.094,.065,.058],'cowWhite',11,6)
    for s in (-1,1):
        sweep([[.29,.761,.045*s],[.257,.826,.063*s],[.205,.861,.067*s]],[.026,.017,.002],'horn',8);sweep([[.303,.719,.048*s],[.27,.697,.087*s],[.243,.677,.127*s]],[.023,.035,.006],'calfGold',7);ell([.365,.726,.063*s],[.015,.014,.006],'hair',7,4)
    sweep([[.425,.611,0],[.419,.571,0],[.407,.541,0]],[.021,.017,.002],'cowWhite',7);sweep([[-.252,.497,0],[-.297,.539,0],[-.308,.605,0]],[.034,.027,.009],'cowWhite',8)


def build():
    ground=-.043
    with place('Farmhouse with a terracotta tile roof',2.07,ground,-5.34,6):house()
    with place('Open corrugated machinery shed',4.99,ground,-5.24,-5):shed()
    with place('Arched polyhouse with seedling beds',7.95,ground,-4.52,-3):polyhouse()
    with place('Biochar retort and feedstock',3.02,ground,-2.12,-9):kiln()
    with place('Red tractor and straw trailer',.87,ground+.010,.04,1):tractor()
    with place('Cow with a brass bell',.015,ground,3.15,-75,.95):cow()
    with place('Calf',.395,ground,4.87,-104,.60):cow(True)
    with place('Farmer gathering rice',-4.03,.019,3.63,40,1.07):paddy_worker()
    with place('Farmer on the footpath',-.038,ground,5.81,38,1.04):farmer(True)
    with place('Farmer tending vegetables',3.28,ground,2.53,-29,1.03):farmer()
    with place('Farmyard implements',0,ground,0):yard()
    with place('Goat by the bamboo fence',6.05,ground,-2.18,-27):goat()
    with place('Two hens outside the farmhouse',0,ground,0):
        for x,z,a,mat in [(1.02,-3.39,-53,'saffron'),(1.46,-3.29,37,'cowWhite')]:
            with place(None,x,0,z,a):hen(mat)


def export():
    data=bytearray();views=[];acc=[];meshes=[];nodes=[]
    def part(raw,target=None):
        data.extend(b'\0'*(-len(data)%4));offset=len(data);data.extend(raw);v={'buffer':0,'byteOffset':offset,'byteLength':len(raw)}
        if target:v['target']=target
        views.append(v);return len(views)-1
    def accessor(a,typ,component,target,limits=False):
        v={'bufferView':part(a.tobytes(),target),'componentType':component,'count':int(a.shape[0]),'type':typ}
        if limits:v.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        acc.append(v);return len(acc)-1
    for name,kinds in groups.items():
        primitives=[]
        for kind,g in kinds.items():
            p=np.concatenate(g.p);n=np.concatenate(g.n);uv=np.concatenate(g.uv);idx=np.concatenate(g.i);ct=5123 if idx.max()<65536 else 5125
            idx=idx.astype('<u2' if ct==5123 else '<u4')
            assert np.isfinite(p).all() and np.max(np.abs(np.linalg.norm(n,axis=1)-1))<1e-4 and idx.max()<len(p)
            primitives.append({'attributes':{'POSITION':accessor(p,'VEC3',5126,34962,True),'NORMAL':accessor(n,'VEC3',5126,34962),'TEXCOORD_0':accessor(uv,'VEC2',5126,34962)},'indices':accessor(idx,'SCALAR',ct,34963),'material':0 if kind=='paint' else 1,'mode':4})
        meshes.append({'name':name,'primitives':primitives});nodes.append({'name':name,'mesh':len(meshes)-1})
    images=[{'name':name,'mimeType':'image/jpeg','bufferView':part(raw)} for name,raw in zip(['Farm surface pigments','Farm surface response','Farm surface grain'],atlases())]
    doc={'asset':{'version':'2.0','generator':'Origin Carbon miniature farm studio'},'scene':0,'scenes':[{'name':'Farm life','nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':meshes,
         'materials':[{'name':'Hand-painted farm surfaces','doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'roughnessFactor':1.,'metallicFactor':1.,'metallicRoughnessTexture':{'index':1}},'normalTexture':{'index':2,'scale':.47}},
         {'name':'Translucent polyhouse film','doubleSided':True,'alphaMode':'BLEND','pbrMetallicRoughness':{'baseColorFactor':[.76,.88,.80,.32],'roughnessFactor':.37,'metallicFactor':.02}}],
         'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'images':images,'textures':[{'source':i,'sampler':0} for i in range(3)],'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(data)}]}
    js=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*(-len(js)%4);data.extend(b'\0'*(-len(data)%4))
    path=ROOT/'public/models/farm-life.glb';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('wb') as out:
        out.write(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(data)));out.write(struct.pack('<II',len(js),0x4e4f534a));out.write(js);out.write(struct.pack('<II',len(data),0x004e4942));out.write(data)
    print(f'{path}: {len(meshes)} grouped models, {sum(sum(len(t) for t in g.i)//3 for kinds in groups.values() for g in kinds.values()):,} triangles, {path.stat().st_size/1048576:.2f} MiB.')


if __name__=='__main__':build();export()
