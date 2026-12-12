# Report and development record

- [Two-page project report](report.pdf) summarizes the speed comparison and the two-coordinate model.
- [Main README](../README.md) contains the complete derivation, mass properties and plots.
- [AI record](AI.md) documents the student selections, prompts, modeling assumptions and AI contributions.

## Original Git history

The project was developed locally and published through the GitHub browser interface. The publication commits are separate from the eight original development commits. The [Git bundle](development.bundle) preserves the original code, CAD, figures, authors and commit history through revision 4e253ae.

To inspect the original history from the repository root, run these commands.

~~~bash
git bundle verify report/development.bundle
git clone report/development.bundle ../corner-development
git -C ../corner-development log --oneline --reverse
~~~

The bundle is optional. The simulation runs directly from the main project folder.
