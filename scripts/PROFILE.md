# Profile animations

Copy the ZIP contents into the root of your existing MedapatiGowtham checkout, merging folders. Keep the existing scripts/crane_chart.py, SVGs and snake workflow. Commit the changes including .github/workflows/profile.yml.

## Editing

- profile.json controls your name, location, college, learning line, two intro phrases and four alternating question and answer pairs in chat.
- Keep the three keyboard groups at four, four and one entries. The keys use the PNGs in scripts/icons. For a new technology, add original-<lowercase name without periods>.png and change its entry. Use short names.
- scripts/animations.py contains render_header, render_chat and render_keyboard. The room and five floating icon choices are in that file. Change the animated content here or in profile.json because the README and GIFs regenerate.
- scripts/build_profile.py builds the README and passes GitHub counts to the animation renderer. GitHub Actions runs on edits to the configuration, scripts or workflow, on manual runs and on the existing six-hour schedule.
- For an offline test in a disposable checkout with Python 3.12, Pillow and DejaVu Sans and Mono installed, run python scripts/build_profile.py --demo. This overwrites the generated README and assets with sample data. Do not commit the demo output.
- If the workflow cannot push, check the Actions log and repository branch protections. The bundled GIFs work immediately without running the generator.

Technology icons adapted from https://github.com/devicons/devicon under the included scripts/icons/LICENSE. The DSA tree icon is custom.
