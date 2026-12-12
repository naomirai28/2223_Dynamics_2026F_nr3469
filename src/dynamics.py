"""Nonlinear equal-length wishbones. SI units. States are s, d, s_dot, d_dot."""
from pathlib import Path
from types import SimpleNamespace
import json
import numpy as np
import yaml
from scipy.integrate import solve_ivp, cumulative_trapezoid
from scipy.linalg import eigh
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'figures'
DATA = ROOT / 'data'

class Corner:
    def __init__(self):
        self.cfg = yaml.safe_load((DATA/'params.yaml').read_text())
        self.cad = json.loads((ROOT/'model/mass_properties.json').read_text())
        geom = self.cfg['geometry']
        if self.cad['geometry_m'] != geom:
            raise ValueError('Geometry changed. Run model/build.py to update the CAD export.')
        self.L, self.a, self.b = geom['arm_span'], geom['top_eye_x'], geom['top_eye_y']
        self.h = geom['lower_eye']/self.L
        self.spec = self.cfg['run']
        params = self.cfg['suspension']
        self.k, self.c = params['coil_rate'], params['damper']
        self.kt, self.g = params['tire_rate'], params['gravity']
        groups = self.cad['groups']
        self.ms, self.mu = (groups[n]['mass_kg'] for n in ('Chassis','Wheel'))
        arms = [groups[n] for n in ('Lower','Upper')]
        self.A = sum(v['mass_kg'] for v in groups.values())
        self.B = self.mu + sum(w['mass_kg']*w['G_m'][0]/self.L for w in arms)
        self.J = self.mu*self.L**2 + sum(w['IO_kgm2'][2][2] for w in arms)
        self.D0 = self.J/self.L**2
        self.l0 = np.hypot(self.h*self.L-self.a, self.b)
        self.ratio = self.h*self.b/self.l0
        self.F0 = (self.A-self.B)*self.g/self.ratio
        dr = (self.ratio**2-self.h*self.a/self.L)/self.l0
        self.kw = self.k*self.ratio**2 + self.F0*dr
        self.cw = self.c*self.ratio**2
        self.M = np.array([[self.A,self.B],[self.B,self.D0]])
        self.K = np.array([[self.kt,self.kt],[self.kt,self.kt+self.kw]])
        self.C = np.diag([0.,self.cw])
        self.freq2, self.modes = eigh(self.K, self.M)

    def road(self,t,speed):
        """Height and analytic vertical velocity of one raised cosine."""
        if not speed:
            return 0., 0.
        duration = self.spec['bump_length']/speed
        u = np.clip((t-self.spec['onset'])/duration,0.,1.)
        height = self.spec['bump_height']
        return height*np.sin(np.pi*u)**2, height*np.pi/duration*np.sin(2*np.pi*u)

    def linkage(self,d):
        p = np.sqrt(self.L**2-d*d)
        ell = np.hypot(self.h*p-self.a, self.b-self.h*d)
        return p, self.l0-ell, self.h*(self.b-self.a*d/p)/ell

    def acceleration(self,y,road,linear=False,damped=True):
        s,d,v,w = y
        Q = self.kt*(road-s-d)
        if linear:
            D = self.D0
            rhs = Q-self.kw*d-(self.cw*w if damped else 0.)
        else:
            p,dx,ratio = self.linkage(d)
            D = self.J/p**2
            R = (self.F0+self.k*dx)*ratio - (self.A-self.B)*self.g
            rhs = Q-R-D*d*w*w/p**2-(self.c*ratio**2*w if damped else 0.)
        det = self.A*D-self.B**2
        return (D*Q-self.B*rhs)/det, (self.A*rhs-self.B*Q)/det

    def run(self,speed=0.,*,linear=False,damped=True,release=None,dt=None,end=None):
        """Free release for speed=0. Set release manually to test other starts."""
        cfg = self.spec
        dt, end = dt or cfg['dt'], end or cfg['duration']
        t=np.linspace(0,end,round(end/dt)+1)
        if release is None:
            release=0 if speed else cfg['free_release']
        def ode(x,y):
            return y[2],y[3],*self.acceleration(y,self.road(x,speed)[0],linear,damped)
        sol=solve_ivp(ode,[0,end],[release,-release,0,0],t_eval=t,
                      method='DOP853',max_step=0.003,rtol=2e-10,atol=2e-12)
        if not sol.success:
            raise RuntimeError(sol.message)
        s,d,v,w = sol.y
        r,rd=self.road(t,speed) if speed else (np.zeros_like(t),np.zeros_like(t))
        acc,rel_acc = self.acceleration(sol.y,r,linear,damped)
        p,dx,ratio=self.linkage(d)
        D=self.D0 if linear else self.J/p**2
        T=(self.A*v*v+2*self.B*v*w+D*w*w)/2
        if linear:
            Vspring=self.kw*d*d/2
            losses=self.cw*w*w
        else:
            Vspring=self.k*dx*dx/2+self.F0*dx-(self.A-self.B)*self.g*d
            losses=self.c*(ratio*w)**2
        V=Vspring+self.kt*(s+d-r)**2/2
        Q=self.kt*(r-s-d)
        work=cumulative_trapezoid(Q*rd,t,initial=0.)
        lost=cumulative_trapezoid(losses if damped else np.zeros_like(t),t,initial=0.)
        residual=T+V-T[0]-V[0]+lost-work
        return SimpleNamespace(t=t,s=s,d=d,v=v,w=w,u=s+d,vu=v+w,acc=acc,
            rel_acc=rel_acc,au=acc+rel_acc,r=r,rd=rd,p=p,vx=-d*w/p,
            ax=-d*rel_acc/p-self.L**2*w*w/p**3,angle=np.arcsin(d/self.L),
            omega=w/p,alpha=rel_acc/p+d*w*w/p**3,shock=dx,ratio=ratio,
            N=self.A*self.g+Q,T=T,V=V,E=T+V,lost=lost,work=work,resid=residual,speed=speed)

    def linear_checks(self):
        # Two independent pure modes at infinitesimal amplitude, without damping.
        freqs=[]
        for j in range(2):
            y0=np.r_[self.modes[:,j]*1e-4,0.,0.]
            def f(t,y):
                return *y[2:],*self.acceleration(y,0.,True,False)
            def peak(t,y):
                return y[2]
            sol=solve_ivp(f,[0,3],y0,events=peak,rtol=1e-10,atol=1e-13,max_step=.002)
            freqs.append(1/np.mean(np.diff(sol.t_events[0][::2])))
        # Independent 1-DOF limit. Lock the wheel vertically, d = -s.
        m=self.A-2*self.B+self.D0
        wn=np.sqrt(self.kw/m)
        zeta=self.cw/(2*m*wn)
        t=np.linspace(0,1.6,32001)
        res=solve_ivp(lambda _,x:[x[1],-(self.kw*x[0]+self.cw*x[1])/m],
                      [0,t[-1]],[.010,0.],t_eval=t,rtol=1e-11,atol=1e-14)
        x=res.y[0]
        idx=np.r_[0,find_peaks(x)[0]][:3]
        decr=np.log(x[idx[0]]/x[idx[-1]])/(len(idx)-1)
        fit=decr/np.hypot(2*np.pi,decr)
        fitted_wn=2*np.pi/np.mean(np.diff(t[idx]))/np.sqrt(1-fit**2)
        return SimpleNamespace(freq=np.sqrt(self.freq2)/(2*np.pi),observed=np.array(freqs),
            t=t,x=x,idx=idx,zeta=zeta,fit=fit,wn=wn,estimate=fitted_wn,m=m)
