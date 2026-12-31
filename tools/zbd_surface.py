from pathlib import Path
import json,sys,collections,itertools,math
import numpy as np
from PIL import Image

from shapely import box,Polygon


def optimize(rel,doc,original):
    model=rel/'models/bedrock/vehicle/zbd_100.geo.json'
    tex=rel/'textures/bedrock/vehicle/zbd_100.png'
    im=Image.open(tex).convert('RGBA')
    alpha=im.getchannel('A')
    def opaque(f):
     (x,y),(r,b)=zip(*(sorted((u,u+d)) for u,d in zip(f['uv'],f['uv_size'])))
     return alpha.crop((math.floor(x),math.floor(y),math.ceil(r),math.ceil(b))).getextrema()[0]==255
    def read(f):return json.loads(Path(f).read_bytes())

    bones=doc['minecraft:geometry'][0]['bones']
    orig={b['name']:b for b in original['minecraft:geometry'][0]['bones']}
    def rotation(c):
     x,y,z=np.radians(c.get('rotation',[0]*3))*[-1,1,-1]
     a,b,d=np.cos([x,y,z]);e,f,g=np.sin([x,y,z])
     return np.array([[d,-g,0],[g,d,0],[0,0,1]])@np.array([[b,0,f],[0,1,0],[-f,0,b]])@np.array([[1,0,0],[0,a,-e],[0,e,a]])
    sides=[('east','west'),('down','up'),('north','south')]
    groups=collections.defaultdict(list)
    parents={}
    class Block:
     def __init__(self,c,old,key,i):
      self.c=c;self.key=key;self.id=i
      self.R=rotation(c);self.h=np.array(c['size'])*.5
      pivot=np.array(c.get('pivot',[0]*3))
      self.p=pivot+self.R@(np.array(c['origin'])+self.h-pivot)
      self.span=abs(self.R)@self.h
      self.solid=len(old['uv'])==6 and all(map(opaque,old['uv'].values()))
    for b in bones:
     key=b['name']
     group=key if key.startswith(('move_','trackMov','wheel')) or key in ('root','base','turret','barrel') else parents[b['parent']]
     parents[key]=group
     for i,c in enumerate(b.get('cubes',[])):
      groups[group].append(Block(c,orig[key]['cubes'][i],key,i))
    def clip(poly,a,b,d):
     out=[]
     u,v=poly[-1];p=a*u+b*v-d
     for x,y in poly:
      q=a*x+b*y-d
      if (p>0)!=(q>0):
       t=p/(p-q);out.append((u+t*(x-u),v+t*(y-v)))
      if q<=0:out.append((x,y))
      u,v,p=x,y,q
     return out
    stats=collections.Counter()
    def process(blocks):
     pos=np.array([k.p for k in blocks]);span=np.array([k.span for k in blocks])
     for k in blocks:
      candidates=[blocks[i] for i in np.flatnonzero((abs(pos-k.p)<=span+k.span+.00001).all(axis=1)) if blocks[i] is not k and blocks[i].solid]
      if not candidates:continue
      remove=[]
      for axis,faces in enumerate(sides):
       ax,ay=[j for j in range(3) if j!=axis];w,h=k.h[[ax,ay]]
       for sign,face in zip((-1,1),faces):
        if face not in k.c['uv']:continue
        normal=k.R[:,axis]*sign
        center=k.p+normal*k.h[axis]
        remain=None
        for other in candidates:
         local=other.R.T@(center-other.p)
         axes=other.R.T@k.R
         radius=np.abs(axes[:,ax])*w+np.abs(axes[:,ay])*h
         if np.any(abs(local)>other.h+radius+1e-7):continue
         if np.any(abs(local+sign*axes[:,axis]*1e-5)>other.h+radius+1e-7):continue
         if np.all(abs(local)+radius<=other.h+1e-7):
          remove.append(face);break
         poly=[(-w,-h),(w,-h),(w,h),(-w,h)]
         for j in range(3):
          a,b=axes[j,ax],axes[j,ay]
          for t in (-1,1):
           poly=clip(poly,t*a,t*b,other.h[j]-t*local[j]+1e-9)
           if not poly:break
          if not poly:break
         if len(poly)<3:continue
         area=Polygon(poly)
         if area.area<1e-10:continue
         if not area.is_valid:area=area.buffer(0)
         if remain is None:remain=box(-w,-h,w,h)
         remain=remain.difference(area)
         if remain.area<1e-8:
          remove.append(face);break
      if len(remove)==len(k.c['uv']):remove=remove[:-1]
      for f in remove:del k.c['uv'][f]
      stats[k.key]+=len(remove)
    for blocks in groups.values():process(blocks)
    print('removed',sum(stats.values()),stats.most_common(12))

    from PIL import ImageDraw
    from copy import deepcopy
    from math import ceil,floor

    occupied=Image.new('L',im.size)
    draw=ImageDraw.Draw(occupied)
    def mark(points):
     x,y=zip(*points);draw.rectangle((floor(min(x))-4,floor(min(y))-4,ceil(max(x))+4,ceil(max(y))+4),fill=255)
    # Old LODs are outputs. Including their UVs reserves last run's wheel slots.
    for f in [model,*Path(rel,'models/bedrock/projectile').glob('*.geo.json')]:
     for b in read(f)['minecraft:geometry'][0]['bones']:
      for c in b.get('cubes',[]):
       for side in c['uv'].values():
        u,v=side['uv'];w,h=side['uv_size'];mark([(u,v),(u+w,v+h)])
      if 'poly_mesh' in b:
       m=b['poly_mesh']
       for q in m['polys']:
        mark([(2048*m['uvs'][v[2]][0],2048*(1-m['uvs'][v[2]][1])) for v in q])
    slots=iter([(x,y) for y in range(8,1912,136) for x in range(8,1912,136) if not occupied.crop((x,y,x+134,y+134)).getbbox()])
    for b in bones:
     if not b['name'].startswith('wheel'):continue
     m=b['poly_mesh'];ps=np.array(m['positions'])[:,1:]
     assert len(ps)==40 and len(m['polys'])==38
     # Bake the concentric hub materials in the wheel's own YZ plane.
     x,y=next(slots)
     uv=(ps-ps[8:16].min(0))/np.ptp(ps[8:16],axis=0)*120+7
     def color(q):
      u,v=m['uvs'][q[0][2]]
      return im.getpixel((int(2048*u),int(2048*(1-v))))
     tile=Image.new('RGBA',(134,134),color(m['polys'][11]));d=ImageDraw.Draw(tile)
     for q in m['polys'][11:]:
      d.polygon([tuple(uv[v[0]]) for v in q],fill=color(q))
     im.paste(tile,(x,y))
     # Outer octagon uses the cap's existing winding, including the mirrored right side.
     cap=deepcopy(m['polys'][-3:])
     for q in cap:
      for v in q:
       pt=ps[v[0]]-ps[32:].mean(0)
       i=8+int(np.argmax((ps[8:16]-ps[8:16].mean(0))@pt))
       v[0]=i
       m['uvs'][v[2]]=[(x+uv[i,0])/2048,1-(y+uv[i,1])/2048]
     assert len(set(v[0] for q in cap for v in q))==8
     m['polys']=m['polys'][:11]+cap
     for i,k in enumerate(['positions','normals','uvs']):
      ids={}
      for q in m['polys']:
       for v in q:v[i]=ids.setdefault(v[i],len(ids))
      m[k]=[m[k][j] for j in ids]
    im.save(tex)
