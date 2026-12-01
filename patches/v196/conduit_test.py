import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/conduit196';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import equipment3d as E
    EXP={'2':178,'2 1/2':190,'3':203,'4':229,'6':267,'8':292,'10':330,'12':356,'14':381,'16':406,'18':432,'20':457,'22':508,'24':508,'26':559,'28':610,'30':660,'32':711,'34':762,'36':813}
    r['kinds']=list(E.KINDS);r['name']=E.NAMES.get('gate_valve_conduit')
    r['presets']=E.presets('gate_valve_conduit')
    d=App.newDocument('Conduit');r['geometry']=[]
    for n in E.presets('gate_valve_conduit'):
        try:
            o=E.create(d,'gate_valve_conduit',n)
            r['geometry'].append({'preset':n,'valid':o.Shape.isValid(),'volume':o.Shape.Volume,'ff':o.FaceToFace.Value,'expected':EXP.get(n),'note':bool(getattr(o,'GenericNote',''))})
        except Exception:
            r['geometry'].append({'preset':n,'error':traceback.format_exc()[-300:]})
    # regression: existing gate valve unchanged
    reg=[]
    for n,ff in (('2',178),('12',356),('24',508),('36',711)):
        o=E.create(d,'gate_valve',n);reg.append({'preset':n,'valid':o.Shape.isValid(),'ff':o.FaceToFace.Value,'expected':ff})
    r['regression']=reg
    r['ok']=(sorted(r['presets'])==sorted(EXP) and 'gate_valve_conduit' in E.KINDS and
        all(x.get('valid') and x['volume']>0 and x['ff']==x['expected'] and x['note'] for x in r['geometry']) and
        all(x['valid'] and x['ff']==x['expected'] for x in reg))
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
