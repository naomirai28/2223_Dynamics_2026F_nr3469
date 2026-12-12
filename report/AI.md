# AI use and design choices

The course permits AI with disclosure. This is a record of the inputs and outputs used for this project.

## Student input

The first message supplied the assignment, the course lecture PDF and the direction to review the sample projects starting at slide 108. The assignment asked for CAD, points and frames, dynamics, a motion simulation, code and a GitHub report. These are the relevant subsequent instructions, with the identifier omitted.

> I have no solidworks model, i need you to make that model for me  
> Do the suspension system

When asked which question the project should emphasize, the student selected the following option.

> How does car speed change the response to the same bump?

The suspension project and speed question were selected by the student from alternatives that ChatGPT suggested. The student also supplied the repository identifier and selected public visibility.

## AI contribution

OpenAI ChatGPT with Codex used the supplied lecture slides to identify the expected analysis and repository layout. It proposed the parallel equal-length arms, heave-only chassis, inclined coilover, effective tire, test dimensions, densities, rates, speed range and initial conditions. These are illustrative modeling choices. There are no measurements or proprietary vehicle data from a racing team.

The assistant wrote the CadQuery and drawing generators, the optional desktop SOLIDWORKS macro, the equations and both derivations, Python integration and rendering code, tests, figures, report and documentation. It used official SOLIDWORKS API examples for the macro and consulted published quarter-car equations as background. It generated the plots and motion by solving the model numerically. No AI image was used as CAD evidence.

## Checks and limits

An initial static interference check identified overlap at two outboard eyes. Adding clearance flats removed the detected intersections. The STEP assembly and individual imports were reopened with Open Cascade. The desktop SOLIDWORKS macro has not been run in a licensed installation. Tests compare the two formulations, the arm constraint, the equilibrium, the inertia calculations, linearization, energy balance and time sampling. They test internal consistency. They cannot establish how an actual car would perform.

The solver rejects runs with predicted loss of contact or coil unloading. A wider exploratory speed range produced negative normal force in the bilateral tire model. The reported sweep therefore ends at 20 m/s, with positive load at every sample. The project makes no claims about driving safety or an optimum speed.
