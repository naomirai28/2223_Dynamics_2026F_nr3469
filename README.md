# How does speed change a suspension’s response to one bump?

**Formula SAE quarter-car study** · NYU Tandon · ME-UY 2223 · Fall 2026 · nr3469

Over the same 14 mm bump, the chassis rose **19.19 mm at 6 m/s** and **11.61 mm at 18 m/s**. Yet the faster pass produced nearly twice the peak vertical acceleration. The wheel and chassis have less time to move together at the higher speed.

![Animated CAD corner, moving road pad, synchronized wheel and chassis histories and tire load](figures/motion.gif)

The animation shows a 12 m/s pass at one-sixth speed. The teal pad applies the road height under the tire. It represents the road passing beneath a stationary test rig. Neither time trace has been shifted to align its peaks.

[Short report](report/report.pdf) · [STEP assembly](model/FSAE_Corner.step) · [Dimensioned drawing](model/Corner_drawing.pdf) · [SOLIDWORKS files and instructions](model/SolidWorks/) · [Run the simulation](#reproduce-the-study) · [AI disclosure](report/AI.md) · [Original Git history](report/README.md#original-git-history)

## What changes with speed?

Only the crossing time changes. Each run starts from static equilibrium, reaches the bump at 0.20 s and continues to 2.50 s. Travel is the vertical displacement of the wheel relative to the chassis. Each peak is taken over the whole run, including rebound.

| Speed | Time on bump | Peak chassis rise | Peak absolute chassis acceleration | Peak absolute travel | Minimum tire load |
|---:|---:|---:|---:|---:|---:|
| 6 m/s · 21.6 km/h | 0.300 s | 19.19 mm | 4.78 m/s² | 9.32 mm | 375 N |
| 12 m/s · 43.2 km/h | 0.150 s | 15.36 mm | 7.92 m/s² | 12.64 mm | 211 N |
| 18 m/s · 64.8 km/h | 0.100 s | 11.61 mm | 9.28 m/s² | 11.07 mm | 125 N |

![Three speeds compared for chassis height, acceleration, wheel travel and road force](figures/speed.png)

At 6 m/s the chassis has time to follow the wheel upward and overshoots the crest. At 18 m/s the tire unloads to about **19% of its static load** of 677 N. That measures vertical contact force. Predicting grip would require a separate tire friction model.

![Peak rise, peak acceleration and minimum contact force for 18 speeds](figures/sweep.png)

The [18-run sweep](data/speed_sweep.csv) shows a broad maximum in chassis rise at 5–6 m/s. A 6 m/s pass lasts 0.300 s, close to one period of the low-frequency mode (0.317 s), which helps explain the large excursion. This is a single transient, so that comparison alone does not establish resonance. The largest absolute travel in the sweep is **12.72 mm at 11 m/s**, mainly on extension.

## Mechanical model

![CAD view showing the chassis equivalent, two arms, inclined coilover and wheel](figures/cad.png)

A rigid chassis mass moves vertically on an ideal guide. Two equal, parallel wishbones keep the upright vertical, while the wheel follows the arc of the arms. A coilover connects the lower arm to the chassis. The force along this inclined spring and damper changes its mechanical advantage as the suspension moves.

- The equivalent ballast represents the chassis and driver carried by one corner. All dimensions, densities and rates are illustrative design values. No NYU Motorsports vehicle data were used.
- The upright, hub, rotor and wheel translate together. There is no spin, steering, camber change, braking, pitch, roll or aerodynamic load. The tire supplies only a vertical spring force. The small sideways motion has no resisting force.
- The rigid arms carry mass. The pins are frictionless. The coilover is an ideal massless force element. The tire uses a hollow-envelope effective density. The drawing shows the static configuration.
- The full model keeps the exact arm geometry. It uses a linear spring and viscous damper along the shock axis and a linear tire while in contact. The solver checks for tire or spring unloading.

The [CAD source](model/build.py) creates 72 solids with CadQuery and Open Cascade. The [A3 drawing](model/Corner_drawing.pdf) and [DXF](model/Corner_layout.dxf) use projections of the STEP geometry. The [desktop macro](model/SolidWorks/BuildCorner.swb) is provided to build a fixed SOLIDWORKS assembly from 71 solid imports and one native extrusion. The original geometry and mass properties were computed outside SOLIDWORKS. The macro is untested in SOLIDWORKS.

### Points and frames

![Position of P and B on the lower wishbone with local frames](figures/frames.png)

The inertial frame has its origin at the lower inboard pivot at equilibrium. X points outboard, Y up and Z out of the front view. Both point frames are attached to the **same rigid lower wishbone**. Their local x axes run from P toward B, their y axes rotate 90° counterclockwise from x, and their z axes lie along the pin direction. The frame at P rotates even though its origin only moves vertically.

| Point | Reason for tracking it | Position in the fixed frame, m |
|---|---|---|
| P, inboard pivot | Measures the motion passed to the chassis | $(0,s,0)$ |
| B, outboard joint | Receives the upright motion and sets the arm angle | $(p,s+d,0)$ |

The independent coordinates are chassis heave $s$ and relative vertical travel $d$. Wheel rise is $u=s+d$. With arm length $L=0.300$ m, $p=\sqrt{L^2-d^2}$, $\theta=\arcsin(d/L)$ and $\omega=\dot d/p$. Both frames use the rotation $R_z(\theta)$. The upper arm pivots are 170 mm above the lower ones.

```math
\mathbf v_P=(0,\dot s,0),\quad \mathbf a_P=(0,\ddot s,0)
```

```math
\mathbf v_B=\left(-\frac{d\dot d}{p},\dot s+\dot d,0\right),\quad
\mathbf a_B=\left(-\frac{d\ddot d}{p}-\frac{L^2\dot d^2}{p^3},\ddot s+\ddot d,0\right)
```

![Point motion and inward swing at 12 m/s](figures/points.png)

At 12 m/s, B reaches its highest position at 0.2825 s and P at 0.3270 s. The **44.5 ms lag** is visible in the first panel. B moves inward by only 0.266 mm at maximum extension, consistent with a 300 mm arm rotating through about 2.4°. The [reference history](data/reference.csv) includes both points, angular velocity, angular acceleration and energy.

## CAD mass properties

The [mass export](model/mass_properties.json) includes each component and the combined groups. SI conversion uses $10^{-9}$ for mm³ and $10^{-15}$ for mm⁵ before multiplying by density. Aluminum, steel and the effective tire envelope use 2700, 7850 and 210 kg/m³ respectively.

The matrices below are symmetric. Each six-entry tuple gives the **actual matrix entries** $(I_{xx},I_{yy},I_{zz},I_{xy},I_{xz},I_{yz})$ in kg·m². Off-diagonals already include the inertia-tensor sign. Positions use the equilibrium axes. Entries below the displayed precision are rounded to zero.

| Group | Mass (kg) | Centre G (m) | Principal moments (kg·m²) |
|---|---:|---|---|
| Chassis | 59.02141 | (−0.140740, 0.135509, 0) | 0.697669, 0.795932, 1.053688 |
| Lower arm | 0.59120 | (0.146500, 0, 0) | 0.002760, 0.005074, 0.007803 |
| Upper arm | 0.41917 | (0.134138, 0.170000, 0) | 0.002350, 0.004192, 0.006520 |
| Wheel group | 8.95270 | (0.400795, 0.085000, 0) | 0.116676, 0.119245, 0.187630 |

| Group | Reference O (m) | Inertia at G (kg·m²) | Inertia at O (kg·m²) |
|---|---|---|---|
| Chassis | (0, 0, 0) | (1.053662, 0.697695, 0.795932, −0.003024, 0, 0) | (2.137449, 1.866771, 3.048795, 1.122599, 0, 0) |
| Lower arm | (0, 0, 0) | (0.002760, 0.007803, 0.005074, 0, 0, 0) | (0.002760, 0.020491, 0.017763, 0, 0, 0) |
| Upper arm | (0, 0.170, 0) | (0.002350, 0.006520, 0.004192, 0, 0, 0) | (0.002350, 0.014063, 0.011734, 0, 0, 0) |
| Wheel group | (0.410, 0.085, 0) | (0.187630, 0.116676, 0.119245, 0, 0, 0) | (0.187630, 0.117434, 0.120004, 0, 0, 0) |

**Hand checks.** For the annular rim barrel alone, $m=2700\pi(0.166)(0.136^2-0.131^2)=1.879763$ kg. Its axial inertia is $I_{xx}=m(0.136^2+0.131^2)/2=0.0335133$ kg·m², matching the CAD integral. For the lower arm, the parallel-axis theorem gives $I_{P,zz}=0.0050741+0.591202(0.146500)^2=0.0177626$ kg·m². The CAD-based result is 0.0177627 kg·m². Only the arms rotate, so their pivot moments about Z enter the dynamics.

## Equations of motion

![Free-body diagrams of all four moving groups with pin, shock, weight and tire forces](figures/free_body.png)

Each $\mathbf P_i$ acts on arm $i$ at its inboard pin. Each $\mathbf H_i$ acts on the upright at the outboard joint. The other member receives the opposite force. The guide constrains lateral motion and rotation without doing work. The shock direction $\mathbf n$ points from the lower eye C toward the upper eye U.

### Geometry and static equilibrium

The lower eye lies at fraction $h=205/300$ along the lower arm. Relative to P, the top eye is at $(a,b)=(0.045,0.320)$ m. Write $x$ for additional compression and $\lambda$ for the shock motion ratio.

```math
\ell=\sqrt{(hp-a)^2+(b-hd)^2},\qquad x=\ell(0)-\ell,\qquad
\lambda=\frac{dx}{dd}=\frac{h(b-ad/p)}{\ell}
```

Let $m_s,m_u$ be the chassis and wheel masses. Each arm has mass $m_i$, centre distance $x_i$ along the arm, and pivot inertia $I_{i,Ozz}$. Define four quantities to collect the inertia terms.

```math
A=m_s+m_u+\sum_i m_i,\qquad B=m_u+\sum_i m_i x_i/L
```

```math
J=m_u L^2+\sum_i I_{i,Ozz},\qquad D=J/p^2
```

Here $A=68.98449$ kg, $B=9.42883$ kg, $J=0.835240$ kg·m² and $D(0)=9.28044$ kg. The scalar $B$ in the equations is an inertia coefficient. Point B is the physical outboard pin.

The spring rate is $k=70000$ N/m, damper coefficient $c=2050$ N·s/m, tire rate $k_t=180000$ N/m and $g=9.81$ m/s². With $\lambda_0=0.61119$, the spring preload $F_0=(A-B)g/\lambda_0=955.90$ N balances gravity. For road height $r$,

```math
F=F_0+kx+c\lambda\dot d,\qquad Q=k_t(r-s-d),\qquad N=Ag+Q .
```

### Newton–Euler derivation

Sum all vertical forces. Pin and shock forces cancel. The centre of arm $i$ rises by $s+x_i d/L$, giving $A\ddot s+B\ddot d=N-Ag$. For the second equation, take moments of each arm about its translating inboard pin. The pin acceleration contributes $m_i x_i\cos\theta\,\ddot s$. Project the upright translation along the arm tangent and multiply by $L$ so the outboard reactions cancel.

```math
J\ddot\theta+Bp\ddot s=p(N-Bg-F\lambda).
```

Since $\ddot\theta=\ddot d/p+d\dot d^2/p^3$, dividing by $p$ gives the second row below. The tests recompute the projected force and moment balances at each output time using centre-of-mass accelerations.

### Independent Lagrange derivation

The kinetic energy includes horizontal wheel motion and rotation of both arms. Express the tire energy about its loaded equilibrium, and include the linear preload and gravitational terms in the potential.

```math
T=\tfrac12 A\dot s^2+B\dot s\dot d+\tfrac12 D\dot d^2
```

```math
V=\tfrac12 k_t(s+d-r)^2+F_0 x+\tfrac12 kx^2-(A-B)gd,\qquad
\mathcal R=\tfrac12 c\lambda^2\dot d^2 .
```

Apply Lagrange’s equations to $T-V$ with dissipation $\mathcal R$. Differentiating $D$ gives $D'/2=Dd/p^2$, and differentiating $x$ gives $\lambda$. Both methods yield the same system.

```math
\begin{bmatrix} A&B\\ B&D\end{bmatrix}
\begin{bmatrix}\ddot s\\ \ddot d\end{bmatrix}
=
\begin{bmatrix}
 Q \\
 Q+(A-B)g-F\lambda-Dd\dot d^2/p^2
\end{bmatrix}.
```

The state is $y=(s,d,v,w)$, with $v=\dot s$, $w=\dot d$ and $\dot y=(v,w,\ddot s,\ddot d)$. The [solver](src/dynamics.py) solves this two-by-two system at each evaluation using the determinant $AD-B^2$.

## Experiments and response

- **Free release.** Lift the chassis 12 mm with the wheel at equilibrium. Start from $(s,d,v,w)=(0.012,-0.012,0,0)$. Repeat without damping to test conservation.
- **Road input.** Start at zero state. At speed $V_c$, the 1.80 m raised cosine lasts $\tau=1.80/V_c$. For $0\le t-0.20\le\tau$, use $r(t)=0.014\sin^2[\pi(t-0.20)/\tau]$ m. Elsewhere the road is flat.
- **Integration.** SciPy DOP853 uses a maximum internal step of 0.003 s and reports values every 0.0005 s. The complete inputs are in [params.yaml](data/params.yaml).

![Generalized coordinates and rates in the damped free and forced cases](figures/coordinates.png)

The free release begins with negative travel because the chassis is above the stationary wheel. In a bump trial the wheel rises first, so travel starts positive. Both coordinates settle close to zero after the road flattens.

![Chassis and relative travel phase portraits](figures/phase.png)

The free chassis trajectory spirals inward as the damper removes energy. Under road forcing, the trajectory first leaves the equilibrium point. The larger outer loops in the travel plot show the higher relative velocities during the short, fast inputs.

![Free and forced kinetic, potential and total energies, with the energy balance residual](figures/energy.png)

With the damper removed, the free system exchanges kinetic and potential energy while the total stays at 1.90647 J to a relative span of $1.43\times10^{-9}$. With damping, the free response decays. A moving road can add energy, so the forced check uses the balance below. At 12 m/s the largest absolute residual is 0.000101 J for 8.874 J of net road work.

```math
E(t)-E(0)+\int_0^t c\lambda^2\dot d^2\,dt-\int_0^t Q\dot r\,dt=0,\qquad E=T+V
```

## Linear model and validation

At equilibrium, $k_w=k\lambda_0^2+F_0\lambda'_0=26873.10$ N/m and $c_w=c\lambda_0^2=765.79$ N·s/m. Here $\lambda'_0=(\lambda_0^2-ha/L)/\ell(0)$. Evaluate the mass matrix at zero travel, with

```math
K=\begin{bmatrix}k_t&k_t\\ k_t&k_t+k_w\end{bmatrix},
\qquad C=\begin{bmatrix}0&0\\0&c_w\end{bmatrix}.
```

![Comparison of nonlinear and linear chassis motion and fixed-hub peak decay](figures/validation.png)

The 12 m/s chassis curves differ by at most **0.216 mm** because the arm rotation is small. Solving $K\phi=\omega_n^2 M_0\phi$ and timing undamped, single-mode releases both give **3.152 Hz** for body bounce and **23.802 Hz** for wheel hop. For a separate one-degree-of-freedom check, hold the hub fixed so $d=-s$.

| Fixed-hub check | Formula | From plotted peaks |
|---|---:|---:|
| Natural angular frequency | 21.2686 rad/s | 21.2684 rad/s |
| Damping ratio | 0.30304 | 0.30304 |

With $m_{\mathrm{eff}}=A-2B+D(0)$, use $\omega_n=\sqrt{k_w/m_{\mathrm{eff}}}$ and $\zeta=c_w/(2m_{\mathrm{eff}}\omega_n)$. The first three positive peaks are 10.000, 1.356 and 0.184 mm, 0.310 s apart. Thus $\delta=\ln(x_0/x_2)/2$, $\zeta=\delta/\sqrt{4\pi^2+\delta^2}$ and $\omega_n=2\pi/(T_d\sqrt{1-\zeta^2})$. The fixed-hub frequency belongs to the constrained check.

**Scope.** At the fastest reported speed, 20 m/s, the minimum tire load is 70 N. Higher-speed exploratory runs eventually predict negative load, outside this continuous-contact model. A next step would be a one-sided contact law and measured spring, damper and tire curves. The numerical checks establish consistency within the model. No track measurements were available.

## Reproduce the study

Clone this repository and open its root folder. Use Python 3.12, preferably in a clean virtual environment. Run the following commands.

~~~bash
python -m pip install -r requirements.txt
python src/simulate.py
python -m unittest discover -s tests -v
~~~

The simulation rebuilds every plot, the CAD rendering, the animation, the [numerical checks](figures/results.txt) and both CSV files. Use the optional flag `--no-animation` to skip only the GIF. Precomputed mass properties and the display mesh are included, so normal runs need no CAD software. The optional CAD and drawing rebuild is separate.

~~~bash
python -m pip install -r model/requirements-cad.txt
python model/build.py
python model/verify_step.py
python model/drawing.py
~~~

The drawing script projects the supplied geometry and uses dimensions for this design. Update those labels and the SOLIDWORKS macro if changing the geometry. The report and written interpretations describe the original inputs.

## Sources and AI use

- NYU Tandon, *Lecture Note*, Fall 2026, slides 109–114 and 116–128. Course requirements, inertia and validation methods, and the sample repository structure. The lecture file is omitted from this public project.
- Meriam and Kraige, *Engineering Mechanics: Dynamics*, Appendix B and Table D/4, as referenced on slide 110. Centroidal moments and parallel-axis check.
- [Cal Poly Pomona, Module 3, Two-degree-of-freedom quarter car](https://www.cpp.edu/faculty/fkhoshnoud/module-3-vehicle-dynamics-quarter-car-model-2dof.pdf). Background for separating body and wheel response.
- [SciPy integration](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html), [CadQuery](https://cadquery.readthedocs.io/en/latest/), and [SOLIDWORKS API examples](model/SolidWorks/README.md#api-references). Numerical integration, CAD construction and desktop import.
- [OpenAI ChatGPT with Codex, prompt record and contribution statement](report/AI.md). The student selected the suspension and speed comparison. AI proposed the detailed design values and assisted with geometry, mechanics, code, validation and writing.
