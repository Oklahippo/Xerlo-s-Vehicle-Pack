"""Cull fully covered faces on public XVP models. Run after model export, with Pillow, NumPy and Shapely 2."""
from pathlib import Path
from PIL import Image
import json, math, sys

PUBLIC = "borsuk kf51 kurganets_25 mi_35m osprey_hawk rah_66 v_22 zbd_100".split()
# SBM v2 negates X when baking Bedrock cubes.
SIDES = [('east','west'),('down','up'),('north','south')]

def opaque(alpha, face):
    limits = [sorted((u,u+d)) for u,d in zip(face['uv'],face['uv_size'])]
    (x,y),(r,b) = zip(*limits)
    if x<0 or y<0 or r>alpha.width or b>alpha.height or x==r or b==y:
        return False
    return alpha.crop((math.floor(x), math.floor(y), math.ceil(r), math.ceil(b))).getextrema()[0]==255

def cull(bone,alpha,vehicle=None):
    boxes=[]
    if bone.get('mirror') or bone.get('inflate'):
        return 0
    for c in bone.get('cubes',[]):
        if c.get('inflate') or c.get('mirror') or len(c['uv'])!=6:
            continue
        if not all(opaque(alpha,f) for f in c['uv'].values()):
            continue
        rot=c.get('rotation',[0,0,0])
        transform=(rot,c.get('pivot') if any(rot) else None)
        bounds=[(a,round(a+d,9)) for a,d in zip(c['origin'],c['size'])]
        boxes.append((c,transform,bounds))
    count=0
    for c,t,a in boxes:
        removed=set()
        for other,u,b in boxes:
            if c is other or t!=u:
                continue
            for i,(low,high) in enumerate(a):
                if any(b[j][0]>a[j][0] or b[j][1]<a[j][1] for j in range(3) if j!=i):
                    continue
                if b[i][0]<low<=b[i][1]:
                    removed.add(SIDES[i][0])
                if b[i][0]<=high<b[i][1]:
                    removed.add(SIDES[i][1])
        # Preserve the hand-fitted rear edges at the MV-22 left wheel well.
        # The raw export rounds the contacts more closely than Blockbench.
        if vehicle == 'v_22' and bone['name'] == 'main_well_L':
            if c['origin'] == [20.468085, 16.055319, -2.553191]:
                removed.difference_update(('north', 'south'))
            elif c['size'] == [13.617021, .425531, .723404]:
                removed.discard('west')
        if len(removed)<6:
            for key in removed:
                del c['uv'][key]
            count+=len(removed)
    return count

DETAILS = {
    'borsuk': 'driver_seat station_left_seat station_right_seat dash station_left station_right power_bay'.split()+[f'bench_{s}{i}' for s in 'ab' for i in range(3)],
    'kf51': 'driver_station commander_station gunner_station'.split(),
    'kurganets_25': 'driver_station commander_station operator_station powerpack_mockup stowage crew_storage'.split()+[f'troop_{s}_{i}' for s in ('port','starboard') for i in range(1,5)],
    'mi_35m': ['cockpit_front','cockpit_rear','equipment_port','equipment_starboard'],
    'rah_66': ['pilot','observer'],
    'zbd_100': ['console_uav_1','console_uav_2','console_loiter','front_crew','engine_bay','rear_passenger','left_cell_locker'],
}
for key in ('v_22','osprey_hawk'):
    DETAILS[key]=['instruments','pilot_L','pilot_R']+[f'jumpseat_{s}{i}' for s in 'LR' for i in range(1,9)]

def group_details(geo,name):
    bones=geo['bones']
    if any(b['name']=='move_detail0' for b in bones):
        return False
    groups={}
    result=[]
    assert set(DETAILS[name]) <= {b['name'] for b in bones}
    for b in bones:
        if b['name'] in DETAILS[name]:
            parent=b['parent']
            if parent not in groups:
                groups[parent]='move_detail'+str(len(groups))
                result.append(dict(name=groups[parent],parent=parent,pivot=[0,0,0]))
            b['parent']=groups[parent]
        result.append(b)
    assert len(groups)<=3
    geo['bones']=result
    return True

from vehicle_lods import generate_lods

def run(root):
    assets=Path(root)/'src/main/resources/assets/xvp'
    for name in PUBLIC:
        f=assets/f'models/bedrock/vehicle/{name}.geo.json'
        doc=json.loads(f.read_bytes())
        geo=doc['minecraft:geometry'][0]
        alpha=Image.open(assets/f'textures/bedrock/vehicle/{name}.png').convert('RGBA').getchannel('A')
        assert alpha.size==tuple(geo['description']['texture_'+k] for k in ('width','height'))
        if not group_details(geo,name):
            generate_lods(assets,name,doc)
            continue
        from copy import deepcopy
        original=deepcopy(doc) if name=='zbd_100' else None
        for b in geo['bones']:
            cull(b,alpha,name)
        if original:
            from zbd_surface import optimize
            optimize(assets,doc,original)
        generate_lods(assets,name,doc)
        f.write_bytes(json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode())

    for name in ('mv_75a','comanche_beast'):
        generate_lods(assets,name,json.loads((assets/f'models/bedrock/vehicle/{name}.geo.json').read_bytes()))
    from vehicle_style import apply
    for atlas in (assets/'textures/bedrock/vehicle').glob('*.png'):
        apply(atlas.stem, assets)
    from fire_rig import finish
    finish(assets)

if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else '.')
