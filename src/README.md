# Simulation code

Run the following commands from the repository root with Python 3.12.

~~~bash
python -m pip install -r requirements.txt
python src/simulate.py
python -m unittest discover -s tests -v
~~~

[simulate.py](simulate.py) reads the [design inputs](../data/params.yaml) through [dynamics.py](dynamics.py), solves the free and forced cases and writes the numerical results. [plots.py](plots.py) generates the graphs and diagrams. [render.py](render.py) positions the CAD mesh, and [motion.py](motion.py) synchronizes those positions with the time histories.

Use the flag `--no-animation` for a faster run that skips the GIF.
