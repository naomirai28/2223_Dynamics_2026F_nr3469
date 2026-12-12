"""Orthographic visible edges from STEP. Export model-space DXF and A3 print."""
from pathlib import Path
import json
import math
import numpy as np
import cadquery as cq
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.BRepLib import BRepLib
import ezdxf
from ezdxf.enums import TextEntityAlignment
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor

out=Path(__file__).resolve().parent
def project(model,eye,right):
    algo=HLRBRep_Algo()
    algo.Add(model.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(),gp_Dir(*eye),gp_Dir(*right))))
    algo.Update()
    algo.Hide()
    comp=HLRBRep_HLRToShape(algo)
    result=[]
    for wire in (comp.VCompound(),comp.Rg1LineVCompound(),comp.OutLineVCompound()):
        if wire.IsNull(): continue
        BRepLib.BuildCurves3d_s(wire,1e-6)
        for edge in cq.Shape.cast(wire).Edges():
            if edge.Length()<.08:continue
            pts=edge.sample(0.08)[0]
            xy=np.array([p.toTuple()[:2] for p in pts])
            if len(xy)<2:continue
            if edge.IsClosed():xy=np.vstack([xy,xy[0]])
            result.append(xy)
    return result

def views():
    solid=cq.importers.importStep(str(out/'FSAE_Corner.step')).val()
    for name,z,x in [('front',(0,0,1),(1,0,0)),('plan',(0,1,0),(1,0,0)),
                     ('right',(1,0,0),(0,0,-1)),('axon',(1,1,1),(1,0,-1))]:
        print('Projecting',name,flush=True)
        yield name,project(solid,z,x)

def sheet(contours):
    pdf=Canvas(str(out/'Corner_drawing.pdf'),pagesize=(420*mm,297*mm))
    pdf.setTitle('QC-01  |  Formula SAE suspension layout')
    pdf.setAuthor('nr3469 | CAD assisted by OpenAI Codex')
    pdf.scale(mm,mm)
    pdf.setLineCap(1);pdf.setLineJoin(1)
    dx=ezdxf.new('R2010',setup=True)
    dx.units=ezdxf.units.MM
    m=dx.modelspace()
    colors={'VISIBLE':('#15283F',7,.23),'DIM':('#126E77',4,.17),
            'TITLE':('#142C42',7,.32),'CENTRE':('#647B90',8,.13),'DETAIL':('#1D3953',7,.15)}
    for k,(html,aci,w) in colors.items():dx.layers.add(k,color=aci)
    def line(pts,layer='VISIBLE',weight=None):
        color,_,width=colors[layer]
        pdf.setLineWidth(weight or width);pdf.setStrokeColor(HexColor(color))
        path=pdf.beginPath();path.moveTo(*pts[0])
        for xy in pts[1:]:path.lineTo(*xy)
        pdf.drawPath(path)
        m.add_lwpolyline(np.array(pts)*4,dxfattribs={'layer':layer})
    def note(x,y,t,h=3,layer='TITLE',align='left',angle=0,bold=False):
        pdf.saveState();pdf.setFillColor(HexColor(colors[layer][0]))
        pdf.translate(x,y);pdf.rotate(angle)
        pdf.setFont('Helvetica-Bold' if bold else 'Helvetica',h/.71)
        {'left':pdf.drawString,'middle':pdf.drawCentredString,'right':pdf.drawRightString}[align](0,0,t)
        pdf.restoreState()
        attach={'left':TextEntityAlignment.LEFT,'middle':TextEntityAlignment.CENTER,
                'right':TextEntityAlignment.RIGHT}[align]
        m.add_text(t,height=h*4,rotation=angle,dxfattribs={'layer':layer}).set_placement((4*x,4*y),align=attach)
    def rect(x,y,X,Y,layer='TITLE'):
        line([[x,y],[X,y],[X,Y],[x,Y],[x,y]],layer)
    def center(x,y,X,Y):
        a=np.array([x,y]);b=np.array([X,Y])
        direction=(b-a)/np.linalg.norm(b-a)
        for u in np.arange(0,np.linalg.norm(b-a),12):
            for u0,u1 in [(u,u+7),(u+8.8,u+10.2)]:
                if u0<np.linalg.norm(b-a):
                    line([a+direction*u0,a+direction*min(u1,np.linalg.norm(b-a))],'CENTRE')
    def dim(A,B,pos,txt,vertical=False):
        def xy(a,b):return (b,a) if vertical else (a,b)
        a,o=(A[::-1] if vertical else A);b,p=(B[::-1] if vertical else B)
        for x,y,sg in [(a,o,1),(b,p,-1)]:
            sign=1 if pos>y else -1
            line([xy(x,y+sign),xy(x,pos+1.5*sign)],'DIM')
            line([xy(x+2.7*sg,pos-.54),xy(x,pos),xy(x+2.7*sg,pos+.54)],'DIM',.25)
        line([xy(a,pos),xy(b,pos)],'DIM')
        note(*xy((a+b)/2,pos-1.4 if vertical else pos+1.3),txt,2.65,'DIM','middle',90 if vertical else 0)
    rect(7,7,413,290)
    line([[7,34],[413,34]],'TITLE')
    for x in [211,296,362]:line([[x,7],[x,34]],'TITLE')
    note(14,24,'Formula SAE   /   Double wishbone suspension',5.05,bold=True)
    note(14,13,'GENERAL ARRANGEMENT     |     STATIC RIDE HEIGHT     |     THIRD-ANGLE PROJECTION',2.48,'DIM',bold=True)
    note(217,24,'NYU TANDON    /    ME-UY 2223',2.85,bold=True)
    note(217,13,'nr3469     /     FALL 2026',2.75)
    note(302,24,'1 : 4     /     mm     /     A3',3.1,bold=True)
    note(302,13,'REFERENCE ONLY',2.6)
    note(368,23,'QC-01',4.8,bold=True)
    note(368,13,'REV A     /     1 OF 1',2.7)
    for name,entities in contours:
        xo,yo,s={'front':(97,80,4),'plan':(97,227,4),'right':(326,80,4),'axon':(281,226,6.5)}[name]
        if name=='axon':
            allpts=np.vstack(entities)
            ctr=(allpts.min(0)+allpts.max(0))/2
            s=max(np.ptp(allpts[:,0])/109,np.ptp(allpts[:,1])/84)
        else:ctr=0.
        for edge in entities:
            line((np.asarray(edge)-ctr)/s+[xo,yo],'DETAIL' if name=='axon' else 'VISIBLE')
    center(169,101.25,226,101.25)
    center(199.5,40,199.5,162)
    center(171,227,227,227)
    center(263,101.25,389,101.25)
    center(326,39,326,164)
    dim((97,77),(148.25,77),61,'205')
    dim((97,77),(172,77),48,'300')
    dim((170,80),(170,122.5),159,'170',True)
    dim((177.25,170),(221.75,170),163.5,'178')
    dim((36,188.25),(36,265.75),23,'310',True)
    dim((35.75,265.75),(85.75,265.75),275,'200')
    dim((326,44.25),(326,158.25),397,'DIA 456',True)
    note(13,280,'TOP',3.05,bold=True)
    note(13,164,'FRONT',3.05,bold=True)
    note(262,164,'RIGHT',3.05,bold=True)
    note(282,175,'ISOMETRIC    /    NTS',2.65,'CENTRE','middle',bold=True)
    note(89,68,'P',3.5,'DIM',bold=True)
    note(142,70,'C',3.5,'DIM',bold=True)
    note(166,70,'B',3.5,'DIM',bold=True)
    note(110,167,'U',3.5,'DIM',bold=True)
    note(345,270,'PIVOT LOCATIONS',3.45,bold=True)
    note(345,261,'Front view    /    X, Y in mm',2.75,'CENTRE')
    for j,(tag,desc,xy) in enumerate([('P','Inner pin','0, 0'),('B','Outer pin','300, 0'),
                      ('C','Lower eye','205, 0'),('U','Upper eye','45, 320'),('H','Hub','410, 85')]):
        y=250-9*j
        note(345,y,tag,2.95,'DIM',bold=True)
        note(353,y,desc,2.75)
        note(404,y,xy,2.75,align='right')
    line([[345,208],[405,208]],'DIM')
    note(345,199,'Eye spacing    357.77 mm',2.75)
    note(345,191,'Pin diameter    12 mm',2.75)
    note(345,183,'Inner pin spacing    230 mm',2.6)
    note(345,175,'Hidden edges omitted',2.6,'CENTRE')
    note(202.3,104,'H',3,'DIM',bold=True)
    pdf.showPage();pdf.save()
    dx.set_modelspace_vport(height=1220,center=(840,594))
    dx.saveas(out/'Corner_layout.dxf')

if __name__=='__main__':
    sheet(views())
