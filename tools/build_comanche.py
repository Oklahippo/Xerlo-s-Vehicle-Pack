# SPDX-License-Identifier: GPL-3.0-only
"""Build the original XVP Comanche mesh and atlas. Requires numpy and Pillow.
Coordinates in metres, +Y up, nose towards -Z. No external models or textures.
"""
import json
from pathlib import Path
from math import pi, cos, sin
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / 'src/main/resources'
ASSETS = ROOT / 'assets/xvp'
V = np.asarray
TAU = 2 * pi
BODY = 'base'
# Painted metal, cockpit, optics, rubber, markings and bare metal.
palette = ('868b90 737980 616870 494f56 2c3239 121820 959ba1 a4abb1 '
           '30454b 24363d 171c21 151718 939988 bbb69a d59e3f a24032 '
           '367c65 425956 527477 393e42 19211e 535647 34372e 747764').split()
atlas = Image.new('RGB', (512, 512), '#343931')
draw = ImageDraw.Draw(atlas)
for i, color in enumerate(palette):
    x, y = i % 8 * 64, i // 8 * 64
    draw.rectangle((x, y, x+63, y+63), '#'+color)
# Cockpit displays and inspection panels. Coordinates are internal atlas pixels.
tiles = {}
def tile(key, x, y, w, h, fill):
    draw.rectangle((x, y, x+w-1, y+h-1), fill)
    tiles[key] = [(x+1,y+1),(x+w-1,y+1),(x+w-1,y+h-1),(x+1,y+h-1)]

for i in range(3):
    x = 128*i
    tile('mfd'+str(i), x, 192, 128, 128, '#252d2a')
    draw.rectangle((x+11,203,x+117,309), '#101a1c', '#637265')
    for j in range(7):
        for a in (195,312):
            draw.rectangle((x+16+j*15,a,x+22+j*15,a+4),'#929a86')
    green = '#80c990'
    if i == 0:
        draw.rectangle((x+17,211,x+109,256),'#3a7481')
        draw.rectangle((x+17,256,x+109,300),'#805a38')
        for j in range(-3,4):
            draw.line((x+47,256+j*11,x+80,256+j*11),'#dee3bd',2)
        draw.line((x+25,252,x+48,252,x+64,265,x+80,252,x+103,252),'#ffc95f',3)
    elif i == 1:
        for r in (14,28,42):
            draw.ellipse((x+64-r,256-r,x+64+r,256+r),outline='#458070')
        for j in range(8):
            draw.line((x+64,256,x+64+42*cos(j*pi/4),256+42*sin(j*pi/4)), '#365445')
        draw.polygon([(x+64,244),(x+56,265),(x+64,261),(x+72,265)],green)
        draw.text((x+16,206),'NAV  042',green)
    else:
        for j in range(6):
            y = 219+j*14
            draw.text((x+16,y-5), ('TQ','RPM','OIL','ENG','TRQ','FUEL')[j],green)
            draw.rectangle((x+48,y,x+86+j*3,y+4),green if j!=2 else '#dfa04c')
for i, label in enumerate(('UNITED STATES ARMY','94-0327','DANGER','RESCUE >')):
    x = (i%2)*256
    y = 320+(i//2)*40
    tile(label,x,y,256,40,'#4d5345')
    font = ImageFont.load_default(size=23 if not i else 30)
    draw.text((x+128,y+19),label,'#252c25',font,anchor='mm')
tile('panel',0,400,256,112,'#464d40')
draw.rounded_rectangle((3,403,252,508),7,outline='#2d342c',width=2)
for x in range(10,250,13):
    for y in (408,503):
        draw.rectangle((x,y,x+2,y+2),'#7b806c')
for x in (38,203):
    draw.rectangle((x,420,x+16,426),'#252c27')
# One-sided cutout glazing. The transparent field shows the actual cockpit.
atlas=atlas.convert('RGBA')
draw=ImageDraw.Draw(atlas)
tile('glass',256,400,256,112,(0,0,0,0))
for i in range(3):
    draw.rectangle((257+i,401+i,510-i,510-i),outline=['#415359','#9ab9c3','#637b84'][i])
for x,y,l in [(267,436,24),(270,445,32),(284,446,15),(441,494,47),(465,492,30),(473,500,15),(365,455,9)]:
    for j in range(0,l,5):
        draw.rectangle((x+j,y-j,x+j+5,y-j+4),'#abc9cf' if j%15 else '#d3e8e6')

tile('vents',384,192,128,128,'#262d27')
for i in range(12):
    draw.line((390,198+i*10,505,198+i*10),'#52594a',4)
# Recessed seams and flush fasteners share the unused upper-right atlas.
for j in range(3):
    x=384
    y=j*64
    tile('skin'+str(j),x,y,128,64,['#575d4c','#505645','#444a3a'][j])
    draw.rectangle((x+1,y+1,x+126,y+62),outline='#343931')
    draw.line((x+3,y+2,x+123,y+2),'#707461')
    for k in range(7,125,11):
        for row in (5,58):
            draw.point((x+k,y+row),'#262924')
            draw.point((x+k,y+row+1),'#8e9482')
    if j==1:
        draw.rounded_rectangle((x+22,y+12,x+92,y+52),4,outline='#373d32')
        draw.rectangle((x+77,y+17,x+87,y+20),'#232720')
        draw.rectangle((x+24,y+46,x+34,y+47),'#a48a4f')
    if j==2:
        for k in range(5):
            draw.line((x+72+k*7,y+11,x+62+k*7,y+31),'#2b3229',3)
for j in range(3):
    q=tiles['mfd'+str(j)]
    tiles['mfd'+str(j)]=[q[1],q[0],q[3],q[2]]
# Neutral low-visibility paint. Keep labels, displays and glazing in colour.
for y in range(112):
    for x in range(256):
        l=95 if x<3 or y<3 or x>=253 or y>=109 else 113
        atlas.putpixel((x,y+400),(l,l+6,l+12,255))
for i in range(3):
    x,y=384,64*i
    ink=['#858b92','#747a81','#62686e'][i]
    draw.rectangle((x,y,x+127,y+63),ink)
    draw.rectangle((x+1,y+1,x+126,y+62),outline='#4c5259',width=2)
    if i==1:
        draw.rectangle((x+22,y+13,x+103,y+50),outline='#575d63',width=2)
        draw.rectangle((x+79,y+18,x+95,y+22),'#41464c')
for y in range(320,400):
    for x in range(512):
        c=atlas.getpixel((x,y))[0]
        atlas.putpixel((x,y), (111,117,124,255) if c>62 else (50,55,62,255))
atlas.save(ASSETS/'textures/bedrock/vehicle/rah_66.png')

bones, tables = {}, {}
def bone(name, pivot=(0,0,0), parent=BODY):
    bones[name] = dict(name=name,pivot=[round(float(a)*16,5) for a in pivot])
    if parent:
        bones[name]['parent'] = parent
    tables[name] = [{},{},{}]
    return name

bone('root',parent=None)
bone(BODY,parent='root')
def face(n, points, color, outward=None):
    pts = V(points,dtype=float)
    normal = np.cross(pts[1]-pts[0],pts[2]-pts[0])
    assert np.linalg.norm(normal)>1e-10, (n,points)
    normal /= np.linalg.norm(normal)
    mesh = bones[n].setdefault('poly_mesh',dict(normalized_uvs=True,positions=[],normals=[],uvs=[],polys=[]))
    coords = tiles[color] if isinstance(color,str) else [(color%8*64+32,color//8*64+32)]*4
    flip = outward is not None and normal @ outward < 0
    if flip:
        normal = -normal
    poly = []
    for pt,(u,v) in zip(pts,coords):
        corner = []
        for table,k,value in zip(tables[n],('positions','normals','uvs'),(pt*16,normal,(u/512,1-v/512))):
            key = tuple(round(float(a),6) for a in value)
            if key not in table:
                table[key] = len(mesh[k])
                mesh[k].append(key)
            corner.append(table[key])
        poly.append(corner)
    assert len(poly)==len(pts)
    mesh['polys'].append(poly[::-1] if flip else poly)

def cap(n, ring, color, direction):
    for j in range(1,len(ring)-1):
        face(n,[ring[0],ring[j],ring[j+1]],color,direction)

def shell(n, rings, colors, ends=True):
    for a,b in zip(rings,rings[1:]):
        mid = np.mean([a,b],axis=(0,1))
        for j in range(len(a)):
            q = [a[j-1],a[j],b[j],b[j-1]]
            face(n,q,colors[j] if isinstance(colors,list) else colors,np.mean(q,axis=0)-mid)
    if ends:
        for a,b in ((rings[0],rings[1]),(rings[-1],rings[-2])):
            cap(n,a,colors[0] if isinstance(colors,list) else colors,np.mean(a,axis=0)-np.mean(b,axis=0))

def rod(n,a,b,r,c,sides=6,r2=None,ends=True):
    assert 4 <= sides <= 8
    a,b = V(a),V(b)
    d = (b-a)/np.linalg.norm(b-a)
    u = np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0])
    u /= np.linalg.norm(u)
    v = np.cross(d,u)
    ring = [cos(TAU*j/sides)*u+sin(TAU*j/sides)*v for j in range(sides)]
    shell(n,[[p+t*h for t in ring] for p,h in ((a,r),(b,r if r2 is None else r2))],c,ends)

def box(n,p,size,c,rot=(0,0,0)):
    def units(v):
        return [round(float(a)*16,5) for a in v]
    def surface(k):
        return dict(uv=[k%8*64+18,k//8*64+18],uv_size=[16,16])
    cube=dict(origin=units(V(p)-V(size)/2),size=units(size),
              uv={k:surface(c) for k in ['north','south','east','west','up','down']})
    if any(rot):
        cube.update(pivot=units(p),rotation=[round(float(r),5) for r in rot])
    bones[n].setdefault('cubes',[]).append(cube)

def beam(n,a,b,w,h,c):
    d=V(b)-V(a)
    length=np.linalg.norm(d)
    rot=np.degrees([np.arcsin(d[1]/length),np.arctan2(d[0],d[2]),0])
    box(n,(V(a)+b)/2,(w,h,length+.003),c,rot)

def frame(n,q,w=.042,c=2):
    for a,b in zip(q,q[1:]+q[:1]):
        beam(n,a,b,w,w,c)

# Keel, waist longerons and tail spar. Sections below close the compound chines.
box(BODY,(0,1.507,.054),(1.063,.139,2.04),2)
beam(BODY,(0,1.174,1),(0,1.485,5.616),.365,.248,2)
for k in (-1,1):
    beam(BODY,(k*.411,.983,-4.13),(k*.812,1.356,-.98),.088,.133,1)
    beam(BODY,(k*.799,1.369,-1),(k*.817,1.395,1.05),.133,.117,1)
    beam(BODY,(k*.815,1.371,1.065),(k*.286,1.352,5.687),.104,.081,1)

    beam(BODY,(k*.503,1.63,-.997),(k*.398,2.788,-.559),.17,.17,2)

def section(z,w,bottom,waist,top,shoulder,foot):
    return [(x,y,z) for x,y in [(-foot,bottom),(foot,bottom),(w,waist),
                                 (shoulder,top),(-shoulder,top),(-w,waist)]]
stations=[
    (-4.672,.391,.671,.986,1.258,.255,.283),
    (-4.27,.492,.61,1.012,1.463,.319,.36),
    (-3.77,.553,.61,1.048,1.731,.335,.411),
    (-3.438,.591,.61,1.105,1.228,.505,.434),
    (-2.295,.91,.61,1.41,1.554,.615,.64),
    (-.973,.91,.61,1.41,1.896,.713,.64),
    (1.126,.91,.61,1.41,2.229,.692,.64),
    (2.487,.742,.795,1.421,2.002,.443,.478),
    (3.151,.621,.851,1.401,1.954,.333,.356),
    (5.57,.327,1.056,1.382,1.848,.184,.197),
    (5.698,.293,1.072,1.37,1.89,.172,.18)]
rings=[section(*r) for r in stations]
for i,(a,b) in enumerate(zip(rings,rings[1:])):
    for j,c in enumerate([2,3,2,0,1,0]):
        if (j==4 and i in (2,3,4)) or (j==1 and i in (1,2,3,4,8)) or (j in (0,2) and i in (4,5)):
            continue
        q=[a[j-1],a[j],b[j],b[j-1]]
        if j in (0,2,3,5) and i in (1,3,4,6,7):
            c='skin0' if j in (3,5) else ('skin1' if i==3 else 'panel')
            if j in (2,3):
                q=q[1:]+q[:1]
        face(BODY,q,c,np.mean(q,axis=0)-np.mean([a,b],axis=(0,1)))
cap(BODY,rings[0],1,(0,0,-1))
cap(BODY,rings[-1],1,(0,0,1))
# Open bays with back walls, bulkheads and structural ribs.
for k in (-1,1):
    for z in (-.973,1.126):
        face(BODY,[(x*k,y,z) for x,y in [(.315,.61),(.64,.61),(.91,1.41),(.315,1.41)]],3,(0,0,-z))
    box(BODY,(k*.316,1.01,.076),(.033,.8,2.10),4)
    box(BODY,(k*.602,1.419,.076),(.60,.032,2.10),3)
    for z in [-.83,-.48,.03,.46,.965]:
        box(BODY,(k*.344,1.01,z),(.045,.761,.048),2)
    for y in [.716,1.338]:
        box(BODY,(k*.375,y,.074),(.042,.039,1.981),7)
    for z in [-2.295,-.973]:
        face(BODY,[(x*k,y,z) for x,y in [(.055,.61),(.64,.61),(.91,1.41),(.055,1.41)]],3,(0,0,1 if z<-2 else -1))
    box(BODY,(k*.066,.946,-1.634),(.034,.675,1.322),4)
    box(BODY,(k*.447,1.303,-1.634),(.793,.048,1.322),3)
    for z in [-2.187,-2.03,-1.346,-1.117]:
        box(BODY,(k*.42,1.262,z),(.663,.055,.056),7)
    beam(BODY,(k*.533,1.164,-2.273),(k*.702,1.164,-2.273),.026,.039,12)
    box(BODY,(k*.091,.922,-1.68),(.02,.395,.606),2)
    box(BODY,(k*.174,1.228,-1.657),(.036,.046,1.156),12)
    for i in (1,2,3):
        a,b=stations[i],stations[i+1]
        face(BODY,[(k*.296,.61,a[0]),(k*a[6],.61,a[0]),(k*b[6],.61,b[0]),(k*.296,.61,b[0])],2,(0,-1,0))
    box(BODY,(k*.298,.829,-3.282),(.028,.437,1.975),3)
    for z in (-4.081,-3.647,-2.51):
        box(BODY,(k*.273,.83,z),(.027,.402,.051),7)
box(BODY,(0,.625,-1.634),(.132,.03,1.322),2)
box(BODY,(0,1.078,-3.282),(.60,.082,1.975),3)
for z in (-4.27,-2.295):
    box(BODY,(0,.83,z),(.592,.44,.022),4)
# The window perimeter follows the broken sill and the two sloping roof lines.
front=bone('move_frontdoor',(.325,2.49,-2.83))
rear=bone('move_backdoor',(-.411,2.606,-1.63))
for key in (BODY,front,rear):
    bone('move_pane_'+key,parent=key)
wind=[(-.29,2.448,-3.046),(.29,2.448,-3.046),(.335,1.731,-3.77),(-.335,1.731,-3.77)]
face('move_pane_base',wind,'glass',(0,0,-1))
frame(BODY,wind,.054,2)
beam(BODY,(.28,1.742,-3.778),(.238,2.301,-3.21),.018,.019,4)
for z,w,h,z1,w1,h1 in [(-3.046,.29,2.448,-2.295,.397,2.564),(-2.295,.397,2.564,-.973,.45,2.655)]:
    shell(BODY,[[(-a,b,c),(a,b,c),(a,b+.046,c),(-a,b+.046,c)] for a,b,c in [(w,h,z),(w1,h1,z1)]],1)
for k in (-1,1):
    a=(k*.335,1.731,-3.77)
    b=(k*.505,1.228,-3.438)
    c=(k*.615,1.554,-2.295)
    d=(k*.713,1.896,-.973)
    e=(k*.45,2.655,-.973)
    f=(k*.397,2.564,-2.295)
    g=(k*.29,2.448,-3.046)
    h=(k*.327,2.489,-2.781)
    m=(k*.54,1.847,-2.484)
    t=(k*.567,1.793,-2.162)
    u=(k*.637,1.606,-1.992)
    for q,n in [([g,h,c,b],front if k>0 else BODY),([g,b,a],front if k>0 else BODY),
                ([h,f,t,m],BODY),([f,e,d,u],rear if k<0 else BODY)]:
        face('move_pane_'+n,q,'glass',(k,0,0))
    frame(front if k>0 else BODY,[g,h,c,b,a],.047,2)
    frame(rear if k<0 else BODY,[f,e,d,u],.047,2)
    face(BODY,[m,t,u,c],1,(k,0,0))
    face(BODY,[c,u,d],1,(k,0,0))
    beam(BODY,h,f,.053,.053,2)
    beam(BODY,m,t,.042,.045,3)
    beam(BODY,(k*.51,1.163,-3.451),(k*.584,1.26,-3.986),.022,.026,7)
    beam(BODY,(k*.565,1.375,-2.919),(k*.59,1.436,-2.729),.024,.034,4)
    beam(BODY,(k*.652,1.645,-1.885),(k*.678,1.703,-1.691),.026,.034,4)
# Wedge spine with two recessed triangular intake mouths and aft exhaust slots.
shell(BODY,[section(*r) for r in [
    (-.974,.714,1.77,1.898,2.703,.45,.52),(-.624,.792,1.811,2.121,3.01,.379,.58),
    (.566,.823,1.902,2.174,3.035,.387,.593),(1.278,.751,1.984,2.174,2.814,.282,.571),
    (1.724,.666,1.947,2.107,2.334,.287,.473),(2.79,.49,1.696,1.958,2.051,.163,.362)]],[1,2,2,0,0,1])
for k in (-1,1):
    def pt(x,y,z):
        return (k*x,y,z)
    a,b,c,d=pt(.689,1.949,-.706),pt(.969,2.099,-.571),pt(.803,2.306,-.315),pt(.635,2.359,-.357)
    e,f,g,h=pt(.827,1.805,.238),pt(1.039,2.102,.419),pt(.858,2.484,.762),pt(.558,2.799,.871)
    for q in [[a,b,f,e],[b,c,g,f],[c,d,h,g],[a,e,h,d]]:
        face(BODY,q,1 if q[0]!=c else 0,(k,0,0))
    center=np.mean([a,b,c,d],axis=0)
    inside=[center+(V(o)-center)*.846+[.032*k,0,-.031] for o in (a,b,c,d)]
    for j in range(4):
        face(BODY,[[a,b,c,d][j-1],[a,b,c,d][j],inside[j],inside[j-1]],2,(k,0,-1))
    face(BODY,inside,5,(k,0,-1))
    beam(BODY,pt(.672,2.096,-.598),pt(.982,2.099,-.579),.027,.028,1)
    r=[pt(.513,1.905,2.597),pt(.754,2.061,2.059),pt(.673,2.271,1.686),pt(.428,2.385,1.543)]
    for j,color in enumerate([2,2,1,0]):
        face(BODY,[[e,f,g,h][j-1],[e,f,g,h][j],r[j],r[j-1]],color,(k,0,0))
    face(BODY,r,4,(k,0,1))
    q=[pt(.665,2.011,2.346),pt(.776,2.077,2.08),pt(.689,2.251,1.731),pt(.569,2.198,2.012)]
    face(BODY,q,5,(k,0,1))
    frame(BODY,q,.028,2)
    beam(BODY,pt(.595,2.118,2.179),pt(.735,2.17,1.901),.026,.029,3)

# Staggered tandem seats, rails, cushions, pedals, collectives and instrument hoods.
for i in range(2):
    z=-2.94+1.49*i
    y=1.14+.234*i
    box(BODY,(0,y-.043,z),(.455,.112,.524),4)
    box(BODY,(0,y+.026,z),(.397,.065,.486),19)
    beam(BODY,(0,y+.029,z+.186),(0,y+.799,z+.324),.471,.104,4)
    beam(BODY,(0,y+.152,z+.145),(0,y+.753,z+.252),.368,.073,19)
    box(BODY,(0,y+.853,z+.313),(.337,.214,.157),3,(-9,0,0))
    box(BODY,(0,y+.858,z+.244),(.274,.162,.07),10,(-9,0,0))
    for k in [-1,1]:
        beam(BODY,(k*.222,y+.11,z+.217),(k*.222,y+.892,z+.366),.048,.051,2)
        beam(BODY,(k*.153,y+.756,z+.194),(k*.082,y+.259,z+.106),.052,.026,7)
        box(BODY,(k*.141,y+.662,z+.168),(.063,.061,.039),4)
        box(BODY,(k*.166,y+.062,z-.169),(.078,.047,.105),2)
        box(BODY,(k*.344,y+.126,z-.122),(.176,.253,.805),3)
        for j in range(3):
            box(BODY,(k*.343,y+.261,z-.42+j*.237),(.156,.023,.211),4)
            for col in range(3):
                box(BODY,(k*(.303+.039*col),y+.28,z-.457+j*.237),(.019,.027,.038),[7,12,15 if j==2 else 7][col])
            box(BODY,(k*.341,y+.279,z-.367+j*.237),(.107,.015,.042),9)
        beam(BODY,(k*.132,y-.016,z-.364),(k*.132,y+.089,z-.574),.032,.034,2)
        box(BODY,(k*.132,y+.112,z-.58),(.141,.039,.113),4,(31,0,0))
        beam(BODY,(k*.288,y+.248,z+.086),(k*.288,y+.368,z-.193),.048,.046,3)
        beam(BODY,(k*.288,y+.368,z-.193),(k*.272,y+.491,z-.22),.059,.062,4)
        box(BODY,(k*.272,y+.495,z-.225),(.05,.021,.047),15 if k>0 else 7)
    h=1.776+i*.309
    z0=-3.49+1.359*i
    box(BODY,(0,h-.229,z0-.082),(.777,.455,.158),4)
    box(BODY,(0,h+.003,z0-.039),(.806,.042,.246),3)
    for j in range(3):
        x=(j-1)*.251
        box(BODY,(x,h-.144,z0+.012),(.245,.253,.039),10)
        face(BODY,[(x-.114,h-.031,z0+.033),(x+.114,h-.031,z0+.033),
                   (x+.114,h-.256,z0+.033),(x-.114,h-.256,z0+.033)],'mfd'+str(j),(0,0,1))
        for col in range(4):
            box(BODY,(x-.076+col*.051,h-.286,z0+.023),(.035,.021,.035),[7,16,7,2][col])
    for k in (-1,1):
        box(BODY,(k*.252,h-.359,z0+.022),(.193,.071,.038),3)
        for j in range(4):
            box(BODY,(k*(.183+j*.046),h-.358,z0+.049),(.022,.04,.024),[14,7,12,12][j])
    box(BODY,(0,h-.36,z0+.031),(.211,.091,.061),10)
    for j in range(3):
        box(BODY,(0,h-.332-.027*j,z0+.064),(.151-j*.021,.009,.008),16)
    box(BODY,(0,h+.038,z0-.091),(.215,.052,.134),4)
    beam(BODY,(-.122,h+.043,z0-.104),(-.122,h+.187,z0-.141),.014,.016,3)
    beam(BODY,(.122,h+.043,z0-.104),(.122,h+.187,z0-.141),.014,.016,3)
    face('move_pane_base',[(-.121,h+.19,z0-.141),(.121,h+.19,z0-.141),(.121,h+.043,z0-.104),(-.121,h+.043,z0-.104)],'glass',(0,0,-1))

# Stepped sensor head and three-barrel gun. The aft cradle is open underneath.
for low,high,r,t,c in [(.616,.735,.265,.39,2),(.735,.982,.39,.481,1),
                       (.982,1.286,.481,.274,0),(1.286,1.342,.215,.253,3),
                       (1.342,1.431,.26,.163,1)]:
    rod(BODY,(0,low,-4.572),(0,high,-4.572),r,c,8,t,ends=low==.616 or high==1.431)
box(BODY,(0,1.418,-4.628),(.201,.049,.216),1,(-4,0,0))
beam(BODY,(0,1.03,-5.031),(0,1.212,-4.912),.272,.034,3)
beam(BODY,(0,1.047,-5.036),(0,1.19,-4.944),.221,.018,9)
turret=bone('turret',(0,.362,-3.911))
barrel=bone('barrel',(0,.362,-4.092),turret)
rod(turret,(0,.218,-3.911),(0,.62,-3.911),.147,2,8,.245)
rod(barrel,(-.118,.362,-4.092),(.118,.362,-4.092),.092,4,8)
for j in range(3):
    a=pi/2+j*TAU/3
    x=.044*cos(a)
    y=.362+.044*sin(a)
    box(barrel,(x,y,-4.702),(.038,.038,1.232),19,(0,0,-120*j))
    box(barrel,(x,y,-5.32),(.025,.025,.008),5,(0,0,-120*j))
for z in [-4.21,-4.374,-5.221]:
    rod(barrel,(0,.362,z),(0,.362,z-.056),.073,4,6)
for k in (-1,1):
    lid=bone('move_cradle'+str(k),(.296*k,.61,-3.282))
    box(lid,(k*.148,.624,-3.2825),(.296,.028,1.975),2)
    beam(lid,(k*.244,.662,-4.121),(k*.244,.662,-2.41),.026,.035,3)
    box(BODY,(k*.258,.871,-3.909),(.05,.341,.173),4)
    beam(BODY,(k*.238,1.021,-3.406),(k*.238,.996,-2.501),.042,.043,7)

# Five blades with wide roots, droop and swept tips
main=bone('move_main',(0,3.172,-.461))
rod(BODY,(0,2.809,-.461),(0,3.169,-.461),.276,4,8,.217)
rod(BODY,(0,2.932,-.461),(0,3.131,-.461),.484,2,8,.316)
rod(main,(0,3.046,-.461),(0,3.28,-.461),.364,3,8,.413)
rod(main,(0,3.278,-.461),(0,3.456,-.461),.182,4,8)
rod(main,(0,3.394,-.461),(0,3.509,-.461),.331,2,8,.495)
rod(main,(0,3.509,-.461),(0,4.108,-.461),.495,1,8,.251)
rod(main,(0,4.108,-.461),(0,4.135,-.461),.251,0,8,.191)
for j in range(5):
    a=j*TAU/5
    def blade(r,h,w=0):
        return (cos(a)*r-sin(a)*w,h,-.461+sin(a)*r+cos(a)*w)
    beam(main,blade(.206,3.179),blade(.867,3.188),.218,.135,3)
    beam(main,blade(.469,3.207),blade(.947,3.186),.286,.097,1)
    beam(main,blade(.866,3.186),blade(5.591,3.056),.371,.048,2)
    beam(main,blade(5.55,3.057),blade(5.919,3.047,.145),.32,.049,3)
    beam(main,blade(5.866,3.05,.12),blade(5.919,3.047,.145),.322,.051,7)

# Common canted tail frame. The fan spins around its own local shaft.
cy,cz=1.726,6.387
emp=bone('move_empennage',(0,1.42,5.52))
tail=bone('move_tail',(0,cy,cz),emp)
def radial(a,r,x):
    return (x,cy+r*cos(a),cz+r*sin(a))
outline=[(.837,.492),(.21,1.209),(-.206,1.382),(-.823,.521),(-.823,-.487),
         (-.305,-1.011),(.328,-1.01),(.837,-.516)]
def contour(i):
    a=TAU*(i+.5)/8
    y,z=outline[i%8]
    return [radial(a,.726,-.206),radial(a,.726,.206),radial(a,.78,.227),
            (.132,cy+y,cz+z),(-.132,cy+y,cz+z),radial(a,.78,-.227)]
for i in range(8):
    u,v=contour(i),contour(i+1)
    for j,c in enumerate([1,3,0,1,2,1]):
        face(emp,[u[j-1],u[j],v[j],v[j-1]],c)
rod(tail,(-.234,cy,cz),(.234,cy,cz),.186,2,8)
for j in range(8):
    a=TAU*j/8
    box(tail,radial(a,.412,0),(.067,.49,.114),3,(-45*j,0,0))
for k in (-1,1):
    rod(emp,(k*.231,cy,cz),(k*.266,cy,cz),.174,1,8,.124)
    for a in (-.611,1.355,3.793):
        beam(emp,radial(a,.16,k*.203),radial(a,.744,k*.203),.033,.031,2)
shell(emp,[[(-w,y,z0),(w,y,z0),(w*.52,y,z1),(-w*.52,y,z1)] for y,w,z0,z1 in
           [(2.502,.155,5.633,7.017),(2.684,.144,5.799,7.121),(3.702,.066,6.808,7.631)]],[0,1,1,2])
box(emp,(0,3.699,7.22),(2.856,.079,.779),1,(2,0,0))
for k in (-1,1):
    beam(emp,(k*1.402,3.692,6.668),(k*1.402,3.574,7.803),.05,.146,2)
    box(emp,(k*1.405,3.711,6.742),(.056,.035,.106),15 if k<0 else 16)
    q=[(k*.129,3.33,6.565),(k*.119,3.33,7.294),(k*.124,3.185,7.294),(k*.134,3.185,6.565)]
    face(emp,q if k>0 else [q[1],q[0],q[3],q[2]],'94-0327',(k,0,0))

# Outboard knee, aft brace, two-piece folded main gear doors
for k in (-1,1,0):
    p=(.632*k,.816,-1.961) if k else (0,1.211,5.251)
    n=bone('move_gear'+str(k),p) if k else bone('move_tailgear',p)
    x,y,z=(1.003*k,.274,-1.681) if k else (0,.197,5.236)
    if k:
        beam(BODY,(k*.676,1.294,-1.961),p,.084,.093,2)
        beam(BODY,(k*.659,1.26,-1.813),(p[0],p[1]+.079,-1.813),.075,.085,3)
    ankle=(.888*k,y,z)
    beam(n,p,ankle,.099,.108,7)
    beam(n,p,V(p)*.349+V(ankle)*.651,.139,.146,2)
    beam(n,(p[0],p[1]+.079,-1.813 if k else 5.244),ankle,.062,.066,12)
    rod(n,(x-.139,y,z),(x+.139,y,z),.065,3)
    rod(n,(x-.072,y,z),(x+.072,y,z),y,11,8)
    for side in (-1,1):
        rod(n,(x+.072*side,y,z),(x+.081*side,y,z),y*.605,7,8)
        rod(n,(x+.081*side,y,z),(x+.096*side,y,z),y*.364,3,8)
        rod(n,(x+.096*side,y,z),(x+.103*side,y,z),y*.171,6,6)
    if k:
        fair=bone('move_fairing'+str(k),(.91*k,1.41,-1.634))
        cover=bone('move_cover'+str(k),(.066*k,.61,-1.634))
        q=[(k*x,y,z) for x,y,z in [(.91,1.41,-2.295),(.91,1.41,-.973),(.64,.61,-.973),(.64,.61,-2.295)]]
        face(fair,q,'skin1',(k,0,0))
        face(fair,[(x-.029*k,y,z) for x,y,z in q],3,(-k,0,0))
        beam(fair,(k*.632,.622,-2.295),(k*.632,.622,-.973),.033,.026,2)
        fold=bone('move_fold'+str(k),(.353*k,.61,-1.634),cover)
        box(cover,(k*.2095,.624,-1.634),(.287,.028,1.322),2)
        box(fold,(k*.4965,.624,-1.634),(.287,.028,1.322),2)
        box(cover,(k*.219,.651,-1.634),(.032,.034,1.208),3)
    else:
        for k in (-1,1):
            q=[(k*.356,.851,3.151),(k*.197,1.056,5.57),(k*.166,1.056,5.57),(k*.166,.851,3.151)]
            face(BODY,q,2,(0,-1,0))
            box(BODY,(k*.17,1.151,4.903),(.021,.437,1.339),3)
            cover=bone('move_taildoors'+str(k),(k*.166,1.001,4.902))
            face(cover,[(k*.166,.943,4.237),(k*.166,1.056,5.57),(0,1.056,5.57),(0,.943,4.237)],2,(0,-1,0))
        beam(BODY,(0,.851,3.151),(0,.943,4.237),.332,.02,2)
        box(BODY,(0,1.38,4.887),(.34,.036,1.357),4)

# Stub wings, twin Stinger rails, nineteen-cell pods and internal launchers.
for s in (-1,1):
    beam(BODY,(.823*s,1.856,-.06),(2.321*s,1.804,.105),.951,.125,1)
    beam(BODY,(.856*s,1.885,-.441),(2.32*s,1.846,-.299),.181,.103,0)
    box(BODY,(s*2.321,1.806,.108),(.073,.169,.942),2)
    box(BODY,(s*2.355,1.854,-.318),(.042,.054,.122),15 if s<0 else 16)
    box(BODY,(s*1.792,1.594,.065),(.164,.364,.704),2)
    box(BODY,(s*1.792,1.421,.06),(.263,.075,1.105),3)
    x=s*1.792
    rod(BODY,(x,1.18,-.766),(x,1.18,.858),.217,2,8)
    for z in [-.781,-.45,.565,.834]:
        rod(BODY,(x,1.18,z),(x,1.18,z+.039),.222,3,8,ends=z<-.75)

    for j in range(19):
        count=1 if j==0 else 6 if j<=6 else 12
        a=TAU*j/count
        r={1:0,6:.076,12:.151}[count]
        u,y=x+r*cos(a),1.18+r*sin(a)
        key=bone('move_rocket'+str(2*j+int(s>0)),(u,y,-.809))
        for n,z,r,c in [(BODY,-.783,.034,5),(key,-.788,.024,13)]:
            cap(n,[(u+r*cos(i*TAU/4+pi/4),y+r*sin(i*TAU/4+pi/4),z) for i in range(4)],c,(0,0,-1))
    # Wingtip rails are outside the end plate.
    box(BODY,(s*2.382,1.809,.008),(.124,.353,1.047),2)
    for j in range(2):
        x=s*2.512
        y=1.681+j*.251
        box(BODY,(s*2.431,y,.036),(.067,.099,1.207),3)
        n=bone('move_air'+str(j*2+int(s>0)),(x,y,0))
        box(n,(x,y,.024),(.091,.091,1.563),0)
        box(n,(x,y,-.797),(.071,.071,.09),4)
        box(n,(x,y,-.623),(.094,.094,.047),13)
        for z in (-.54,.734):
            for a in (45,-45):
                box(n,(x,y,z),(.228,.012,.107),2,(0,0,a))
    # All points authored in the CLOSED pose. Door and rack share a single axis.
    bay=bone('move_bay'+str(s),(.91*s,1.41,.0765))
    rail=bone('move_rail'+str(s),(.91*s,1.41,.0765),bay)
    q=[(s*x,y,z) for x,y,z in [(.91,1.41,-.973),(.91,1.41,1.126),(.64,.61,1.126),(.64,.61,-.973)]]
    face(bay,q,'skin0',(s,0,0))
    inner=[(x-.033*s,y,z) for x,y,z in q]
    face(bay,inner,3,(-s,0,0))
    for i in range(4):
        face(bay,[q[i-1],q[i],inner[i],inner[i-1]],2)
    for z in (-.618,.712):
        beam(rail,(s*.813,1.289,z),(s*.632,.716,z),.053,.038,2)
        beam(rail,(s*.768,1.368,z),(s*.574,.78,z),.033,.045,7)
    for j in range(3):
        x=s*(.521+(.049 if j==1 else 0))
        y=1.248-.206*j
        box(rail,(x+s*.108,y,.048),(.051,.07,1.558),2)
        for z in (-.618,.712):
            beam(rail,(x+s*.093,y,z),(s*(.826-.067*j),y,z),.047,.047,1)
        n=bone('move_at'+str(2*j+int(s>0)),(x,y,0),rail)
        box(n,(x,y,.021),(.136,.136,1.621),1)
        box(n,(x,y,-.831),(.108,.108,.086),6)
        box(n,(x,y,-.888),(.082,.082,.041),9)
        box(n,(x,y,-.687),(.139,.139,.041),14)
        for z in (.23,.737):
            for a in (45,-45):
                box(n,(x,y,z),(.207,.012,.137),3,(0,0,a))

geometry={'format_version':'1.16.0','minecraft:geometry':[{
    'description':dict(identifier='geometry.rah_66',texture_width=512,texture_height=512,
                       visible_bounds_width=19,visible_bounds_height=7,visible_bounds_offset=[0,2,0]),
    'bones':list(bones.values())}]}
target = ASSETS/'models/bedrock/vehicle/rah_66.geo.json'
target.write_text(json.dumps(geometry,separators=(',',':')),encoding='utf8')
polys = [p for b in bones.values() for p in b.get('poly_mesh',{}).get('polys',[])]
cubes=sum(len(b.get('cubes',[])) for b in bones.values())
print(len(bones),'bones',cubes,'cubes',12*cubes+sum(len(p)-2 for p in polys),'triangles',target.stat().st_size,'bytes')

