"""Generate a coloured STEP assembly, display mesh and rigid-body property export.

Run from anywhere with python model/build.py (optional CAD dependencies).
CAD dimensions are mm. The mass export uses SI. X outboard, Y up, Z aft.
Only the four inertia groups enter the equations. The coilover is ideal.
"""
from pathlib import Path
import json
import math
import numpy as np
import yaml
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "model"
g = yaml.safe_load((ROOT / "data/params.yaml").read_text())["geometry"]
L, H, C, X, Y, W, R = (1000*g[k] for k in
    ("arm_span", "uprights", "lower_eye", "top_eye_x", "top_eye_y",
     "axle_offset", "tire_radius"))
A = L + W
V = cq.Vector
steel, alloy, rubber = 7850, 2700, 210  # effective tire envelope density
ink, slate, alloy_c = "243041", "4D6076", "B2C0CD"
honey, red, ice, silver = "E5A33A", "E53830", "DBE3EB", "8C9BB0"
asm = cq.Assembly(name="FSAE_corner")
groups = {k:cq.Assembly(name=k) for k in
          ("Chassis", "Wheel", "Lower", "Upper", "Damper")}
items, measured = [], []
def vec(a):
    return np.asarray(a, float)

def cyl(a, b, radius):
    v = vec(b)-a
    return cq.Solid.makeCylinder(radius, float(np.linalg.norm(v)), V(*a), V(*v))

def tube(a,b,r,h):
    return cyl(a,b,r).cut(cyl(a,b,h))

def box(a,b):
    return cq.Solid.makeBox(*(vec(b)-a), V(*a))

def zpin(x,y,z1,z2,r):
    return cyl((x,y,z1),(x,y,z2),r)

def axial(x1,x2,r,h=0):
    p,q=(x1,H/2,0),(x2,H/2,0)
    return tube(p,q,r,h) if h else cyl(p,q,r)

def add(gr, name, shape, color, density, mode=None):
    if not shape.isValid() or shape.Volume() <= 0:
        raise ValueError(name)
    rgb=np.array(list(bytes.fromhex(color)))
    groups[gr].add(shape,name=name,color=cq.Color(*map(float,rgb/255)))
    items.append((name, shape, rgb, mode or gr))
    if density:
        m=shape.Volume()*density*1e-9
        G=vec(shape.Center().toTuple())*0.001
        J=np.array(cq.Shape.matrixOfInertia(shape))*density*1e-15
        measured.append((gr,name,density,m,G,J))

def web(x1,x2,y,z0,z1,r,pin):
    # Lug with a semicircular tip and a through bore.
    return box((x1,y-r,z0),(x2,y+r,z1)).fuse(zpin(x2,y,z0,z1,r)).cut(
        zpin(x2,y,z0-1,z1+1,pin)).clean()

# Chassis corner. The block is the distributed mass of the driver and vehicle
# represented by a compact test ballast. No specific team's dimensions are used.
add("Chassis","Equivalent_ballast",box((-245,-35,-155),(-45,305,155)),"284762",alloy)
for side, tag in [(-1,"F"),(1,"R")]:
    z=115*side
    add("Chassis",tag+"_post",box((-45,-20,z-17),(-15,222,z+17)),slate,alloy)
    for y, prefix in [(0,"L"),(H,"U")]:
        for offset,suffix in [(-19,"a"),(19,"b")]:
            add("Chassis",prefix+tag+suffix,web(-15,0,y,z+offset-3,z+offset+3,13,6),silver,alloy)
        add("Chassis",prefix+tag+"_pin",zpin(0,y,z-22,z+22,6),honey,steel)
        for s in [-1,1]:
            add("Chassis",prefix+tag+str(s)+"_head",zpin(0,y,z+s*22,z+s*26,9),ink,steel)
# High mount, tied to the ballast top edge by a full base plate.
add("Chassis","Shock_tower",box((-80,305,-42),(-45,340,42)),slate,alloy)
for s in [-1,1]:
    add("Chassis","Tower_ear"+str(s),web(-45,X,Y,s*16-4,s*16+4,16,6),silver,alloy)
add("Chassis","Tower_pin",zpin(X,Y,-24,24,6),honey,steel)
for s in [-1,1]:
    add("Chassis","Tower_head"+str(s),zpin(X,Y,s*24,s*29,10),ink,steel)

# Both arms are mirror symmetric about their local horizontal and centre planes.
# Milled yokes have bores through the real pivot axes. Keep the transverse tubes
# centred on the XY plane of each pivot to avoid offset COM terms.
for y, gr in [(0,"Lower"),(H,"Upper")]:
    leg=9 if gr=="Lower" else 8
    a=zpin(L,y,-12,12,14)
    for s in [-1,1]:
        z=115*s
        a=a.fuse(cyl((0,y,z),(L-7,y,s*4),leg)).fuse(zpin(0,y,z-16,z+16,13))
        a=a.cut(zpin(0,y,z-20,z+20,6))
    # Mill flats at the outboard eye for the 24 mm upright clevis.
    for z1,z2 in [(-45,-11.75),(11.75,45)]:
        a=a.cut(box((L-24,y-16,z1),(L+20,y+16,z2)))
    a=a.cut(zpin(L,y,-18,18,6))
    if gr=="Lower":
        # Centre gap leaves room for the bottom shock eye to rotate.
        for s in [-1,1]:
            a=a.fuse(zpin(C,y,12*s,36*s,12))
        a=a.cut(zpin(C,y,-31,31,6))
        add(gr,"Lower_eye_pin",zpin(C,y,-31,31,6),honey,steel)
    add(gr,gr+"_wishbone",a.clean(),ice if gr=="Upper" else silver,alloy)

# Upright and wheel, all fixed relative to the axle in this bump test.
p=box((L+18,-12,-22),(L+39,H+12,22))
for y in (0,H):
    for s in [-1,1]:
        z=17*s
        q=box((L,y-12,z-5),(L+18,y+12,z+5)).fuse(zpin(L,y,z-5,z+5,12))
        p=p.fuse(q).cut(zpin(L,y,z-6,z+6,6))
    add("Wheel","Upright_pin_"+str(int(y)),zpin(L,y,-22,22,6),honey,steel)
    for s in [-1,1]:
        add("Wheel","Knuckle_"+str(int(y))+"_"+str(s),zpin(L,y,s*22,s*27,9),ink,steel)
for dy in [-48,48]:
    p=p.cut(cyl((L+15,H/2+dy,0),(L+44,H/2+dy,0),11))
add("Wheel","Upright",p.clean(),slate,alloy)
add("Wheel","Hub",axial(L+39,A+27,27,13),silver,alloy)
add("Wheel","Rotor_hat",axial(A-49,A-44,52,27),ink,alloy)
disc=axial(A-49,A-44,104,52)
for j in range(24):
    t=math.pi*j/12
    r=85+7*(j%2)
    y,z=H/2+r*math.cos(t),r*math.sin(t)
    disc=disc.cut(cyl((A-51,y,z),(A-42,y,z),4))
add("Wheel","Disc",disc,"8E999F",steel)
# Slick tire as a rounded annulus. The bead rings are separate.
tire=cq.Workplane(obj=axial(A-89,A+89,R,136)).edges("%CIRCLE").fillet(14).val()
add("Wheel","Slick",tire,"252930",rubber)
# Constant-section rim is the independent inertia check in the report.
add("Wheel","Rim_barrel",axial(A-83,A+83,136,131),slate,alloy)
for s in [-1,1]:
    add("Wheel","Bead_"+str(s),axial(A+83*s,A+88*s,136,127),silver,alloy)
hub=axial(A+27,A+42,44,16)
for j in range(6):
    # Spokes are drafted in the plane normal to the spindle, trimmed at the bore.
    spoke=(cq.Workplane("YZ", origin=(A+27,H/2,0))
           .polyline([(32,-16),(32,16),(133,8),(133,-8)]).close().extrude(15).val()
           .rotate((0,H/2,0),(1,H/2,0),j*60+15))
    hub=hub.fuse(spoke.intersect(axial(A+26,A+43,131)))
for j in range(4):
    t=j*math.pi/2+math.pi/4
    y,z=H/2+32*math.cos(t),32*math.sin(t)
    hub=hub.cut(cyl((A+26,y,z),(A+43,y,z),5))
    add("Wheel","Stud_"+str(j),cyl((A+27,y,z),(A+47,y,z),5),ice,steel)
    add("Wheel","Bolt_"+str(j),cq.Workplane("YZ",origin=(A+47,y,z)).polygon(6,16).extrude(6).val(),slate,steel)
add("Wheel","Six_spoke_center",hub.clean(),honey,alloy)
add("Wheel","Cap",axial(A+27,A+49,16),ink,alloy)
add("Wheel","Center_lock",cq.Workplane("YZ",origin=(A+49,H/2,0)).polygon(6,40).extrude(12).val(),silver,alloy)

# Ideal two-force member. The spring is swept on a true helix, in millimetres.
E=vec([X-C,Y,0]); ell=np.linalg.norm(E); E/=ell
def point(t):
    return vec([C,0,0])+t*E
def shock(name,a,b,r,col,mode="Bottom",bore=0):
    sh=tube(point(a),point(b),r,bore) if bore else cyl(point(a),point(b),r)
    add("Damper",name,sh,col,0,mode)
for t,side,sg in [(0,"Bottom",1),(ell,"Top",-1)]:
    x,y,_=point(t)
    eye=zpin(x,y,-12,12,14).cut(zpin(x,y,-13,13,6))
    stem=cyl(point(t+sg*8),point(t+sg*29),9)
    add("Damper",side+"_eye",eye.fuse(stem).clean(),slate,0,side)
shock("Canister",29,180,16,ink,bore=7.2)
shock("Shaft",90,ell-29,7,ice,"Top")
shock("Lower_seat",49,55,33,honey, bore=16)
shock("Lockring",40,47,23,red,bore=16)
shock("Dust_cap",180,186,16,silver,bore=7.2)
shock("Upper_collar",ell-55,ell-29,15,ink,"Top",7)
shock("Upper_seat",ell-55,ell-49,33,honey,"Top",15)
for i in range(5):
    shock("Thread_"+str(i),60+6*i,63+6*i,17,silver,bore=16)
height=ell-119
helix=cq.Wire.makeHelix(height/9,height,25)
coil=(cq.Workplane("XZ").center(25,0).circle(4.5).sweep(helix,isFrenet=True).val()
      .rotate((0,0,0),tuple(np.cross([0,0,1],E)),90).translate(tuple(point(59.5))))
add("Damper","Coil",coil,red,0,"Coil")

# Exact geometric integrals from CAD, shifted and combined only after converting
# each homogeneous component's unit-density inertia into SI units.
def shift(m,d):
    return m*((d@d)*np.eye(3)-np.outer(d,d))

def accumulate(select,origin):
    rec=[r for r in measured if select(r)]
    m=sum(r[3] for r in rec)
    center=sum(r[3]*r[4] for r in rec)/m
    J=sum(r[5]+shift(r[3],r[4]-center) for r in rec)
    o=vec(origin)*1e-3
    return dict(mass_kg=m,G_m=center.tolist(),IG_kgm2=J.tolist(),
                principal_kgm2=np.linalg.eigvalsh(J).tolist(),O_m=o.tolist(),
                IO_kgm2=(J+shift(m,center-o)).tolist())

data={"geometry_m":g,"groups":{},"components":{}}
for gr,o in [("Chassis",[0,0,0]),("Lower",[0,0,0]),("Upper",[0,H,0]),("Wheel",[A,H/2,0])]:
    data["groups"][gr]=accumulate(lambda r:r[0]==gr,o)
for gr,n,rho,m,c,J in measured:
    data["components"][n]=dict(group=gr,density_kgm3=rho,mass_kg=m,G_m=c.tolist(),IG_kgm2=J.tolist())
(OUT/"mass_properties.json").write_text(json.dumps(data,indent=2)+"\n")
for key,row in data['groups'].items():
    print(key, row["mass_kg"],row["G_m"],row["IO_kgm2"][2][2], flush=True)

for group in groups.values():
    asm.add(group)
asm.export(str(OUT/"FSAE_Corner.step"),write_pcurves=False)
# CAD tessellation for portable rendering. Retain the body ID on every face.
vertices=[]; triangles=[]; colors=[]; motions=[]; n=0
for name, solid, rgb, mode in items:
    points, tri=solid.tessellate(0.25,0.20)
    vertices.append(np.array([v.toTuple() for v in points]))
    triangles.append(np.array(tri)+n)
    colors.extend([rgb]*len(tri)); motions.extend([mode]*len(points))
    n+=len(points)
np.savez_compressed(OUT/"display.npz",xyz=np.vstack(vertices).astype("f4"),
    faces=np.vstack(triangles).astype("i4"),rgb=np.array(colors,dtype="u1"),
    mode=np.array(motions,dtype="U7"))
print(len(items),"parts,",n,"vertices,",len(colors),"triangles.")

# Flat imports for the optional SOLIDWORKS desktop macro. Solids retain the
# assembly coordinates, so mating their origins reproduces the ride position.
sw = OUT / "SolidWorks" / "solids"
sw.mkdir(parents=True,exist_ok=True)
lines=[]
for i,(name, solid, rgb, mode) in enumerate(items,1):
    key=f"QC{i:02}_{name}"
    if name != "Equivalent_ballast":
        solid.exportStep(str(sw/(key+".step")),write_pcurves=False)
    lines.append(','.join([key,*map(str,rgb)]))
(sw.parent/"manifest.csv").write_text('\n'.join(lines)+'\n',encoding="ascii")
