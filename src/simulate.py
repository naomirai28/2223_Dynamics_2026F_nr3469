"""Run with python src/simulate.py. Pass --no-animation for a quick rerun."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
import argparse
import numpy as np
from dynamics import Corner, DATA, FIG
import plots
from render import Scene
from motion import animate

def summary(q,b):
    return [b.speed,q.spec['bump_length']/b.speed,b.s.max()*1e3,
            abs(b.acc).max(),abs(b.d).max()*1e3,b.N.min(),b.t[b.s.argmax()],
            b.d.max()*1e3,b.d.min()*1e3,b.work[-1],max(abs(b.resid))]

def histories(b):
    names=['t_s','road_m','P_y_m','P_vy_m_s','P_ay_m_s2','B_x_m','B_y_m',
        'B_vx_m_s','B_vy_m_s','B_ax_m_s2','B_ay_m_s2','d_m','theta_rad',
        'omega_rad_s','alpha_rad_s2','shock_compression_m','normal_N','T_J','V_J',
        'E_J','road_work_J','dissipation_J','balance_error_J']
    data=[b.t,b.r,b.s,b.v,b.acc,b.p,b.u,b.vx,b.vu,b.ax,b.au,b.d,b.angle,
          b.omega,b.alpha,b.shock,b.N,b.T,b.V,b.E,b.work,b.lost,b.resid]
    np.savetxt(DATA/'reference.csv',np.column_stack(data),delimiter=',',
               header=','.join(names),comments='',fmt='%.10g')

def run(animation=True):
    FIG.mkdir(exist_ok=True)
    q=Corner()
    print("Solving releases and fixed-profile speed sweep...",flush=True)
    free=q.run()
    undamped=q.run(damped=False)
    checks=q.linear_checks()
    v0=q.spec['speed']
    speeds=q.spec['test_speeds']
    vmin,vmax=q.spec['sweep']
    runs={v:q.run(v) for v in sorted(set(range(vmin,vmax+1))|set(speeds)|{v0})}
    cases=[runs[v] for v in speeds]
    b=runs[v0]
    linear=q.run(v0,linear=True)
    for case in [free,undamped,*runs.values()]:
        if min(case.N)<=0:
            raise ValueError(f'Contact loss at {case.speed:g} m/s. Use a unilateral tire model.')
        if min(q.F0+q.k*case.shock)<=0:
            raise ValueError('Coil spring no longer compressed. Revise the preload model.')
    sweep=np.array([summary(q,case) for case in runs.values()])
    columns=('speed_m_s,crossing_s,peak_body_mm,peak_abs_acc_m_s2,peak_abs_travel_mm,'
             'min_load_N,t_peak_body_s,compression_mm,extension_signed_mm,'
             'net_road_work_J,max_abs_work_residual_J')
    np.savetxt(DATA/'speed_sweep.csv',sweep,header=columns,comments='',fmt='%.9g',delimiter=',')
    histories(b)
    drift=np.ptp(undamped.E)/undamped.E[0]
    residual=max(abs(b.resid))
    lines=[
        f'A = {q.A:.8f} kg, B = {q.B:.8f} kg, D0 = {q.D0:.8f} kg, J = {q.J:.8f} kg m^2',
        f'Preload = {q.F0:.6f} N, tire static load = {q.A*q.g:.6f} N',
        f'l0 = {q.l0:.8f} m, ratio = {q.ratio:.8f}, kw = {q.kw:.6f} N/m, cw = {q.cw:.6f} Ns/m',
        f'Undamped natural frequencies (Hz) eigenvalues {checks.freq}, time histories {checks.observed}',
        f'Fixed hub mass = {checks.m:.7f} kg',
        f'Fixed hub wn (rad/s) formula {checks.wn:.7f}, peaks {checks.estimate:.7f}',
        f'Fixed hub damping ratio formula {checks.zeta:.8f}, peaks {checks.fit:.8f}',
        f'Free E0 = {undamped.E[0]:.8f} J, undamped relative span = {drift:.3g}',
        f'Free damped energy after {free.t[-1]:g} s = {free.E[-1]:.6g} J',
        f'Maximum nonlinear vs linear chassis difference at {v0:g} m/s = {max(abs(b.s-linear.s))*1000:.6f} mm',
        f'Reference max absolute balance error = {residual:.6g} J, net input = {b.work[-1]:.7f} J',
        f'Reference maximum inward B shift = {max(q.L-b.p)*1000:.6f} mm',
        f'Smallest tire normal load across all speed trials = {sweep[:,5].min():.4f} N',
        f'Maximum absolute work residual across speed trials = {sweep[:,-1].max():.6g} J',
        '',columns,*[','.join(f'{x:.7g}' for x in summary(q,case)) for case in cases]]
    assert drift < 1e-6 and residual < 1e-3
    assert np.max(np.diff(free.E)) < 1.e-8
    assert np.allclose(checks.freq,checks.observed,rtol=1e-5)
    assert abs(checks.fit-checks.zeta)<1e-3 and abs(checks.estimate-checks.wn)<1e-2
    report='\n'.join(lines)+'\n'
    (FIG/'results.txt').write_text(report)
    print(report,flush=True)
    plots.compare(q,cases,sweep)
    plots.histories(free,cases)
    plots.energies(free,undamped,cases)
    plots.checkplot(q,b,linear,checks)
    plots.points(b)
    plots.fbd()
    plots.frames(q)
    print('Rendering the CAD mesh...',flush=True)
    Scene(q).image(1680,1150,1.72).save(FIG/'cad.png')
    if animation:
        animate(q,b)
    print('Done.',flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--no-animation',action='store_true')
    run(not cli.parse_args().no_animation)
