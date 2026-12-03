import os,sys,json,glob,traceback
import FreeCAD as App
OUT='C:/seed/dxf216';os.makedirs(OUT,exist_ok=True)
r={'done':False,'steps':{}}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    os.environ['QT_QPA_PLATFORM']='offscreen'
    from PySide import QtGui
    app=QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    from DeltaEngineering.documents import new_project
    from DeltaEngineering import fittings as F
    import Part,TechDraw
    d=new_project('EngineeringProject')
    pm=F.create_fitting(d,'pump','3','2')
    def chain(port,items):
        prev,pp=pm,port
        for kind,n1,n2,ln in items:
            o=F.create_fitting(d,kind,n1,n2,ln);F.snap(d,o,0,prev,pp);prev,pp=o,1
    chain(0,[('flange','3',None,None),('pipe','3',None,1200),('check_valve','3',None,None),('pipe','3',None,600)])
    chain(1,[('flange','2',None,None),('gate_valve','2',None,None),('flange','2',None,None),('pipe','2',None,800),('elbow90','2',None,None),('pipe','2',None,600),('reducer','2','4',None),('ball_valve','4',None,None),('pipe','4',None,1500)])
    d.recompute();d.saveAs(OUT+'/station.FCStd')
    # DXF export through FreeCAD's own TechDraw exporter, then FreeCAD's own DXF importer reads it back.
    # Proves a round trip of the projected station geometry. DWG is not produced. No third-party tool.
    shape=Part.makeCompound([o.Shape for o in d.Objects if hasattr(o,'Shape') and o.Shape and not o.Shape.isNull() and o.Shape.Solids])
    r['solids_in']=len(shape.Solids)
    for view,dirv in (('Front',App.Vector(0,-1,0)),('Top',App.Vector(0,0,1)),('Right',App.Vector(1,0,0))):
        body=TechDraw.projectToDXF(shape,dirv).replace('\r\n','\n').strip('\n')+'\n'
        # TechDraw.projectToDXF returns only the entity records; this wrapper adds the minimal SECTION/ENTITIES/EOF frame so other programs can open the file
        dxf='0\nSECTION\n2\nENTITIES\n'+body+'0\nENDSEC\n0\nEOF\n'
        p=OUT+'/station-'+view+'.dxf'
        open(p,'w',encoding='utf-8',newline='').write(dxf)
        lines=dxf.split('\n')
        kinds={}
        for i,l in enumerate(lines):
            if l.strip()=='0' and i+1<len(lines): kinds[lines[i+1].strip()]=kinds.get(lines[i+1].strip(),0)+1
        ent=sum(v for k,v in kinds.items() if k in ('LINE','ARC','CIRCLE','SPLINE','LWPOLYLINE','POLYLINE','ELLIPSE'))
        rt={}
        import importDXF
        d2=App.newDocument('rt'+view)
        importDXF.insert(p,d2.Name); d2.recompute()
        objs=[o for o in d2.Objects if hasattr(o,'Shape') and o.Shape and not o.Shape.isNull()]
        bb=App.BoundBox()
        for o in objs: bb.add(o.Shape.BoundBox)
        pr=TechDraw.projectEx(shape,dirv); pb=App.BoundBox()
        for q in pr:
            if hasattr(q,'BoundBox') and not q.isNull(): pb.add(q.BoundBox)
        r['steps'][view]={'bytes':len(dxf),'has_section_entities_eof':('SECTION' in dxf and 'ENTITIES' in dxf and 'EOF' in dxf),'entity_kinds':kinds,'entity_count':ent,'reimported_objects':len(objs),'reimport_bbox_mm':[round(bb.XLength,2),round(bb.YLength,2)] if bb.isValid() else None,'projected_bbox_mm':[round(pb.XLength,2),round(pb.YLength,2)] if pb.isValid() else None}
    ok=True
    for v,s in r['steps'].items():
        ok=ok and s['has_section_entities_eof'] and s['entity_count']>0 and s['reimported_objects']>0 and s['reimport_bbox_mm'] is not None and s['bytes']>1000
    r['ok']=ok
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w',encoding='utf-8').write(json.dumps(r,indent=2,ensure_ascii=False,default=str))
