import os,sys,json,glob,traceback
import FreeCAD as App
import ctypes,time
from ctypes import wintypes
class PMC(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD),('PeakWorkingSetSize',ctypes.c_size_t),('WorkingSetSize',ctypes.c_size_t),('QuotaPeakPagedPoolUsage',ctypes.c_size_t),('QuotaPagedPoolUsage',ctypes.c_size_t),('QuotaPeakNonPagedPoolUsage',ctypes.c_size_t),('QuotaNonPagedPoolUsage',ctypes.c_size_t),('PagefileUsage',ctypes.c_size_t),('PeakPagefileUsage',ctypes.c_size_t)]
def mem():
    k=ctypes.windll.kernel32; k.GetCurrentProcess.restype=wintypes.HANDLE
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD]
    c=PMC(); c.cb=ctypes.sizeof(c); ctypes.windll.psapi.GetProcessMemoryInfo(k.GetCurrentProcess(),ctypes.byref(c),c.cb)
    return round(c.WorkingSetSize/1048576),round(c.PeakWorkingSetSize/1048576)
OUT='C:/seed/perf214';os.makedirs(OUT,exist_ok=True)
r={'done':False,'steps':{},'ci_cpu_count':os.cpu_count(),'start_mem_mb':mem()}
try:
    for p in glob.glob('C:/DeltaTest/Mod/*'):
        if os.path.isdir(p):sys.path.append(p)
    os.environ['QT_QPA_PLATFORM']='offscreen'
    from PySide import QtGui
    app=QtGui.QGuiApplication.instance() or QtGui.QGuiApplication([])
    from DeltaEngineering.documents import new_project
    from DeltaEngineering import fittings as F
    from DeltaEngineering.scaled_output import export_scaled
    import time,ctypes
    from ctypes import wintypes
    d=new_project('EngineeringProject')
    pm=F.create_fitting(d,'pump','3','2')
    def chain(port,items):
        prev,pp=pm,port
        for kind,n1,n2,ln in items:
            o=F.create_fitting(d,kind,n1,n2,ln);F.snap(d,o,0,prev,pp);prev,pp=o,1
    chain(0,[('flange','3',None,None),('pipe','3',None,1200),('check_valve','3',None,None),('pipe','3',None,600)])
    chain(1,[('flange','2',None,None),('gate_valve','2',None,None),('flange','2',None,None),('pipe','2',None,800),('elbow90','2',None,None),('pipe','2',None,600),('reducer','2','4',None),('ball_valve','4',None,None),('pipe','4',None,1500)])
    d.recompute();d.saveAs(OUT+'/station.FCStd')
    r['steps']['station_build']={'mem_mb_now_peak':mem()}
    t0=time.time()
    for view in ('Front','Top','Right'):
        for den in (10,15,20,30,50):
            try:
                export_scaled(d,OUT+'/station-'+view+'.pdf',den,view_name=view);break
            except ValueError:
                if den==50:raise
    r['steps']['station_3_pdfs']={'secs':round(time.time()-t0,2),'mem_mb_now_peak':mem()}
    # electrical A3 control panel sheet (17 devices, 22 wires) through the existing demo script
    t0=time.time()
    try:
        exec(open('C:/demo_control_panel.py',encoding='utf-8').read(),{'__name__':'__main__'})
    except SystemExit:pass
    except Exception:r['steps']['control_panel_err']=traceback.format_exc()[-300:]
    r['steps']['control_panel_sheet']={'secs':round(time.time()-t0,2),'mem_mb_now_peak':mem()}
    r['peak_mem_mb']=mem()[1]
    r['ok']=all(x is not None for x in (r['peak_mem_mb'],)) and 'control_panel_err' not in r['steps']
except Exception:r['error']=traceback.format_exc()
r['done']=True
open(OUT+'/result.json','w',encoding='utf-8').write(json.dumps(r,indent=2,ensure_ascii=False,default=str))
