import os,sys,json,glob,traceback
import FreeCAD as App
OUT='C:/seed/balloon185';os.makedirs(OUT,exist_ok=True)
r={'done':False,'steps':{}}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    os.environ['QT_QPA_PLATFORM']='offscreen'
    from PySide import QtGui
    app=QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    from DeltaEngineering.documents import new_project
    from DeltaEngineering import fittings as F
    from DeltaEngineering.scaled_output import export_scaled
    d=new_project('EngineeringProject')
    pm=F.create_fitting(d,'pump','3','2')
    def chain(port,items):
        prev,pp=pm,port
        for kind,n1,n2,ln in items:
            o=F.create_fitting(d,kind,n1,n2,ln);F.snap(d,o,0,prev,pp);prev,pp=o,1
    chain(0,[('flange','3',None,None),('pipe','3',None,1200),('check_valve','3',None,None),('pipe','3',None,600)])
    chain(1,[('flange','2',None,None),('gate_valve','2',None,None),('flange','2',None,None),('pipe','2',None,800),('elbow90','2',None,None),('pipe','2',None,600),('reducer','2','4',None),('ball_valve','4',None,None),('pipe','4',None,1500)])
    d.recompute();d.saveAs(OUT+'/station.FCStd')
    for view in ('Front','Top','Right'):
        for den in (10,15,20,30,50):
            try:
                out=export_scaled(d,OUT+'/station-'+view+'.pdf',den,view_name=view);break
            except ValueError:
                if den==50:raise
        r['steps'][view]=out
    r['ok']=all(s['balloons']['overlap_pairs']==0 and s['balloons']['leader_crossings']==0 for s in r['steps'].values())
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w').write(json.dumps(r,indent=2,default=str))
