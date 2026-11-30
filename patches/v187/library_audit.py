import os,sys,glob,json,traceback,hashlib
import FreeCAD as App
OUT='C:/seed/audit187';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import fittings_library as FL, fittings3d as F, equipment3d as E
    r['modules']={m.__name__:{'file':m.__file__,'sha256':hashlib.sha256(open(m.__file__,'rb').read()).hexdigest()} for m in (FL,F,E)}
    r['fittings_presets']={k:F.presets(k) for k in F.KINDS}
    r['equipment_presets']={k:E.presets(k) for k in E.KINDS}
    r['large_reducer_pairs']=[list(k)+[v] for k,v in FL.REDUCER_H.items() if k[0] in ('22','24','26','28','30','32','34','36')]
    r['disputed_schedule_values']={'NPS8_SCH160':F.WALL_SCH.get('SCH 160',{}).get('8'),'NPS14_SCH60':F.WALL_SCH.get('SCH 60',{}).get('14')}
    d=App.newDocument('LibraryAudit');r['geometry']=[]
    for big,small,h in r['large_reducer_pairs']:
        o=F.create(d,'reducer',big+' x '+small)
        r['geometry'].append({'kind':'reducer','preset':big+' x '+small,'valid':o.Shape.isValid(),'volume':o.Shape.Volume,'length_mm':o.Length.Value,'expected_length_mm':h})
    for n in ('26','28','30','36'):
        o=E.create(d,'gate_valve',n)
        r['geometry'].append({'kind':'gate_valve','preset':n,'valid':o.Shape.isValid(),'volume':o.Shape.Volume,'face_to_face_mm':o.FaceToFace.Value})
    r['ok']=all(x['valid'] and x['volume']>0 for x in r['geometry'])
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
