import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/serb204';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import equipment3d as E
    EXP={'26':(785.9,36),'28':(836.7,40),'30':(887.5,44),'32':(941.3,48),'34':(1004.8,40),'36':(1057.1,44),'38':(1124.0,40),'40':(1174.8,44),'42':(1225.5,48),'44':(1276.3,52),'46':(1341.4,40),'48':(1392.2,44)}
    r['kinds']=list(E.KINDS);r['presets']=E.presets('weldneck150B')
    d=App.newDocument('SerB');r['geometry']=[]
    for n,(od,holes) in EXP.items():
        try:
            o=E.create(d,'weldneck150B',n);ev=E.expected_volume(o)
            r['geometry'].append({'preset':n,'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume':o.Shape.Volume,'expected_volume':ev,'rel_err':None if not ev else abs(o.Shape.Volume-ev)/ev,
              'od':o.FlangeOD.Value,'od_expected':od,'holes':int(o.BoltHoles),'holes_expected':holes,'note_sources':len(getattr(o,'SourceList',[]) or [])})
        except Exception:
            r['geometry'].append({'preset':n,'error':traceback.format_exc()[-300:]})
    reg=[]
    for n in ('24','26','36','40','48'):
        o=E.create(d,'weldneck150',n);reg.append({'preset':n,'valid':o.Shape.isValid(),'od':o.FlangeOD.Value})
    r['regression']=reg
    r['ok']=(sorted(r['presets'])==sorted(EXP) and 'weldneck150B' in E.KINDS and
        all(x.get('valid') and x['solids']==1 and x['volume']>0 and abs(x['od']-x['od_expected'])<0.15 and x['holes']==x['holes_expected'] and (x['rel_err'] is None or x['rel_err']<0.05) for x in r['geometry']) and
        all(x['valid'] for x in reg))
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
