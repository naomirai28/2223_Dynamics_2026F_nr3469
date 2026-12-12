# Inputs and outputs

- [params.yaml](params.yaml) sets geometry, rates, initial conditions, bump size and speed cases in SI units. The [mass export](../model/mass_properties.json) supplies the inertial properties.
- [reference.csv](reference.csv) contains the 12 m/s case. P and B are the inner and outer points of the lower arm. Each row includes their position, velocity and acceleration, the arm angle, tire load, and energy terms.
- [speed_sweep.csv](speed_sweep.csv) contains one row per speed. Positive travel means compression. The signed extension column records the most negative value. Distances in the peak columns are in millimetres.

The simulation rewrites both CSV files. Keep the original inputs for comparison if testing a new case.
