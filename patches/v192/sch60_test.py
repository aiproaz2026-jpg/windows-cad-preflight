import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/sch60v192';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import fittings3d as F, equipment3d as E
    r['table_value_mm']=F.WALL_SCH.get('SCH 60',{}).get('14')
    d=App.newDocument('SCH60')
    o=E.create(d,'pipe','14')
    d.recompute()
    r['wall_before_mm']=o.Wall.Value
    o.Schedule='SCH 60'
    d.recompute()
    r['wall_after_mm']=o.Wall.Value
    r['od_mm']=o.OuterDiameter.Value
    r['valid']=o.Shape.isValid();r['volume']=o.Shape.Volume
    r['inner_diameter_mm']=round(r['od_mm']-2*o.Wall.Value,2)
    # pipedata prints NPS 14 Sch 60 as 0.594 in = 15.09 mm wall, ID 12.812 in = 325.42 mm
    r['ok']=(r['table_value_mm']==15.09 and r['valid'] and r['volume']>0
             and abs(r['wall_after_mm']-15.09)<1e-6
             and abs(r['wall_before_mm']-11.13)<1e-6
             and abs(r['inner_diameter_mm']-325.42)<0.01)
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
