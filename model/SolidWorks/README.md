# Opening the corner in SOLIDWORKS

**Quick view.** Open [FSAE_Corner.step](../FSAE_Corner.step) as a STEP assembly. It contains the complete CAD geometry in its static pose, including the sprung mass block, pivots, arms, upright, tire, rim, rotor and coilover. The wheel axis is X and Y is up. A front view shows the suspension plane. Use the isometric view to see the wheel face.

**Native output on Windows.** The optional [BuildCorner.swb](BuildCorner.swb) macro targets desktop SOLIDWORKS. Its input solids were checked by reopening them in Open Cascade. The macro has not been run in SOLIDWORKS. Inspect the plain-text code before running it.

1. Extract the repository, keeping `BuildCorner.swb`, `manifest.csv` and the `solids` folder together in a writable directory. Close any prior copies of these parts. Use a standard part template with the front plane first, plus a default assembly template.
2. Use conventional STEP solid import for standalone files. If 3D Interconnect is enabled and you want no links to STEP files, temporarily disable that import option, then restore your preference afterwards.
3. Choose **Tools → Macro → Run** and select `BuildCorner.swb`. If your release requires a VBA project, use **Tools → Macro → New**, replace its module text with the SWB source, save it beside the manifest and run `main`.
4. The macro creates a timestamped subfolder. It extrudes the ballast as a native sketch feature and converts 71 individual STEP solids to named SLDPRT parts. It inserts them at their common origin in a fixed SLDASM. Keep the parts with the assembly. Use **Pack and Go** when transferring the native set.
5. Check 72 components, 300 mm lower pivot spacing, 170 mm between arms, and 456 mm tire diameter. Confirm that the ballast spans X = −245 to −45 mm, Y = −35 to 305 mm, Z = ±155 mm. If the macro stops, the complete STEP assembly is independent of it and can also be opened and saved manually.

The assembly shows one pose. Imported solids have no original feature histories, motion mates or density overrides. The simulation computes linkage motion separately. Use the assigned densities in [mass_properties.json](../mass_properties.json) for comparisons. The tire represents a light hollow tire via effective density. The shock is ideal and carries no inertia in the calculation.

## API references

- [Running a macro](https://help.solidworks.com/2020/english/SolidWorks/sldworks/c_recording_playing_macros.htm)
- [Import STEP file example](https://help.solidworks.com/2018/english/api/sldworksapi/import_step_file_example_vb.htm)
- [AddComponents and transforms](https://help.solidworks.com/2014/English/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.iassemblydoc~addcomponents.html)
- [SaveAs on ModelDocExtension](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IModelDocExtension~SaveAs.html)
