import os,sys,glob,json,traceback
import FreeCAD as App
OUT='C:/seed/hub190';os.makedirs(OUT,exist_ok=True)
r={'done':False}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    os.environ['QT_QPA_PLATFORM']='offscreen'
    from PySide import QtGui
    app=QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    from DeltaEngineering import equipment3d as E
    from DeltaEngineering.documents import new_project
    from DeltaEngineering.scaled_output import export_scaled
    d=new_project('NPS22 SP44');o=E.create(d,'weldneck150','22');d.recompute()
    r['properties']={p:str(getattr(o,p)) for p in o.PropertiesList if any(w in p.lower() for w in ('source','standard','revision','hub','thickness','validation'))}
    r['valid']=o.Shape.isValid();r['volume']=o.Shape.Volume;r['solids']=len(o.Shape.Solids)
    r['hub_diameter_mm']=o.HubDiameter.Value;r['length_including_rf_mm']=o.LengthThroughHub.Value
    r['views']={v:export_scaled(d,OUT+'/'+v+'.pdf',5,view_name=v) for v in ('Front','Top','Right')}
    d.saveAs(OUT+'/hub22.FCStd')
    r['ok']=r['valid'] and r['volume']>0 and r['solids']==1 and abs(r['hub_diameter_mm']-609.6)<1e-6 and abs(r['length_including_rf_mm']-149.4)<1e-6 and '22' in E.presets('weldneck150')
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
