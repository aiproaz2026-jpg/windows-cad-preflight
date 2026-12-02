import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/xl202';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    from DeltaEngineering import fittings_library as FL, fittings3d as F, equipment3d as E
    A={'38':1448,'40':1524,'42':1600,'44':1676,'46':1753,'48':1829}
    B={'38':600,'40':632,'42':660,'44':695,'46':727,'48':759}
    r['elbow_presets_tail']=F.presets('elbow90lr')[-6:];r['sr_presets_last']=F.presets('elbow90sr')[-1]
    d=App.newDocument('XL');r['geometry']=[]
    for n in A:
        for kind,exp in (('elbow90lr',A[n]),('elbow45',B[n])):
            try:
                o=F.create(d,kind,n);ev=F.expected_volume(o)
                r['geometry'].append({'kind':kind,'preset':n,'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume':o.Shape.Volume,'rel_err':None if not ev else abs(o.Shape.Volume-ev)/ev,
                  'cte':o.CenterToEnd.Value,'expected_cte':exp,'od':o.OuterDiameter.Value,'wall':o.Wall.Value})
            except Exception:
                r['geometry'].append({'kind':kind,'preset':n,'error':traceback.format_exc()[-300:]})
        try:
            o=E.create(d,'pipe',n)
            r['geometry'].append({'kind':'pipe','preset':n,'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume':o.Shape.Volume,'wall':o.Wall.Value,'od':o.OuterDiameter.Value,'cte':None,'expected_cte':None,'rel_err':None})
        except Exception:
            r['geometry'].append({'kind':'pipe','preset':n,'error':traceback.format_exc()[-300:]})
    TEE={'38':(711,711),'40':(749,749),'42':(762,711),'44':(813,762),'46':(851,800),'48':(889,838)}
    r['tees']=[]
    for n,(c,m) in TEE.items():
        try:
            o=F.create(d,'tee_eq',n);r['tees'].append({'preset':n,'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume':o.Shape.Volume,'c':o.RunCenterToEnd.Value if hasattr(o,'RunCenterToEnd') else None,'expected':[c,m]})
        except Exception:
            r['tees'].append({'preset':n,'error':traceback.format_exc()[-300:]})
    reg=[]
    for n,a in (('24',F.create(d,'elbow90lr','24').CenterToEnd.Value),('36',F.create(d,'elbow90lr','36').CenterToEnd.Value)):
        reg.append({'preset':n,'cte':a})
    r['regression']=reg
    r['ok0']=(all(x.get('valid') and x['solids']==1 and x['volume']>0 and abs(x['wall']-9.53)<1e-6 and abs(x['od']-round(float(x['preset'])*25.4,1))<1e-6
                 and (x['expected_cte'] is None or x['cte']==x['expected_cte']) and (x['rel_err'] is None or x['rel_err']<0.02) for x in r['geometry'])
             and all(x.get('valid') and x['solids']==1 and x['volume']>0 for x in r['tees']) and len(r['tees'])==6 and len(r['geometry'])==18 and reg[0]['cte']==914 and reg[1]['cte']==1372)
except Exception:r['error']=traceback.format_exc()

try:
    from DeltaEngineering import fittings_library as FL2
    r['reducers']=[]
    for (b,s),h in sorted(FL2.REDUCER_H_XL.items()):
        try:
            o=F.create(d,'reducer',b+' x '+s)
            r['reducers'].append({'preset':b+' x '+s,'valid':o.Shape.isValid(),'solids':len(o.Shape.Solids),'volume':o.Shape.Volume,'len':o.Length.Value,'exp':h})
        except Exception:
            r['reducers'].append({'preset':b+' x '+s,'error':traceback.format_exc()[-300:]})
    r['reducers_ok']=len(r['reducers'])==23 and all(x.get('valid') and x['solids']==1 and x['volume']>0 and x['len']==x['exp'] for x in r['reducers'])
except Exception:r['reducers_error']=traceback.format_exc()

try:
    from DeltaEngineering import equipment3d as E2
    r['flanges']=[]
    for n,f in sorted(FL2.FLANGE_A_XL.items()):
        row={'preset':n}
        try:
            o=F.create(d,'flange150',n);row['f_valid']=o.Shape.isValid();row['f_solids']=len(o.Shape.Solids);row['f_od']=o.FlangeOD.Value;row['f_holes']=o.BoltHoles
            w=E2.create(d,'weldneck150',n);row['w_valid']=w.Shape.isValid();row['w_solids']=len(w.Shape.Solids);row['w_od']=w.FlangeOD.Value;row['w_x']=w.HubDiameter.Value;row['w_y']=w.LengthThroughHub.Value;row['w_holes']=w.BoltHoles
            row['exp']=f
        except Exception:
            row['error']=traceback.format_exc()[-300:]
        r['flanges'].append(row)
    r['flanges_ok']=len(r['flanges'])==6 and all(('error' not in x) and x['f_valid'] and x['f_solids']==1 and x['w_valid'] and x['w_solids']==1 and x['f_od']==x['exp']['od'] and x['w_od']==x['exp']['od'] and x['w_x']==x['exp']['X'] and x['w_y']==x['exp']['Y_incl_rf'] and x['f_holes']==x['exp']['holes'] and x['w_holes']==x['exp']['holes'] for x in r['flanges'])
except Exception:r['flanges_error']=traceback.format_exc()
r['ok']=bool(r.get('ok0')) and bool(r.get('reducers_ok')) and bool(r.get('flanges_ok'))
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
