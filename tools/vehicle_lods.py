# SPDX-License-Identifier: GPL-3.0-only
"""Vehicle-specific part schedules and hand-drawn station profiles, in Bedrock units.
Indices refer to the grouped LOD0 export. Never collapse or relocate shell vertices.
"""
from copy import deepcopy
from math import cos, sin, tau, sqrt
import json


def triangles(bones):
    return sum(2*len(c['uv']) for b in bones for c in b.get('cubes',[]))+sum(
        len({v[0] for v in p})-2 for b in bones for p in b.get('poly_mesh',{}).get('polys',[]))


class Parts:
    def __init__(self, geo):
        self.b = {b['name']:b for b in geo['bones']}
        self.source={k:b.get("cubes",[]) for k,b in self.b.items()}
        self.w,self.h = [geo['description']['texture_'+k] for k in ('width','height')]

    def keep(self, keys, *indices):
        for key in keys.split():
            b=self.b[key]
            cubes=self.source[key]
            b['cubes']=[cubes[i] for group in indices for i in ([group] if isinstance(group,int) else group)]

    def omit(self, *patterns):
        for k,b in self.b.items():
            if any(k==p or (p.endswith('*') and k.startswith(p[:-1])) for p in ' '.join(patterns).split()):
                b.pop('cubes',None)
                b.pop('poly_mesh',None)

    def panels(self,keys,sides):
        for key in keys.split():
            for cube in self.b[key].get('cubes',[]):
                uv={s:v for s,v in cube['uv'].items() if s in sides.split()}
                if uv:cube['uv']=uv

    def face(self, key, pts, color):
        m=self.b[key].setdefault('poly_mesh',dict(normalized_uvs=True,positions=[],normals=[],uvs=[],polys=[]))
        x,y=color
        uv=[(x+.5)/self.w,1-(y+.5)/self.h] if m['normalized_uvs'] else [x+.5,y+.5]
        a,b,c=pts[:3]
        u,v=[[j-i for i,j in zip(a,p)] for p in (b,c)]
        n=[u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
        length=sqrt(sum(t*t for t in n))
        poly=[[len(m['positions'])+i,len(m['normals']),len(m['uvs'])] for i in range(len(pts))]
        m['positions'].extend(pts)
        m['normals'].append([round(t/length,6) for t in n])
        m['uvs'].append(uv)
        m['polys'].append(poly if len(poly)==4 else poly+[poly[-1]])

    def loft(self,key,rings,color,cap=None):
        # Rings are counterclockwise when seen from the positive end of the axis.
        for a,b in zip(rings,rings[1:]):
            for i in range(len(a)):
                self.face(key,[a[i-1],a[i],b[i],b[i-1]],color)
        for ring in (rings[0][::-1],rings[-1]):
            for i in range(1,len(ring)-1):
                self.face(key,[ring[0],ring[i],ring[i+1]],cap or color)

    def body(self,key,stations,color,cap=None):
        rings=[]
        for z,x,w,lo,hi in stations:
            d=(hi-lo)*.22
            rings.append([[x+u*w,y,z] for u,y in ((-.68,lo),(.68,lo),(1,lo+d),(1,hi-d),(.62,hi),(-.62,hi),(-1,hi-d),(-1,lo+d))])
        self.loft(key,rings,color,cap)

    def tyre(self,key,x,y,z,width,r,color):
        self.loft(key,[[[a,y+r*cos(tau*i/8),z+r*sin(tau*i/8)] for i in range(8)] for a in (x-width/2,x+width/2)],color)


# Profile points are (height, longitudinal position) around each idler and sprocket.
BELTS={
 'borsuk':[(17.5,-46),(15,-51),(10,-52.6),(5.5,-49),(.7,-32),(.7,32),(5,46),(10,49.8),(15,48),(17.5,44)],
 'kf51':[(19,-52),(16,-57),(11,-57),(3,-47),(.8,-42),(.8,36),(2,41),(10,52),(16,53),(19,49)],
 'kurganets_25':[(19,-45),(16,-50),(11,-50.5),(2,-36),(.65,-33),(.65,37),(2,41),(10,50),(16,51),(19,46)],
 'zbd_100':[(17.4,-45),(15,-50),(10,-50),(2,-37),(.65,-34),(.65,37),(2,40),(9,54),(15,54),(17.4,50)]}


def chassis(p,name,l):
    profile=BELTS[name]
    root=p.b['root']
    for side in 'LR':
        link=p.b['trackMov'+side+'0']
        x=link['pivot'][0]
        belt=link['cubes'][0]
        half=belt['size'][0]/2
        f=belt['uv']['north']
        ink=[a+b/2 for a,b in zip(f['uv'],f['uv_size'])]
        # Continuous belt with a hollow centre. Wheel meshes all share the fixed root.
        loops=[]
        for y,z in profile:
            dy,dz=y-10,z-max(-40,min(40,z))
            scale=.62/sqrt(dy*dy+dz*dz)
            loops.append([[x+s*half,y+t*dy*scale,z+t*dz*scale] for s,t in ((-1,1),(1,1),(1,-1),(-1,-1))])
        for a,b in zip(loops,loops[1:]+loops[:1]):
            for j in range(4):
                p.face('root',[a[j-1],a[j],b[j],b[j-1]],ink)
        for key,b in p.b.items():
            if not key.startswith('wheel'+side):continue
            m=b['poly_mesh']
            if l>=3:
                wx,wy,wz=b['pivot']
                radius=5.65 if name=='kf51' and wy<10 else max(abs(pt[1]-wy) for pt in m['positions'])
                direction=1 if wx>0 else -1
                outer=wx+direction*half*.9
                ring=[[outer,wy+radius*cos(tau*index/8),wz+radius*sin(tau*index/8)] for index in range(8)]
                if direction<0:ring.reverse()
                horizontal,vertical=m['uvs'][0]
                paint=(int(horizontal*p.w),int((1-vertical)*p.h))
                for index in (1,3,5):
                    p.face('root',[ring[0],*ring[index:index+3]],paint)
                if l==3 and name!='borsuk':
                    for start,end in zip(ring,ring[1:]+ring[:1]):
                        p.face('root',[start,[wx,*start[1:]],[wx,*end[1:]],end],ink)
                continue
            dst=root['poly_mesh']
            fields=('positions','normals','uvs')
            assert dst['normalized_uvs']==m['normalized_uvs']
            off=[len(dst[k]) for k in fields]
            dst['polys'].extend([[[i+d for i,d in zip(v,off)] for v in poly] for poly in m['polys']])
            for k in fields:dst[k].extend(m[k])
            if l==1:root.setdefault('cubes',[]).extend(b.get('cubes',[]))
            elif name=='kf51':
                wx,wy,wz=b['pivot']
                p.tyre('root',wx,wy,wz,6.2,5.65 if wy<10 else 4.8,ink)
    # Remove SBW dynamic groups entirely, so no link alignment or wheel rotation runs.
    for k in list(p.b):
        if k.startswith(('wheelL','wheelR','trackMov')):del p.b[k]


def borsuk(p,l):
    K,D=p.keep,p.omit
    for k in p.b:
        if k.startswith('bench_'):K(k,[0,2,3,5,7] if l==1 else [3,5])
    if l==1:
        K('driver_seat station_left_seat station_right_seat',range(9))
        K('dash station_left station_right',range(12))
        D('power_bay')
    if l>=2:
        K('front_a front_b',0,9,10,27,30,31,45,46)
        K('move_ramp',range(6),8,12,16,38,39,47,49,50)
        K('skirting',[i+j for j in (0,36) for i in (0,1,2,4,9,14,19,24)])
        K('driver_seat station_left_seat station_right_seat',range(6))
        K('dash station_left station_right',range(8))
        D('power_bay side_detail ceiling threshold')
        K('interior',range(8))
    if l>=3:
        D('cooling_outer small_plates left_prop right_prop threshold ceiling left_suspension right_suspension')
        K('crew_floor',0,2,4,11)
        K('side_pod',range(10))
        K('interior',range(2))
        K('left_duct right_duct cooling_main',0)
        K('left_rear right_rear',range(4))
        K('move_driver_lid',0,1)
    if l==4:
        D('skirting cooling_main left_duct right_duct crown_trim access surface roof_trim left_edging right_edging front_a front_b door_rebate')
        K('move_ramp',range(4))
        K('station_left_seat station_right_seat driver_seat dash station_left station_right',0,1)
        K('left_quarter right_quarter',0,1)
        K('move_round0 move_round1',0)


def panther(p,l):
    K,D=p.keep,p.omit
    if l==1:
        D('move_cartridge')
        K('driver_station commander_station gunner_station',range(10))
    if l>=2:
        D('move_cartridge feed_tray move_rammer move_extension move_piston running_L running_R')
        K('driver_station commander_station gunner_station',range(3))
        K('bow',range(10),38,39,40,range(41,51),range(78,85))
        K('roof_fittings',range(8))
    if l>=3:
        D('roof_fittings breech move_breech_block move_blast_door')
        K('bow',0,38,39,78,79,range(81,85))
        K('engine',range(6))
        K('gun_tube',range(23,31))
        K('move_launcher panoramic passengerWeaponStationPitch',range(5))
        K('passengerWeaponStationYaw',0,2,8,9,10,14)
        K('move_round0 move_round1 move_round2 move_round3',0)
    if l==4:
        D('bay skirt_L skirt_R')
        for side,sign in [('L',1),('R',-1)]:
            p.loft('skirt_'+side,[[[sign*x,y,z] for y,z in ((28,-62),(15,-55),(15,59),(28,64))] for x in (26.5,29.1)],(1,63))
        K('passengerWeaponStationYaw',0,2)
        K('passengerWeaponStationPitch move_launcher',0,1)
        K('engine',0,1)
        K('driver_station commander_station gunner_station move_driver panoramic move_hatch_commander move_hatch_gunner',0)
        K('turret',range(9))
        K('roof_shell',range(6))


def kurgan(p,l):
    K,D=p.keep,p.omit
    for k in p.b:
        if k.startswith('troop_'):K(k,range(6) if l==1 else [0,1,2])
    if l==1:
        D('roof_services stowage crew_storage powerpack_mockup')
        K('driver_station commander_station operator_station',range(16))
    if l>=2:
        D('roof_services headliner crew_storage stowage powerpack_mockup deck_tubes left_panel_joints right_panel_joints')
        K('driver_station commander_station operator_station',range(6))
        K('left_rear_grille right_rear_grille left_headlights right_headlights upper_trim',range(5))
        K('forward_deck left_nose right_nose rack_L rack_R cheek_L cheek_R',range(8))
        K('floor_pan engine_partition',0,1,2)
    if l>=3:
        K('left_aft right_aft',0,1,2)
        for k in ('left_aft','right_aft'):p.b[k].pop('poly_mesh')
        D('left_rear_grille right_rear_grille upper_trim bow_details gun_well left_deck_hardware right_deck_hardware')
        K('left_nose right_nose cheek_L cheek_R rack_L rack_R forward_sight panorama',range(4))
        K('forward_deck upper_profile move_rear_door move_rear_ramp',range(6))
        K('move_roof_hatch move_driver_hatch move_commander_hatch',0,1)
        K('floor_pan engine_partition',0)
    if l==4:
        D('left_headlights right_headlights bow_trim fairing_L fairing_R')
        K('move_round0 move_round1 move_round2 move_round3',3)
        for s in ('left','right'):
            D(s+'_armor_*')
            x=26 if s=='left' else -33
            p.loft('root',[[[u,y,z] for y,z in ((29,-47),(10,-45),(10,39),(29,43))] for u in (x,x+7)],(27,27))
        for key in p.b:
            if key.startswith('troop_'):K(key,0)
        K('move_rear_ramp move_rear_door cabin upper_profile forward_deck',0,1)
        K('barrel',0,3,8,9,10,11,16,17,22)
        K('driver_station commander_station operator_station forward_sight panorama',0)


def zbd(p,l):
    K,D=p.keep,p.omit
    if l==1:
        D('engine_bay left_cell_locker')
        K('driver commander console_loiter console_uav_1 console_uav_2',range(8))
    if l>=2:
        D('move_blade_* prop_* move_prop_* camera_* move_arm_* move_slide_* engine_bay left_cell_locker')
        K('driver commander console_loiter console_uav_1 console_uav_2',range(6))
        K('move_drone_L move_drone_R rear_bays',range(17))
        for k in p.b:
            if k.startswith(('cell_','move_round')):K(k,0,1)
    if l>=3:
        D('move_drone_* cage_* cabin_trim smoke_* aps_* cell_* fold_pad')
        K('move_platform_L move_platform_R',12)
        K('move_drone_L move_drone_R',8,9,10,12)
        K('move_round0 move_round1 move_round2 move_round3 move_round4 move_round5',0)
        K('upper_deck',range(20,37),47,51)
        K('mantle',0,1,2,3,12,21,26)
        K('station_L station_R case_L case_R radar sight move_ramp',range(5))
        K('move_hatch_L move_hatch_R move_vls_lid',0,1)
    if l==4:
        D('array lights_L lights_R rear_bays')
        K('turret',range(8))
        K('skirts_L skirts_R',range(8))
        K('driver commander console_loiter console_uav_1 console_uav_2 rear_passenger radar sight',0)
        K('engine',0,1)


def hind(p,l):
    K,D=p.keep,p.omit
    K('cockpit_front cockpit_rear',range(18) if l==1 else [0,3,7,8,9,10])
    K('equipment_port equipment_starboard',0,1)
    K('cabin',[12,13,17,18,22,23,27,28,33,34,38,39,43,44,48,49])
    K('S8_L S8_R',range(18 if l==1 else 6))
    if l==1:
        D('head_link_* inner_leaf_*')
    if l>=2:
        for i in range(8):K('move_round'+str(i),0)
        D('head_link_* boarding_steps inner_leaf_* jamb_* wing_trim_* markings')
        K('exhaust_fairings',0,1,2,3,20,21,22,23,42)
        K('gear_L gear_R',range(8))
        K('nose_gear',0,1,2,3,9,10,11,12,18,19)
        K('tail',0,2,3,4,5,12,13,14,15)
        K('hull',range(16),range(33,45))
        for i in range(1,6):K('blade_'+str(i),0,1,2,3,4,5)
    if l>=3:
        K('cabin',12,17,22,27,33,38,43,48)
        K('wing_L wing_R',0,1,3,5,7)
        K('move_door_upper_port move_door_upper_starboard',0,1,2,5,6,9,10,11)
        K('move_door_lower_port move_door_lower_starboard',0)
        K('hull',range(16),range(33,45))
        for i in range(1,6):
            key='blade_'+str(i)
            K(key,3)
            c=p.b[key]['cubes'][0]
            c['origin'][0]-=19
            c['size'][0]+=25
            c['origin'][1]-=.3
            c['size'][1]+=.6
        D('engine_front')
        for s in (-1,1):
            p.body('engine_front',[(-50,s*6,5,40,52),(-42,s*6,7,36,55),(-37,s*6,7,37,55)],(335,475),(302,155))
        K('nose_shell',0,1,6,11,23,28)
        K('glass_front glass_rear',0,1,4,5,10,17,18)
        K('canopy_spandrel',0,1,3,8,14,15,17,22)
        K('move_nose_hatch move_pilot_hatch',range(4))
        K('move_tailPropeller',0,1,4,5,8,9,12,13,16,17)
        K('fin',range(6))
        K('barrel',0,1,5,8)
        K('stores_L stores_R',0,1,2)
        K('mast',0,1,4,7)
        K('move_propeller',0,1,2,3)
    if l==4:
        D('exhaust_fairings')
        K('stores_L stores_R',0,1)
        K('glass_front glass_rear',4,10,17)
        K('canopy_spandrel',3,17)
        K('nose_shell',0,1)
        K('cockpit_front cockpit_rear',0,3,7)
        K('mast move_propeller turret',0,1)
        K('fin',0,1,2)
        K('powerplant',0,1,2)
        K('move_nose_hatch move_pilot_hatch',0)
        K('move_tailPropeller',0,4,5,8,9,12,13,16,17)
        K('gear_L gear_R',0,3,5)
        K('nose_gear',0,2,9,11,18)
        K('S8_L S8_R',0,3)
        K('cabin',12,27,33,48)
        K('wing_L wing_R',0,5,7)
        K('tail',2,12)
        # One folded belly and two solid cheeks close the gaps below the doors.
        K('hull',0,1,2,3,8,9,11,12,13,14,15,37,38,40,41,42,43,44)
        for sign in (-1,1):
            p.loft('hull',[[[sign*x,y,z] for x,y in ((0,15),(10,15),(13.6,21),(13.6,23),(0,23))] for z in (-39,24)],(73,464))
        D('engine_front')
        p.body('engine_front',[(-50,0,10,40,52),(-38,0,13,36,55)],(335,475),(302,155))


def comanche(p,l):
    K,D=p.keep,p.omit
    K('pilot observer',0,1,2,3,9,21,29,30)
    K('07_wheel_wells 08_bay_interior',range(8) if l==1 else [0,1])
    K('wheel_L wheel_R wheel_tail',0)
    if l>=2:
        D('rail_frame_*')
        K('move_at0 move_at1 move_at2 move_at3 move_at4 move_at5',0)
        K('01_longerons',range(26),42,43,44,range(58,66))
        for k in ('wheel_L','wheel_R','wheel_tail'):
            x,y,z=p.b[k]['pivot']
            D(k)
            p.tyre(k,x,y,z,3.15,3.65,(6,169))
        K('move_bay_door_L move_bay_door_R move_main_door_L move_main_door_R',0,1)
    if l>=3:
        D('07_wheel_wells 08_bay_interior move_brace_* move_tail_brace* move_hud*')
        K('01_longerons',42,43,44,58,59,60)
        D('engine_ports_*')
        K('09_cockpit',0,1)
        K('move_fenestron',0,2,4,6)
        K('move_main_rotor',0,1,2,4,5,7,8,10,11,13,14)
        K('pilot observer',1,2,3,29)
        K('move_oleo_L move_oleo_R',0,3,4)
        K('move_tail_fork',0,3)
        K('barrel',0,1)
        K('05_empennage',2,3)
        # Swept T-tail with a duct around the tail fan.
        p.b['05_empennage'].pop('poly_mesh')
        p.loft('05_empennage',[[[x,y,z] for y,z in ((29,92),(28,118),(57,133),(54,114))] for x in (-5,2)],(947,507))
        p.body('05_empennage',[(84,-1,6,12,26),(96,-1,5,10,34)],(947,507))
        for i in range(10):
            def arc(x,r,j):return [x,21+r*cos(tau*j/10),105+r*sin(tau*j/10)]
            for x in (-6,3):p.face('05_empennage',[arc(x,10,i),arc(x,15,i),arc(x,15,i+1),arc(x,10,i+1)],(947,507))
            for r in (10,15):p.face('05_empennage',[arc(-6,r,i),arc(3,r,i),arc(3,r,i+1),arc(-6,r,i+1)],(979,490))
        D('04_powerplant')
        p.body('04_powerplant',[(-17.6,0,16.85,20,42.6),(0,0,16.85,19,43),(26,0,16,18,36),(56,0,12,16,27),(92.5,0,5.6,16,26)],(947,507))
        p.body('04_powerplant',[(-11,0,3,39,52),(-8,0,5,40,62),(0,0,5,40,62),(4,0,3,38,48)],(979,490))
    if l==4:
        D('02_armour 10_electro_optics engine_ports_* move_chin_shutter*')
        p.body('02_armour',[(-83,0,2,17,21),(-77,0,6,14,25),(-68,0,8,10,26),(-59,0,10,7,31),(-44,0,12,7,29),(-18,0,16.85,8,30),(20,0,16.85,8,24),(56,0,12,8,21),(93,0,6,10,23)],(979,490),(431,7))
        K('01_longerons',42,43,44,58,59,60)
        K('09_cockpit',0)
        K('move_canopy_front_L move_canopy_rear_L',0,2)
        K('pilot observer',2,29)
        K('move_oleo_L move_oleo_R',0,3)
        D('turret')
        p.body('turret',[(-68,0,4,7,12),(-59,0,4,7,12)],(979,490))
        K('move_fenestron',0,2,4,6)


def osprey(p,l,hawk):
    K,D=p.keep,p.omit
    K('cabin_L cabin_R',0,1,3,7,12,15,20,23,28,31,36,39,range(44,68,3))
    K('cabin',range(7))
    if l==1:
        D('move_idws_console')
        K('main_well_L main_well_R nose_well',0,1,2)
        if hawk:
            K('M299_L M299_R',range(13),17,22)
    K('pilot_L pilot_R',0,3,4,5,6,21)
    for key in p.b:
        if key.startswith('jumpseat_'):K(key,0,1) if l==1 else K(key,0)
    if hawk:
        D('move_rocket*')
        if l>=2:
            K('M299_L M299_R',0,1,2,5,6,7,12,17,22)
            K('move_air0 move_air1',0,9,10,12,13)
            for i in range(8):K('move_at'+str(i),0)
    if l>=2:
        D('main_well_* nose_well move_idws_console move_idws_eye move_idws_spin')
        p.body('move_idws_spin',[(-4.5,4.25,1.4,4.7,7.3),(8.3,4.25,1.4,4.7,7.3)],(1907,1988) if hawk else (896,1112))
        K('move_idws_yaw',0,1,2,3,5)
        K('cabin_L cabin_R',0,1)
        K('move_nacelle_L move_nacelle_R',1,2,9,11,17,19)
        K('wing_L wing_R',range(4))
        K('move_leg_L move_leg_R move_leg_N',0,1,7)
        K('move_ramp_lower',0,3,4,7,8,12)
        K('move_door_lower',0,1)
        K('instruments',0,1,4,6)
        for s in 'LR':
            for i in range(1,4):
                suffix=s+str(i)
                K('blade_root_'+suffix,0)
                key='blade_'+suffix
                c=p.b[key]['cubes'][3]
                c['origin'][0]=123 if s=='L' else -206
                c['size'][0]=83
                K(key,3)
    if l>=3:
        light,dark=((1876,1987),(1852,2019)) if hawk else ((1943,21),(896,1112))
        D('cabin_L cabin_R')
        K('move_idws_yaw',0,5)
        D('move_idws_pitch')
        p.body('move_idws_pitch',[(8,4.25,2,4,8),(15,4.25,2,4,8)],dark)
        D('nose_sensor nose_L nose_R main_well_* move_bay_* move_nose_cover_*')
        K('flight_deck',1,4,6,10,11,12,19,20,22,25,27,31,32,39,40)
        K('empennage',0,1)
        K('fin_L fin_R',0,1)
        K('move_ramp_lower move_ramp_upper move_door_lower',0)
        K('tail_boom fuselage cargo_shell')
        K('cabin',0,1)
        K('pilot_L pilot_R',4,5)
        K('instruments',0,1)
        for side,s in [('L',1),('R',-1)]:
            nac,hub='move_nacelle_'+side,'move_rotor_'+side
            D(nac,hub)
            x=113.4*s
            for key,st,ink in [(nac,[(31,8,-23,-3),(48,10,-25,1),(74,11,-29,1),(84,9,-25,0),(93,6,-17,-3)],light),(hub,[(90,6,-16,-4),(98,8,-18,-2),(107,3,-13,-7)],dark)]:
                rings=[]
                for y,w,z0,z1 in st:
                    rings.append([[x+w*u,y,z0+(z1-z0)*v] for u,v in ((-.7,0),(-1,.2),(-1,.8),(-.7,1),(.7,1),(1,.8),(1,.2),(.7,0))])
                if l==4:rings=[[r[j] for j in (0,2,4,6)] for r in rings]
                p.loft(key,rings,ink,dark)
            p.face(nac,[[x-6,71,-29],[x+6,71,-29],[x+6,80,-27],[x-6,80,-27]],dark)
            p.face(nac,[[x-4,37,-24.3],[x+4,37,-24.3],[x+4,45,-25.1],[x-4,45,-25.1]],dark)
            K('move_flaperon_in_'+side+' move_flaperon_out_'+side,0,1)
        if hawk:
            D('M261_*')
            K('move_air0 move_air1',0,9,10)
            for side,sign in [('L',1),('R',-1)]:
                p.body('M261_'+side,[(-92,42.5*sign,3.7,9.4,16.8),(-66,42.5*sign,3.7,9.4,16.8)],light,dark)
            K('M299_L M299_R',0,1,2,3,4)
            D('move_cluster')
            p.body('move_cluster',[(-133,0,1.5,14,17),(-113,0,1.5,14,17)],dark)
    if l==4:
        D('cabin_L cabin_R refueling_probe entry move_door_upper sponson_L sponson_R cargo_shell tail_boom pylon_L pylon_R')
        def block(k,stations):
            p.loft(k,[[[a,b,z] for a,b in ((x-w,lo),(x+w,lo),(x+w,hi),(x-w,hi))] for z,x,w,lo,hi in stations],light)
        block('cargo_shell',[(-66,0,19,18,43),(51,0,19,18,50)])
        block('tail_boom',[(51,0,19,18,58),(100,0,17,43,61),(123,0,17,54,65),(147,0,16,59,65)])
        for s,t in [('L',1),('R',-1)]:
            block('sponson_'+s,[(-66,14*t,5,16,22),(-5,25*t,11,16,36),(35,25*t,11,16,40),(94,17*t,3,33,40)])
            block('pylon_'+s,[(-18,103*t,4,58,70),(-4,103*t,4,58,70)])
            K('move_flaperon_in_'+s+' move_flaperon_out_'+s,0)
        K('pilot_deck',0)
        K('empennage move_elevator',0)
        K('cabin instruments',0)
        K('wing_L wing_R',0,1)
        K('move_ramp_upper move_ramp_lower',0)
        p.body('move_door_upper',[(-64,-18.5,.7,31,43.5),(-48,-18.5,.7,31,43.5)],light)
        K('flight_deck',10,11,12,20,31,32,40)
        K('wing_L wing_R',0,1)
        K('fin_L fin_R',0)
        K('move_leg_N move_leg_L move_leg_R',7)
        for key in ('wheels_L','wheels_R','wheels_N'):
            D(key)
            if key=='wheels_N':p.tyre(key,0,4,-98,6,3.6,dark)
            else:p.tyre(key,27.6 if key=='wheels_L' else -27.6,4.3,24.7,9,4.9,dark)
        if hawk:
            D('turret')
            K('move_air0 move_air1',0)
            D('barrel')
            block('barrel',[(-115,0,1.7,13,18),(-109,0,1.7,13,18)])
            block('turret',[(-116,0,5,11,19),(-104,0,5,11,19)])
            K('M299_L M299_R',0,2)


def valour(parts, level):
    keep, omit = parts.keep, parts.omit
    skin, light, dark = (942,1011), (974,1011), (466,587)
    for side,sign in [('L',1),('R',-1)]:
        seats = ' '.join('Seat_0'+str(index)+'_'+side for index in (1,2,3,4))
        seats += ' Operator_seat_'+side+' Jumpseat_'+side
        keep(seats, [0,1,3,4,5] if level==1 else [0,3])
        keep('Crew_station_'+side, [0,5,13,18,19] if level==1 else [18,19])
        keep('Wall_console_'+side,[0,1,2,3,4] if level==1 else [0,1])
        if level==1:
            continue
        for index in (1,2,3):
            key = 'Blade_'+side+str(index)
            spar = parts.source[key][1]
            spar['origin'][0] = 127.1 if sign==1 else -139.7
            spar['size'][0] = 12.6
            keep(key,0,1,9,11,13,15)
            if level>=3:
                spar['origin'][0] = 123.5 if sign==1 else -199.4
                spar['size'] = [75.9,1.6,5.8]
                keep(key,1)
        omit('Main_well_'+side)
        for tube,height in [('Lower_tube_',15.7),('Upper_tube_',21.4)]:
            key = tube+side
            omit(key)
            parts.body(key,[(16,sign*29.85,2,height-2,height+2),(54,sign*29.85,2,height-2,height+2)],skin,dark)
        for key,x,y,z,width,radius in [('Wheel_',24.9,5.5,30.9,3.8,5.5),('Nose_wheel_',2.7,4.35,-68.2,3.4,4.35)]:
            omit(key+side)
            parts.tyre(key+side,x*sign,y,z,width,radius,dark)
        if level<3:
            continue
        omit('Intake_'+side,'Wall_console_'+side)
        keep('move_Slide_'+side,0,1,2,3)
        for key in ('Twin_carrier_', 'Stub_wing_', 'Stabilizer_', 'move_Ruddervator_', 'move_Gear_door_',
                    'move_Bay_door_', 'move_Inner_door_', 'move_Aileron_', 'move_Flap_'):
            keep(key+side,0)
        for key,profile in [
            ('move_Main_strut_',[(31,22.3,.85,11,19),(33,22.3,.85,11,19)]),
            ('move_Slide_strut_',[(30,22.3,.7,5,12),(32,22.3,.7,5,12)]),
            ('move_Tilt_', [(-37,118,7,48,67),(-32,118,10,46,83),(-22,118,10,46,83),(-16,118,6,50,66)]),
            ('move_Rotor_', [(-34,118,4,86,94),(-30,118,7,82,103),(-24,118,7,82,103),(-20,118,4,86,94)])]:
            omit(key+side)
            parts.body(key+side,[(z,x*sign,width,lo,hi) for z,x,width,lo,hi in profile],light)
        keep('Engine_'+side,0)
        if level==4:
            omit(seats,'Crew_station_'+side,'Engine_'+side)
            parts.body('Engine_'+side,[(-44,119*sign,7,49,59),(-30,121*sign,13,43,65),
                                       (11,124*sign,14,42,64),(37,128*sign,8,48,59)],skin,dark)
    keep('Cabin_equipment Mission_cabin Bench_frame', [0,1,2,3,4] if level==1 else [0,1])
    if level>=2:
        omit('Nose_well','move_cluster')
        parts.body('move_cluster',[(-129,0,1.5,5.8,8.9),(-112,0,1.5,5.8,8.9)],dark)
        for key,x,width,front,tail,height in [('move_nsm',31,4,-60,2,28.8),('move_wolf0',-28.3,2.5,-51,-13,28.6),
                                              ('move_wolf1',-34.2,2.5,-51,-13,28.6)]:
            parts.b[key].pop('poly_mesh')
            parts.body(key,[(front,x,.7,height-.7,height+.7),(front+7,x,width,height-width,height+width),
                            (tail,x,width,height-width,height+width)],light,dark)
            if level>=3:keep(key,0)
    if level>=3:
        omit('EO_head turret barrel move_Nose_strut move_Nose_slide Cabin_equipment Mission_cabin Bench_frame Antennas')
        parts.body('EO_head',[(-125,0,3,14,20),(-120,0,4,13,21)],dark)
        parts.body('turret',[(-112,0,5,4,11),(-102,0,5,4,11)],skin)
        parts.body('barrel',[(-113,0,2.7,5,10),(-105,0,2.7,5,10)],dark)
        parts.body('move_Nose_strut',[(-76,0,2,10,18),(-73,0,2,10,18)],skin)
        parts.body('move_Nose_slide',[(-72,0,1,4,11),(-69,0,1,4,11)],skin)
        keep('Flight_deck',3,6,8,17,21,27)
        keep('Cabin_frames',2,3,10,11)
        keep('Main_wing',0,1,2)
    if level==4:
        omit('Flight_deck')
        parts.body('Flight_deck',[(-120,0,3,15,23),(-102,0,14,12,27),(-84,0,19,11.5,28),
                                  (-67,0,20,12,42),(-59,0,20,12,43)],skin)


def beast(parts,level):
    comanche(parts,level)
    if level==1:
        parts.keep("move_air0 move_air1",0,1,2,5,7)
    if level>=2:
        parts.omit("move_rocket*")
        parts.keep("move_air0 move_air1",0,1,5,7)
    if level>=3:
        parts.keep("06_stub_wings",0,1)
        parts.keep("ATAS_L ATAS_R move_air0 move_air1",0)
        for side in "LR":
            parts.b["M261_"+side].pop("poly_mesh")
            center=31.92 if side=="L" else -31.92
            parts.body("M261_"+side,[(-21,center,3.7,14.2,21.6),(4,center,3.7,14.2,21.6)],(344,89),(979,490))
            parts.keep("M261_"+side,0)


def generate_lods(assets,name,doc):
    from fire_rig import bind
    doc = deepcopy(doc)
    bind(doc,name,0,restore=True)
    cfg=assets/f'sbw/vehicles/{name}.json'
    spec=json.loads(cfg.read_bytes())
    main=spec['Models'][0]
    spec['Models']=[main]
    base=triangles(doc['minecraft:geometry'][0]['bones'])
    for level,distance in enumerate((16,24,32,64),1):
        lod=deepcopy(doc)
        geo=lod['minecraft:geometry'][0]
        p=Parts(geo)
        if name in BELTS:chassis(p,name,level)
        if name in ('osprey_hawk','v_22'):osprey(p,level,name=='osprey_hawk')
        else:{'borsuk':borsuk,'kf51':panther,'zbd_100':zbd,'kurganets_25':kurgan,'mi_35m':hind,'rah_66':comanche,'comanche_beast':beast,'mv_75a':valour}[name](p,level)
        geo['bones']=list(p.b.values())
        if level>=3:
            if name in ('v_22','osprey_hawk'):
                p.panels(' '.join(k for k in p.b if k.startswith('jumpseat_')),'up down')
            if name=='mi_35m':
                p.panels('blade_1 blade_2 blade_3 blade_4 blade_5','up down north south')
                p.panels('move_tailPropeller','west east')
        if level==4:
            if name in ('rah_66','comanche_beast'):
                p.panels('move_main_rotor','up down east west')
                p.panels('move_fenestron','west east')
                p.panels('move_canopy_front_L move_canopy_rear_L 01_longerons','east west up')
            if name=='mi_35m':
                p.panels('move_door_upper_port move_door_upper_starboard move_door_lower_port move_door_lower_starboard','east west')
                p.panels('glass_front glass_rear canopy_spandrel','east west up')
                p.panels('tail wing_L wing_R','up down north south')
                p.panels('gear_L gear_R nose_gear','west east up down')
            if name in ('v_22','osprey_hawk'):
                p.panels('flight_deck','west east north up')
                p.panels('wing_L wing_R empennage move_elevator','up down north south')
        count=triangles(geo['bones'])
        print(name,distance,count,round(100*count/base,1))
        path=f'models/bedrock/vehicle_lod/{name}.lod{level}.geo.json'
        out=assets/path
        out.parent.mkdir(exist_ok=True)
        out.write_bytes(json.dumps(lod,separators=(',',':')).encode())
        spec['Models'].append(dict(Model='xvp:'+path,Texture=main['Texture'],LODDistance=distance))
    cfg.write_bytes((json.dumps(spec,indent=2)+chr(10)).encode())

