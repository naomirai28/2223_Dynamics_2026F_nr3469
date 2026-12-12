"""Independent geometry, Newton-Euler, energy and convergence checks."""
from pathlib import Path
import sys
import unittest

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from dynamics import Corner

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q=Corner()
        cls.b=cls.q.run(cls.q.spec['speed'])

    def test_rim_and_parallel_axis(self):
        m=np.pi*.166*(.136**2-.131**2)*2700
        c=self.q.cad['components']['Rim_barrel']
        self.assertAlmostEqual(m,c['mass_kg'],places=8)
        self.assertAlmostEqual(.5*m*(.136**2+.131**2),c['IG_kgm2'][0][0],places=9)
        for item in self.q.cad['groups'].values():
            d=np.subtract(item['G_m'],item['O_m'])
            mat=np.array(item['IG_kgm2'])
            self.assertGreater(np.min(np.linalg.eigvalsh(mat)),0)
            np.testing.assert_allclose(mat+item['mass_kg']*((d@d)*np.eye(3)-np.outer(d,d)),
                                       item['IO_kgm2'],atol=1e-10)

    def test_equilibrium_and_road(self):
        q=self.q
        np.testing.assert_allclose(q.acceleration(np.zeros(4),0.),0.,atol=1e-10)
        for v in q.spec['test_speeds']:
            x=q.spec['onset']+np.array([0.,.5,1.])*q.spec['bump_length']/v
            r,rd=q.road(x,v)
            np.testing.assert_allclose(r,[0,q.spec['bump_height'],0],atol=1e-12)
            np.testing.assert_allclose(rd,0,atol=1e-12)

    def test_arm_constraint(self):
        b=self.b
        np.testing.assert_allclose(b.p**2+b.d**2,self.q.L**2,atol=1e-14)
        np.testing.assert_allclose(b.p*b.vx+b.d*b.w,0,atol=1e-12)
        np.testing.assert_allclose(b.p*b.ax+b.d*b.rel_acc+b.vx**2+b.w**2,0,atol=1e-11)

    def test_newton_euler(self):
        # Project the actual component accelerations onto heave and arm angle,
        # using COM inertia rather than the pivot inertia used in the ODE.
        q,b=self.q,self.b
        sy,cy=np.sin(b.angle),np.cos(b.angle)
        ex,ey=-sy,cy
        total_vertical=q.ms*b.acc+q.mu*b.au
        arm_moment=q.mu*q.L*(ex*b.ax+ey*b.au)
        gravity_moment=-q.mu*q.g*b.p
        for key in ['Upper','Lower']:
            arm=q.cad['groups'][key]
            x,m=arm['G_m'][0],arm['mass_kg']
            ax=x*(ex*b.alpha-cy*b.omega**2)
            ay=b.acc+x*(ey*b.alpha-sy*b.omega**2)
            total_vertical+=m*ay
            arm_moment+=m*x*(ex*ax+ey*ay)+arm['IG_kgm2'][2][2]*b.alpha
            gravity_moment-=m*q.g*x*cy
        # Moment of the force applied to C by the inclined coilover.
        cx,cy_lower=q.h*b.p,q.h*b.d
        ux,uy=q.a-cx,q.b-cy_lower
        length=np.hypot(ux,uy)
        compression_rate=(ux*q.h*b.vx+uy*q.h*b.w)/length
        force=q.F0+q.k*(q.l0-length)+q.c*compression_rate
        external=b.p*b.N+gravity_moment-force*(cx*uy-cy_lower*ux)/length
        np.testing.assert_allclose(total_vertical,b.N-q.A*q.g,atol=1.e-8)
        np.testing.assert_allclose(arm_moment,external,atol=1.e-8)

    def test_linearization(self):
        q=self.q
        step=1.e-6
        jac=np.column_stack([(np.array(q.acceleration(y,0))-q.acceleration(-y,0))/(2*step)
                             for y in step*np.eye(4)])
        np.testing.assert_allclose(jac,-np.linalg.solve(q.M,np.hstack((q.K,q.C))),rtol=2e-7,atol=2e-6)
        fit=q.linear_checks()
        np.testing.assert_allclose(fit.freq,fit.observed,rtol=1.e-6)
        self.assertAlmostEqual(fit.fit,fit.zeta,places=5)
        self.assertLess(abs(fit.wn-fit.estimate),1.e-3)

    def test_energy_and_output_resolution(self):
        q,b=self.q,self.b
        un=q.run(damped=False)
        self.assertLess(np.ptp(un.E)/un.E[0],1.e-6)
        self.assertLess(np.max(np.diff(q.run().E)),1.e-8)
        self.assertLess(max(abs(b.resid)),1e-3)
        other=q.run(b.speed,dt=q.spec['dt']/2)
        self.assertLess(abs(max(abs(b.acc))-max(abs(other.acc))),1e-3)
        self.assertLess(max(abs(other.resid)),max(abs(b.resid))*.3)
        self.assertGreater(min(b.N),0)

if __name__=='__main__':
    unittest.main()
