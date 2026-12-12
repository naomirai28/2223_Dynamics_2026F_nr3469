"""Optional slow check of the solid geometry, independent of the CAD builder."""
from pathlib import Path
import itertools
import cadquery as cq

assembly = cq.importers.importStep(str(Path(__file__).with_name('FSAE_Corner.step'))).val()
solids = assembly.Solids()
assert len(solids) == 72 and assembly.isValid(), "Invalid or incomplete STEP"
bounds = [solid.BoundingBox() for solid in solids]
for i,j in itertools.combinations(range(len(solids)),2):
    a,b=bounds[i],bounds[j]
    if all(min(getattr(a,k+'max'),getattr(b,k+'max')) >
           max(getattr(a,k+'min'),getattr(b,k+'min'))+1e-4 for k in 'xyz'):
        volume = solids[i].intersect(solids[j]).Volume()
        assert volume < 0.1, (i,j,volume)
print("72 valid solids. No static pairwise intersection above 0.1 mm^3.")
