import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/check197';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import equipment3d as E
    EXP={'22':1067,'26':1295,'28':1448,'30':1524,'36':1956}
    r['presets']=E.presets('check_valve')
    d=App.newDocument('Check197');r['geometry']=[]
    for n in EXP:
        try:
            o=E.create(d,'check_valve',n)
            r['geometry'].append({'preset':n,'valid':o.Shape.isValid(),'volume':o.Shape.Volume,'ff':o.FaceToFace.Value,'expected':EXP[n],'note':bool(getattr(o,'GenericNote',''))})
        except Exception:
            r['geometry'].append({'preset':n,'error':traceback.format_exc()[-300:]})
    # regression: existing gate valve unchanged
    reg=[]
    for n,ff in (('2',203),('12',698),('24',1295),('20',978)):
        o=E.create(d,'check_valve',n);reg.append({'preset':n,'valid':o.Shape.isValid(),'ff':o.FaceToFace.Value,'expected':ff})
    r['regression']=reg
    r['ok']=(all(k in r['presets'] for k in EXP) and 'gate_valve_conduit' in E.KINDS and
        all(x.get('valid') and x['volume']>0 and x['ff']==x['expected'] and x['note'] for x in r['geometry']) and
        all(x['valid'] and x['ff']==x['expected'] for x in reg))
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
