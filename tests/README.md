# Checking the model

From the repository root, run the six checks with this command.

~~~bash
python -m unittest discover -s tests -v
~~~

The tests check the rim inertia and parallel-axis theorem, static equilibrium and road profile, fixed arm length, projected force and moment balances, the linearized equations and modal predictions, and energy balance at two output resolutions. They use the same [design inputs](../data/params.yaml) as the simulation.

The optional [STEP geometry check](../model/verify_step.py) requires the [CAD dependencies](../model/requirements-cad.txt).
