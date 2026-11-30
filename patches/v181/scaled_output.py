# SPDX-License-Identifier: GPL-3.0-or-later
"""Explicit-scale single-view drawing PDF (v162). Rejects overflow instead of auto fitting.
Adds to v58: overall dimension lines with mm values, numbered part balloons with a parts table, a title block,
a titled header band, a scale bar with tick labels and Western digits in the notes. The drawing is still true to the
chosen scale. The drawing area is smaller than before (340 x 165 mm) to leave room for dimensions, so a few
combinations that fitted before now ask for a larger denominator. Illustrative drawing: not a design approval."""
import os,re,tempfile,math,datetime
import FreeCAD as App,Part,TechDraw
from PySide import QtGui,QtCore,QtSvg
from .export import path_for_python


VIEWS={'Top':('علوي',App.Vector(0,0,1)),'Front':('أمامي',App.Vector(0,-1,0)),'Right':('أيمن',App.Vector(1,0,0))}
FONT='DejaVu Sans'
MAX_W_MM=340.0
MAX_H_MM=165.0


def _fonts():
    global FONT
    wd=os.environ.get('WINDIR','C:/Windows')
    ok=[]
    for fn in ('tahoma.ttf','arial.ttf','segoeui.ttf'):
        pth=os.path.join(wd,'Fonts',fn)
        if os.path.exists(pth):
            try:
                fid=QtGui.QFontDatabase.addApplicationFont(pth)
                if fid>=0:ok.extend(QtGui.QFontDatabase.applicationFontFamilies(fid))
            except Exception:pass
    if ok:FONT=ok[0]
    return FONT


def _page_shape(shape,view_name):
    """Independent fixed axes: Top X/Y; Front X/Z; Right Y/Z."""
    rotations={'Top':App.Rotation(),'Front':App.Rotation(App.Vector(1,0,0),-90),'Right':App.Rotation(App.Vector(1,1,1),-120)}
    if view_name not in rotations:raise ValueError('Unknown orthographic view')
    result=shape.copy()
    result.Placement=App.Placement(App.Vector(),rotations[view_name]).multiply(result.Placement)
    return result


def _arrow(p,tip,ux,uy):
    nx,ny=-uy,ux
    base=(tip[0]+ux*34,tip[1]+uy*34)
    p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(*tip),QtCore.QPointF(base[0]+nx*10,base[1]+ny*10),QtCore.QPointF(base[0]-nx*10,base[1]-ny*10)]))


def _dim_h(p,x1,x2,y_ref,y_line,text):
    """Horizontal dimension between x1 and x2 (device units); extension lines from y_ref to y_line+20."""
    pen=QtGui.QPen(QtGui.QColor('#333333'),3)
    p.setPen(pen);p.setBrush(QtGui.QColor('#333333'))
    for x in (x1,x2):p.drawLine(QtCore.QPointF(x,y_ref+12),QtCore.QPointF(x,y_line+22))
    p.drawLine(QtCore.QPointF(x1,y_line),QtCore.QPointF(x2,y_line))
    _arrow(p,(x1,y_line),1,0);_arrow(p,(x2,y_line),-1,0)
    p.setFont(QtGui.QFont(FONT,9))
    fm=QtGui.QFontMetricsF(p.font());tw=fm.horizontalAdvance(text)+30
    rect=QtCore.QRectF((x1+x2)/2-tw/2,y_line-48,tw,44)
    p.fillRect(rect,QtGui.QColor('white'));p.setPen(QtGui.QColor('#111111'))
    p.drawText(rect,int(QtCore.Qt.AlignCenter),text)


def _dim_v(p,y1,y2,x_ref,x_line,text):
    pen=QtGui.QPen(QtGui.QColor('#333333'),3)
    p.setPen(pen);p.setBrush(QtGui.QColor('#333333'))
    for y in (y1,y2):p.drawLine(QtCore.QPointF(x_ref+12,y),QtCore.QPointF(x_line+22,y))
    p.drawLine(QtCore.QPointF(x_line,y1),QtCore.QPointF(x_line,y2))
    _arrow(p,(x_line,y1),0,1);_arrow(p,(x_line,y2),0,-1)
    p.setFont(QtGui.QFont(FONT,9))
    fm=QtGui.QFontMetricsF(p.font());tw=fm.horizontalAdvance(text)+30
    p.save();p.translate(x_line+8,(y1+y2)/2);p.rotate(-90)
    rect=QtCore.QRectF(-tw/2,-48,tw,44)
    p.fillRect(rect,QtGui.QColor('white'));p.setPen(QtGui.QColor('#111111'))
    p.drawText(rect,int(QtCore.Qt.AlignCenter),text)
    p.restore()


def _projected_bbox(shape,direction):
    parts=TechDraw.projectEx(shape,direction);b=App.BoundBox()
    for part in parts:
        if not part.isNull():b.add(part.BoundBox)
    return b if b.isValid() else None


def _material_of(obj):
    # v175: material text for the parts list. Order: the DeltaMaterial string property, then FreeCAD ShapeMaterial name. Empty when none is set (nothing is invented).
    try:
        v=getattr(obj,'DeltaMaterial',None)
        if isinstance(v,str) and v.strip():return v.strip()
    except Exception:pass
    try:
        m=getattr(obj,'ShapeMaterial',None)
        n=getattr(m,'Name',None) if m is not None else None
        if isinstance(n,str) and n.strip() and n.strip().lower() not in ('default','no name'):return n.strip()
    except Exception:pass
    return ''
def export_scaled(doc,target,denominator=1,direction=None,view_name=None):
    if view_name is not None:
        if view_name not in VIEWS:raise ValueError('Select Top, Front or Right orthographic view')
        direction=App.Vector(VIEWS[view_name][1])
    denominator=float(denominator)
    if not math.isfinite(denominator) or denominator<=0:raise ValueError('Scale denominator must be positive')
    from .documents import model_objects,world_shape
    from .validation import valid_document
    valid_document(doc);objects=model_objects(doc)
    if not objects:raise ValueError('No model geometry to export')
    for obj in doc.Objects:
        if hasattr(obj,'Validation') and hasattr(obj,'Shape') and obj.Shape.isNull():raise ValueError('Invalid model: '+obj.Label)
    shapes=[world_shape(obj) for obj in objects]
    shape=Part.makeCompound(shapes);direction=direction or App.Vector(0,0,1)
    if not all(math.isfinite(v) for v in (direction.x,direction.y,direction.z)) or direction.Length<1e-9:raise ValueError('Projection direction must be finite and nonzero')
    projection_direction=direction
    if view_name:
        shape=_page_shape(shape,view_name)
        shapes=[_page_shape(s,view_name) for s in shapes]
        projection_direction=App.Vector(0,0,1)
    parts=TechDraw.projectEx(shape,projection_direction);bounds=App.BoundBox()
    for part in parts:
        if not part.isNull():bounds.add(part.BoundBox)
    if not bounds.isValid() or min(bounds.XLength,bounds.YLength)<=1e-8:raise ValueError('Degenerate projection')
    if bounds.XLength/denominator>MAX_W_MM or bounds.YLength/denominator>MAX_H_MM:raise ValueError('View exceeds the A3 drawing area (%d x %d mm, room kept for dimensions) at this scale; choose a larger denominator'%(MAX_W_MM,MAX_H_MM))
    # v181: ghost outlines (original positions) and trace lines are drawn dashed and grey; parts stay solid
    def _aux(o):return bool(getattr(o,'DeltaTrace',False) or getattr(o,'DeltaGhost',False))
    solid_list=[sh for o,sh in zip(objects,shapes) if not _aux(o)]
    aux_list=[sh for o,sh in zip(objects,shapes) if _aux(o)]
    solid=Part.makeCompound(solid_list) if solid_list else shape
    content=TechDraw.projectToSVG(solid,projection_direction)
    content=content.replace('stroke-width="1.0"','stroke-width="'+str(0.25*denominator)+'"')
    if aux_list:
        acontent=TechDraw.projectToSVG(Part.makeCompound(aux_list),projection_direction)
        acontent=acontent.replace('stroke-width="1.0"','stroke-width="'+str(0.2*denominator)+'"')
        acontent=re.sub(r'stroke-dasharray="[^"]*"','',acontent)
        content=content+'<g stroke-dasharray="'+str(3*denominator)+','+str(2*denominator)+'" stroke-opacity="0.55" opacity="0.8">'+acontent+'</g>'
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s %s %s %s">%s</svg>'%(bounds.XMin,-bounds.YMax,bounds.XLength,bounds.YLength,content)
    item_boxes=[];item_keys=[]
    groups=[];gnum=[]
    for obj,s in zip(objects,shapes):
        if getattr(obj,'DeltaTrace',False) or getattr(obj,'DeltaGhost',False):continue  # explode trace lines and ghosts are drawn but are not parts
        try:b=_projected_bbox(s,projection_direction)
        except Exception:b=None
        if b is not None:
            item_boxes.append((obj.Label,b))
            try:vol=round(float(s.Volume),1)
            except Exception:vol=None
            item_keys.append((re.sub(r'\s*\d+$','',obj.Label).strip(),vol,_material_of(obj)))
    # v174: identical parts (same name without trailing number, same volume) share one item number and one table row with a quantity
    for k in item_keys:
        if k not in groups:groups.append(k)
        gnum.append(groups.index(k)+1)
    group_rows=[]
    for gi,k in enumerate(groups,1):
        members=[i for i,x in enumerate(gnum) if x==gi]
        group_rows.append((gi,item_boxes[members[0]][0] if len(members)==1 else k[0],len(members),k[2]))
    fd,temp=tempfile.mkstemp(suffix='.pdf',dir=os.path.dirname(os.path.abspath(target)));os.close(fd)
    try:
        _fonts()
        writer=QtGui.QPdfWriter(temp);writer.setResolution(254)
        writer.setPageSize(QtGui.QPageSize(QtGui.QPageSize.A3));writer.setPageOrientation(QtGui.QPageLayout.Landscape)
        writer.setPageMargins(QtCore.QMarginsF(0,0,0,0),QtGui.QPageLayout.Millimeter)
        painter=QtGui.QPainter(writer)
        try:
            p=painter
            p.setRenderHint(QtGui.QPainter.Antialiasing,True)
            p.fillRect(0,0,writer.width(),writer.height(),QtGui.QColor('white'))
            p.setPen(QtGui.QPen(QtGui.QColor('#182b40'),6));p.drawRect(100,100,4000,2770)
            # header band
            p.setPen(QtGui.QPen(QtGui.QColor('#182b40'),3));p.drawLine(100,300,4100,300)
            vname=(VIEWS[view_name][0] if view_name else '')
            p.setFont(QtGui.QFont(FONT,14,QtGui.QFont.Bold));p.setPen(QtGui.QColor('#111111'))
            p.drawText(QtCore.QRectF(150,120,3900,170),int(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter),'إسقاط هندسي '+vname+' | مقياس 1:'+format(denominator,'g'))
            p.setFont(QtGui.QFont(FONT,8))
            p.drawText(QtCore.QRectF(150,120,2800,170),int(QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter|QtCore.Qt.TextWordWrap),'تحقق من الطباعة 100% دون ملاءمة. رسم تطوير هندسي، لا يمثل اعتماد تصميم أو مطابقة معيار.')
            # drawing, centred in the area x 200..4000, y 340..2330 (leaves room for dimensions)
            w=bounds.XLength/denominator*10;h=bounds.YLength/denominator*10
            left=2100-w/2-60;top=1335-h/2-20
            renderer=QtSvg.QSvgRenderer(QtCore.QByteArray(svg.encode()))
            if not renderer.isValid():raise ValueError('Projection renderer failed')
            renderer.render(p,QtCore.QRectF(left,top,w,h))
            def X(x):return left+(x-bounds.XMin)/denominator*10
            def Y(y):return top+(bounds.YMax-y)/denominator*10
            # overall dimensions
            _dim_h(p,left,left+w,top+h,top+h+200,'%s مم'%format(bounds.XLength,'.0f'))
            _dim_v(p,top,top+h,left+w,left+w+230,'%s مم'%format(bounds.YLength,'.0f'))
            # centre lines (dash-dot) for elongated parts, 30 units past each end
            cpen=QtGui.QPen(QtGui.QColor('#2a6fb0'),2);cpen.setStyle(QtCore.Qt.DashDotLine)
            p.setPen(cpen)
            for label,b in item_boxes:
                bw=(b.XMax-b.XMin)/denominator*10;bh=(b.YMax-b.YMin)/denominator*10
                if max(bw,bh)<150 or min(bw,bh)<6 or max(bw,bh)<2.2*min(bw,bh):continue
                cx=X((b.XMin+b.XMax)/2);cy=Y((b.YMin+b.YMax)/2)
                if bw>=bh:p.drawLine(QtCore.QPointF(cx-bw/2-30,cy),QtCore.QPointF(cx+bw/2+30,cy))
                else:p.drawLine(QtCore.QPointF(cx,cy-bh/2-30),QtCore.QPointF(cx,cy+bh/2+30))
            # chain dimension on the right side: distinct part edges in Y, segments under 110 units merged
            yedges=sorted(set(round(v,1) for _,b in item_boxes for v in (b.YMin,b.YMax)),reverse=True)
            ys=[Y(v) for v in yedges]
            ykeep=[0]
            for i in range(1,len(ys)):
                if ys[i]-ys[ykeep[-1]]>=160:ykeep.append(i)
            if ykeep[-1]!=len(ys)-1 and len(ykeep)>1:ykeep[-1]=len(ys)-1
            if len(ykeep)>=3:
                for a,c in zip(ykeep,ykeep[1:]):
                    _dim_v(p,ys[a],ys[c],left+w,left+w+110,'%s'%format(yedges[a]-yedges[c],'.0f'))
            # chain dimension along the bottom: distinct part edges, segments under 110 units merged
            edges=sorted(set(round(v,1) for _,b in item_boxes for v in (b.XMin,b.XMax)))
            xs=[X(v) for v in edges]
            keep=[0]
            for i in range(1,len(xs)):
                if xs[i]-xs[keep[-1]]>=110:keep.append(i)
            if keep[-1]!=len(xs)-1 and len(keep)>1:keep[-1]=len(xs)-1
            if len(keep)>=3:
                for a,c in zip(keep,keep[1:]):
                    _dim_h(p,xs[a],xs[c],top+h,top+h+90,'%s'%format(edges[c]-edges[a],'.0f'))
            # numbered balloons (one per object)
            placed=[]
            p.setFont(QtGui.QFont(FONT,8))
            for n0,(label,b) in enumerate(item_boxes):
                n=gnum[n0]
                cx=X((b.XMin+b.XMax)/2);cy=Y(b.YMax)
                chosen=None
                for level in range(4):
                    for dx in (0,80,-80,160,-160,240,-240):
                        bx=cx+dx;by=cy-70-level*70
                        if by<340:continue
                        if all(abs(by-oy)>62 or abs(bx-ox)>62 for ox,oy in placed):chosen=(bx,by);break
                    if chosen:break
                if chosen is None:chosen=(cx,max(340,cy-70))
                bx,by=chosen
                placed.append((bx,by))
                p.setPen(QtGui.QPen(QtGui.QColor('#8a1c1c'),3));p.setBrush(QtGui.QColor('white'))
                p.drawLine(QtCore.QPointF(bx,by+26),QtCore.QPointF(cx,cy))
                p.drawEllipse(QtCore.QPointF(bx,by),26,26)
                p.setPen(QtGui.QColor('#8a1c1c'))
                p.drawText(QtCore.QRectF(bx-26,by-26,52,52),int(QtCore.Qt.AlignCenter),str(n))
            # scale bar with tick labels (100 mm on paper)
            p.setPen(QtGui.QPen(QtGui.QColor('#111111'),3));p.setBrush(QtCore.Qt.NoBrush)
            p.drawLine(200,2420,1200,2420);p.drawLine(200,2395,200,2445);p.drawLine(1200,2395,1200,2445);p.drawLine(700,2405,700,2435)
            p.setFont(QtGui.QFont(FONT,8))
            for xx,t in ((200,'0'),(700,'50'),(1200,'100 مم ورقة')):
                p.drawText(QtCore.QRectF(xx-150,2445,300,50),int(QtCore.Qt.AlignCenter),t)
            p.drawText(QtCore.QRectF(200,2330,1500,50),int(QtCore.Qt.AlignLeft),'معايرة ورقية (A3 420 x 297 مم)')
            # parts table (bottom left), up to 24 rows in 3 columns
            p.setPen(QtGui.QPen(QtGui.QColor('#182b40'),3));p.drawLine(100,2520,4100,2520)
            p.setFont(QtGui.QFont(FONT,9,QtGui.QFont.Bold));p.setPen(QtGui.QColor('#111111'))
            p.drawText(QtCore.QRectF(150,2530,2100,50),int(QtCore.Qt.AlignRight),'قائمة الأجزاء')
            p.setFont(QtGui.QFont(FONT,8))
            shown=group_rows[:24]
            for i,(gi,label,qty,mat) in enumerate(shown):
                col=i//8;row=i%8
                x0=150+col*700
                p.drawText(QtCore.QRectF(x0,2585+row*35,680,34),int(QtCore.Qt.AlignLeft|QtCore.Qt.AlignVCenter),'%d  %s%s%s'%(gi,label[:24],('  x%d'%qty) if qty>1 else '',('  ['+mat[:14]+']') if mat else ''))
            if len(group_rows)>len(shown):
                p.drawText(QtCore.QRectF(150,2585+8*35-6,2000,30),int(QtCore.Qt.AlignLeft),'... و%d أجزاء أخرى غير معروضة'%(len(group_rows)-len(shown)))
            # title block (bottom right)
            tx=2300;ty=2540;rowh=54;rows=[('المشروع',doc.Label),('العنوان','إسقاط هندسي '+vname),('المقياس','1:'+format(denominator,'g')),('الوحدات','مليمتر'),('التاريخ',datetime.date.today().isoformat()),('الحالة','توضيحي، غير معتمد للتنفيذ')]
            p.setPen(QtGui.QPen(QtGui.QColor('#182b40'),3));p.setBrush(QtCore.Qt.NoBrush)
            for i,(k,v) in enumerate(rows):
                y=ty+i*rowh
                p.drawRect(tx,y,1800,rowh);p.drawLine(tx+1200,y,tx+1200,y+rowh)
                p.setPen(QtGui.QColor('#111111'));p.setFont(QtGui.QFont(FONT,9))
                p.drawText(QtCore.QRectF(tx+10,y,1180,rowh),int(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter),str(v)[:60])
                p.drawText(QtCore.QRectF(tx+1210,y,580,rowh),int(QtCore.Qt.AlignRight|QtCore.Qt.AlignVCenter),k)
                p.setPen(QtGui.QPen(QtGui.QColor('#182b40'),3))
        finally:painter.end()
        with open(path_for_python(temp),'rb') as f:
            if f.read(5)!=b'%PDF-':raise IOError('Invalid PDF')
        os.replace(path_for_python(temp),path_for_python(target))
    finally:
        if os.path.exists(path_for_python(temp)):os.remove(path_for_python(temp))
    return {'view':view_name or 'Custom direction','projection_direction':[direction.x,direction.y,direction.z],'scale_denominator':denominator,'projected_model_mm':[bounds.XLength,bounds.YLength],'paper_geometry_mm':[bounds.XLength/denominator,bounds.YLength/denominator],'paper_calibration_mm':100,'paper_size_mm':[420,297],'items':len(item_boxes),'distinct_items':len(groups),'font':FONT,'sheet_version':'v181','materials':sorted(set(g[2] for g in groups if g[2]))}
