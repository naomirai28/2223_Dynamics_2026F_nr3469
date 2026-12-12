"""Portable orthographic renderer for the actual CAD triangles, with a depth buffer.

No browser, display server or CAD installation is needed for the simulation.
The damper eyes remain attached to their pivots. Only the spring changes pitch.
"""
import numpy as np
from PIL import Image
from dynamics import ROOT

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)

class Scene:
    def __init__(self,q,az=32,el=17):
        self.q=q
        data=np.load(ROOT/'model/display.npz')
        self.xyz=data['xyz'].astype(float)
        self.faces=data['faces']
        self.rgb=data['rgb'].astype(float)
        modes=data['mode']
        self.indices={k:np.where(modes==k)[0] for k in np.unique(modes)}
        a,b=np.radians([az,el])
        right=np.array([np.cos(a),0,-np.sin(a)])
        eye=np.array([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)])
        self.cam=np.array([right,np.cross(eye,right),eye]).T
        self.center=np.array([125.,94.,0.])
        self.g={k:v*1000 for k,v in q.cfg['geometry'].items()}
        self.lower=np.array([self.g['lower_eye'],0.])
        self.upper=np.array([self.g['top_eye_x'],self.g['top_eye_y']])
        self.e0=unit(self.upper-self.lower)
        self.length=np.linalg.norm(self.upper-self.lower)

    def add_platen(self):
        # Actuated road pad at the loaded tire radius, not part of the assembly.
        x=self.g['arm_span']+self.g['axle_offset']
        self.y0=self.g['uprights']/2-self.g['tire_radius']
        n=len(self.xyz)
        verts=np.array([[x+dx,self.y0+dy,z] for dx in [-120,120] for dy in [-14,0] for z in [-104,104]])
        quads=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[1,5,7,3],[0,2,6,4]]
        faces=np.array([[a,b,c] for a,b,c,_ in quads]+[[a,c,d] for a,_,c,d in quads])
        self.xyz=np.vstack([self.xyz,verts[faces.ravel()]])
        self.faces=np.vstack([self.faces,np.arange(36).reshape(-1,3)+n])
        self.rgb=np.vstack([self.rgb,[[66,150,156]]*12])
        self.pad=np.arange(n,n+36)

    def pose(self,s=0,d=0,road=0):
        xyz=self.xyz.copy()
        # Front projection is X,Y. Z is the common pin direction.
        x=np.sqrt(self.q.L**2-d*d)*1000
        co=x/(1000*self.q.L)
        si=d/self.q.L
        rot=np.array([[co,si],[-si,co]])
        for key,level in [('Lower',0),('Upper',self.g['uprights'])]:
            ids=self.indices[key]
            xyz[ids,:2]=(xyz[ids,:2]-[0,level])@rot+[0,level]
        xyz[self.indices['Wheel'],:2]+=[x-self.q.L*1000,d*1000]
        lo=self.lower@rot
        hi=self.upper
        e=unit(hi-lo)
        new_length=np.linalg.norm(hi-lo)
        b0=np.column_stack([self.e0,[-self.e0[1],self.e0[0]]])
        b=np.column_stack([e,[-e[1],e[0]]])
        for key in ['Top','Bottom','Coil']:
            ids=self.indices[key]
            loc=(xyz[ids,:2]-self.lower)@b0
            if key=='Top':
                loc[:,0]+=new_length-self.length
            if key=='Coil':
                loc[:,0]+=(loc[:,0]-59.5)*(new_length-self.length)/(self.length-119.)
            xyz[ids,:2]=lo+loc@b.T
        xyz[:,1]+=s*1000
        if hasattr(self,'pad'):
            xyz[self.pad,1]+=(road-s)*1000
            # Local visual compliance at the bottom of the tire envelope.
            # The hub stays rigid. No tire patch force law is inferred here.
            idx=self.indices['Wheel']
            weight=np.clip(1-(self.xyz[idx,1]-self.y0)/42,0,1)**2
            xyz[idx,1]+=weight*(road-s-d)*1000
        return xyz

    def project(self,xyz,width,height,scale):
        v=(xyz-self.center)@self.cam
        return v*[scale,-scale,scale]+[width/2,height/2,0]

    def image(self,w,h,scale,s=0,d=0,bg=(246,248,250),quality=True,road=0):
        xyz=self.pose(s,d,road)
        projected=self.project(xyz,w,h,scale)
        coords=(xyz-self.center)@self.cam
        a,b,c=coords[self.faces].transpose(1,0,2)
        normals=unit(np.cross(b-a,c-a))
        # Face tessellation uses separate vertices at sharp CAD boundaries.
        nv=np.zeros_like(xyz)
        for j in range(3):
            np.add.at(nv,self.faces[:,j],normals)
        nv=unit(nv)
        keep=np.flatnonzero(normals[:,2]>1.e-6)
        tris=self.faces[keep]
        pix,z,idx,norm=scan(projected,tris,nv,w,h)
        # Keep only nearest fragment at each pixel before shading it.
        depth=np.full(w*h,-1.e5,dtype=np.float32)
        np.maximum.at(depth,pix,z)
        good=z.astype('f4')==depth[pix]
        pix=pix[good]
        n=unit(norm[good])
        col=self.rgb[keep[idx[good]]]
        key=unit(np.array([-0.48,0.76,0.47]))
        fill=unit(np.array([0.88,0.1,0.28]))
        diffuse=(.55+.53*np.maximum(0,n@key)+.21*np.maximum(0,n@fill)+.095*n[:,1])
        spec=np.maximum(0,n@unit(key+[0,0,1]))**32
        spec+=.56*np.maximum(0,n@unit(fill+[0,0,1]))**24
        rim=(1-np.clip(n[:,2],0,1))**3
        metal=(col.max(1)>70)
        highlight=(8+59*metal)*spec+rim*(14+21*metal)
        color=col*diffuse[:,None]+highlight[:,None]
        depth=depth.reshape(h,w)
        if quality:
            # Short-range occlusion from nearby visible geometry.
            ao=np.zeros((h,w),'f4')
            for r in [3.,11.,32.]:
                for ang in np.arange(8)*np.pi/4:
                    shift=tuple(np.round(scale*r*np.array([np.cos(ang),np.sin(ang)])).astype(int))
                    delta=(np.roll(depth,shift,(0,1))-depth)/(r*scale)
                    ao+=np.minimum(1,np.maximum(0,delta-.5))*np.exp(-np.abs(delta)*.12)
            color*=1-.039*ao.ravel()[pix,None]
        rgb=np.empty((h*w,3),dtype='uint8')
        rgb[:]=bg
        rgb[pix]=np.clip(color,0,255).astype('uint8')
        return Image.fromarray(rgb.reshape((h,w,3)))

def rows(start,count):
    ids=np.repeat(np.arange(len(count)),count)
    offset=(start-(np.cumsum(count)-count))[ids]
    return ids,np.arange(len(ids))+offset

def scan(points,tri,normals,w,h):
    """Scan-convert the projected triangles with per-vertex normal interpolation."""
    P=points[tri]
    order=np.argsort(P[:,:,1],axis=1)
    i,j,k=tri[np.arange(len(order))[:,None],order].T
    y0,y1,y2=[points[ids,1] for ids in (i,j,k)]
    first=np.clip(np.ceil(y0).astype(int),0,h)
    last=np.clip(np.ceil(y2).astype(int),0,h)
    ids,y=rows(first,last-first)
    a,b,c=i[ids],j[ids],k[ids]
    lower=y>=y1[ids]
    u,v=np.where(lower,b,a),np.where(lower,c,b)
    data=np.column_stack([points,normals]).astype('f4')
    def edge(p,q):
        frac=((y-points[p,1])/(points[q,1]-points[p,1]))[:,None].astype('f4')
        return data[p]+frac*(data[q]-data[p])
    l,r=edge(a,c),edge(u,v)
    left=np.clip(np.ceil(np.minimum(l[:,0],r[:,0])).astype(int),0,w)
    right=np.clip(np.ceil(np.maximum(l[:,0],r[:,0])).astype(int),0,w)
    lines,x=rows(left,right-left)
    alpha=((x-l[lines,0])/(r[lines,0]-l[lines,0])).astype('f4')[:,None]
    values=l[lines,2:]+alpha*(r[lines,2:]-l[lines,2:])
    return y[lines]*w+x,values[:,0],ids[lines],values[:,1:]

if __name__=='__main__':
    from dynamics import Corner
    scene=Scene(Corner())
    scene.image(1680,1150,1.72).save(ROOT/'figures/cad.png')
