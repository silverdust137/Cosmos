# Cosmos

**CSE423 Computer Graphics — 3D interactive space dynamics and gravitational interactions simulator**

Cosmos is a small educational universe sandbox built with Python, PyOpenGL, GLU and GLUT. Create celestial bodies, edit their properties, run gravity experiments and observe simplified astronomical events.

## Install and run (Windows / PowerShell)

1. Install Python 3 and verify `python --version` (or `py --version`).
2. In the repository directory, create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install PyOpenGL
   ```
   If PowerShell blocks activation, use `.\.venv\Scripts\python.exe -m pip install PyOpenGL` and `.\.venv\Scripts\python.exe main.py` instead. GLUT/FreeGLUT and GLU native libraries must be available for the installed Python architecture. Use the same Python/GLUT environment in which the course template ran; PyOpenGL alone does not guarantee a GLUT runtime. No NumPy, SciPy, Pygame or additional Python libraries are required.
3. Run `python main.py`.
4. The app opens a 1200 x 800 window with a paused solar system. Click the window to give it keyboard focus. Press `Space` to run and `?` to hide/show the help panel.
5. To check syntax: `python -m py_compile main.py bodies.py physics.py events.py`.

The project contains exactly five tracked files. The `.venv` and `__pycache__` folders are local environment/build files; do not commit them. Use explicit `git add` filenames rather than `git add .`.

## File ownership plan

| File | Planned ownership | Responsibility |
|---|---|---|
| `main.py` | Shared; Shuwrid leads integration | GLUT setup, keyboard and mouse dispatch, time loop, display |
| `bodies.py` | Shuwrid | Scene state, creation, selection, editing, camera, rendering |
| `physics.py` | Bidipto | Gravity, orbital presets, forecasts and motion vectors |
| `events.py` | Nabila | Collisions, tidal phenomena, particles, supernovae, eclipse and HUD |
| `README.md` | Shared | Usage, design, limitations, feature and testing notes |

Ownership above is a proposed module split, not a record of authorship or completed individual contributions. Each member should review, extend, test and be able to explain their own module; record actual contributions honestly.

## Controls (normal mode)

| Key | Action |
|---|---|
| 1 / 2 / 3 | Create star / rocky planet / gas planet |
| 4 / 5 / 6 / 7 | Create moon / asteroid / black hole / comet |
| Tab | Cycle selected body (green point rings) |
| X | Delete selected body |
| R | Clear all bodies and reset reports, time and controls |
| M | Cycle editor modes: position, velocity, mass, radius, resistance, belt radius |
| W/S, D/A, E/Q | Increase/decrease X, Y, Z respectively in position/velocity modes; any pair adjusts the scalar in other modes |
| B | Generate up to 16 asteroids around a star at chosen belt radius |
| I | Set selected body as orbit center |
| O | Set selected body's approximate circular-orbit velocity around chosen center (or most massive other body) |
| Arrow keys | Orbit camera / change elevation |
| + or = / - | Zoom in / out |
| F or right-click | Toggle selected-body follow camera |
| Space | Pause/resume |
| N | Single simulation step when paused |
| , / . | Reduce/increase speed: 0.5x, 1x, 2x, 4x |
| G | Toggle gravity |
| [ / ] | Decrease/increase gravity constant |
| T | Toggle sampled orbital trails |
| V | Toggle green velocity indicators |
| H | Toggle red gravitational acceleration indicators |
| J | Toggle yellow gravitational force indicators (mass times acceleration) |
| K | Toggle purple short gravity-only trajectory forecast |
| L | Toggle reference grid and axes |
| U | Trigger supernova on eligible selected star (mass >= 500) |
| Y | Remove the Sun in a solar-system experiment |
| P | Open experiment menu; P or Escape closes it |
| ? | Toggle on-screen help |

Creation pauses the simulation; edits and belt generation require pause. Black hole radius is coupled to mass, not independently editable. Resistance is an illustrative disruption threshold. Select an object using Tab; the selected object and current edit mode appear on the HUD. The HUD uses fixed bitmap text, not a GUI toolkit. Keys have different meanings while the preset menu is open.

## Experiment menu (press P, then a key)

All presets reset the current scene, start paused and preserve the most recent report for each black-hole trial label. Space starts motion; R clears everything, including reports. Use camera controls to inspect the scene.

| Key | Experiment | What to do / observe |
|---|---|---|
| 1 | Solar system | Run multiple orbiting planets; change gravity or remove Sun. |
| 2 | Circular orbit | Run the approximately circular trajectory. |
| 3 | Elliptical orbit | Observe varying distance from central star. |
| 4 | Escape trajectory | Follow the faster planet as it leaves. |
| 5 | Binary stars | Observe two stars orbit their common center. |
| 6 | Planet and moon | Observe nested gravitational motion. |
| 7 | Three-body problem | Change one initial velocity while paused, compare trajectories. |
| 8 | Gravitational slingshot | Run until entry and exit speeds appear in the HUD. Target moves; frame is the fixed simulation frame. |
| 9 | Sun disappearance | Run a few seconds, then press Y. Planets retain their velocities; remaining mutual gravity still acts. |
| 0 | Eclipse alignment | Initially aligned star, moon and planet; see yellow alignment marker and HUD. Move the moon while paused to break alignment. |
| A | Star comparison | Run until the star disrupts; watch the black hole gain its mass after a short illustrative delay. |
| B | Planet comparison | Run until the rocky planet survives a flyby; compare reports with A. |
| C | Black hole survival | Edit position, velocity or resistance while paused; compare flyby, disruption or capture outcomes. |
| D | Low-speed collision | Run until bodies merge. |
| E | High-speed collision | Run until impact creates debris. |
| F | Black hole merger | Run until two black holes combine and flash. |
| G | Supernova | Press U; resume to watch particles expand. Edit star mass to 500–2499 first to get a neutron star; >=2500 produces a black hole. |
| H | Direct capture | Resume or single-step an asteroid already inside the capture boundary; mass increases once. |

For the signature comparison, A and B use the same initial position, velocity, black-hole mass, and test-object mass. Their radius and tidal resistance differ deliberately. Default A disrupts and default B survives a flyby. This is a controlled illustration, not realistic stellar mass or density. You can change initial conditions in mode C, or rerun A/B after editing parameters. The report displays minimum observed center distance, peak speed and outcome. An outcome of surviving the 15-unit observation interval does not prove a stable orbit.

## Feature mapping (57 original requirements + supplementary brief)

### Shuwrid — 19 original items

| IDs | Implementation | Main controls / functions |
|---|---|---|
| A01–A04 | Star, rocky/gas planet, moon/asteroid, black hole creation | 1–6; `createBody`, `addAtFreePosition` |
| A05–A08 | Selection, mass, radius, XYZ position | Tab, M, W/S A/D Q/E; `cycleSelected`, `editSelected` |
| A09–A10 | Delete, reset | X, R; `removeBody`, `resetScene` |
| A11–A13 | Fixed starfield, axial spin markers, tilted planetary rings | `drawStarfield`, `drawBody`, `drawRing` |
| A14–A16 | Orbit/elevation, zoom, follow | Arrows, +/-, F; `setupCamera`, `changeCamera` |
| A17–A19 | Comet tail, configurable asteroid belt, reference grid/axes | 7, B, M belt-radius mode, L |

### Bidipto — 19 original items + 2 supplementary capabilities

| IDs | Implementation | Main controls / functions |
|---|---|---|
| B01–B04 | Pairwise XYZ gravity, time integration, velocity editing, gravity toggle | `acceleration`, `integrate`, M, G |
| B05–B07 | Circular orbit helper, elliptical/escape experiment, binary stars | O; P 2/3/4/5 |
| B08–B10 | Planet/moon, solar system, three-body experiments | P 6/1/7 |
| B11–B13 | Pause/resume, speed, single step | Space, comma/period, N |
| B14–B16 | Trails, velocity, gravitational acceleration indicators | T, V, H |
| B17–B19 | Gravity strength, moving-body slingshot, bounded gravity-only prediction | [ / ], P 8, K |
| Extra B20 | Net gravitational force visualization | J (force = mass × acceleration) |
| Extra B21 | Disappearance of the Sun | P 9, Y |

### Nabila — 19 original items

| IDs | Implementation | Main controls / functions |
|---|---|---|
| C01–C03 | Collision detection, low-speed merger, high-speed impact with debris | `resolveEvents`, `merge`; P D/E |
| C04–C07 | Capture boundary, directional stretch, disruption, direct capture | `drawEffects`, `resolveEvents`, `disrupt`, `capture`; P A/B/C/H |
| C08–C10 | Black hole mass growth, rotating particle disk, merger | `addMass`, `drawEffects`, `merge`; P F/H |
| C11–C13 | Planet heating, supernova, compact remnant | `updateEnvironment`, `supernova`; P G/U |
| C14–C16 | Selected-body HUD, event counters/log, controlled black-hole comparison | `drawHud`, `message`, P A/B |
| C17–C19 | Adjustable survival trial, eclipse alignment, closest approach/peak speed/outcome report | P C/0/A/B, `updateTrial`, `saveReport` |

The 57 count follows the proposed feature grouping from the context file. Two supplementary capabilities are listed separately (59 mapped capabilities); this is not an official instructor-approved count or an assertion of equal contribution effort.

## How to edit and understand the code

- `bodies.py`: edit `presets` to change default mass, radius, color, resistance, spin, rings and tilt. `newState()` defines the common dictionary. `createBody()` is the only ID allocator; `removeBody()` cleans selection and trails. `drawBody()` uses translate, rotate and scale within a matrix stack. `drawRing()` and `drawStarfield()` use points. The camera uses an azimuth, elevation and distance.
- `physics.py`: `acceleration()` computes softened pairwise Newtonian acceleration from the current positions. Each pair contributes to both bodies. `integrate()` uses semi-implicit Euler: velocity first, then position. `loadPreset()` defines starting configurations; changing positions and velocities changes the trajectories without hardcoded orbit paths. `predict()` copies body dictionaries and computes a short gravity-only forecast, so it does not change the real scene. `drawMotion()` displays trails and vector indicators.
- `events.py`: `resolveEvents()` handles black hole mergers first, then capture/disruption, then ordinary collisions. `merge()` combines mass, approximate radius and momentum. `disrupt()` removes a body and creates massless visual debris plus a separate pending mass packet; that packet transfers mass once after 1.1 simulation time units. `supernova()` changes a star to a compact remnant and creates particles. `updateEnvironment()` computes color-based heating and tests eclipse alignment. `drawHud()` draws screen-space text and the preset menu.
- `main.py`: `step()` calls physics, events, particles and trail sampling. `idle()` caps elapsed wall time and splits it into steps no larger than 0.01 simulation time units. `keyboardListener()` defines controls and mode dispatch. `showScreen()` only renders, and `main()` creates the single GLUT window and registers callbacks.

## Math and limitations

The gravity model uses acceleration `G*m*delta/(r^2+4)^1.5` in normalized units. Softening avoids singularities. Acceleration does not depend on the accelerated body's mass; force equals mass times acceleration. Circular velocity uses `sqrt(G*M/r)` for a dominant central mass. Binary stars use equal masses with opposite velocities. The numerical method can drift or miss a sufficiently fast encounter; small steps reduce but do not eliminate this risk. Visual forecasts ignore collisions, capture and other events. A body leaving the viewport is not automatically destroyed; follow or zoom out to observe it.

Collision is sphere overlap; high relative speed (>42) creates visual debris but still combines mass into one survivor. Black-hole capture radius is a clamped, illustrative function of mass, not an actual Schwarzschild radius. Capture is center crossing, and tidal proxy is `2*G*M*R/r^3` compared with editable resistance. Disruption turns the body into massless particles and a pending mass transfer; this is a deliberate simplified rule, not realistic accretion physics. Supernova thresholds are demonstration choices; the remnant retains 35% of the star's mass, the rest is expelled visually. Heating is a clamped distance-dependent color effect, not a temperature calculation. Eclipse is geometric alignment, not realistic shadows or optics. No real general relativity, stellar evolution, lensing, textures, shaders, blending or lighting.

Rendering uses the functions demonstrated in the three supplied course templates. Only GL_POINTS, GL_LINES and GL_QUADS are used for immediate-mode geometry. There is no glEnable or Painter's Algorithm. The template requests a depth buffer but does not enable depth testing; some overlapping geometry can appear in the wrong order. Fixed draw order and sparse markers improve readability but cannot guarantee correct occlusion. Window size and HUD projection are fixed at 1200x800 to avoid adding unapproved reshape APIs; do not resize while testing. Particle count is capped at 650, active body count at 40, trails at 260 points per body. Forecast uses a short bounded integration. No advanced picking or GUI framework is required.

## Verification and manual acceptance

Syntax and source-level function whitelist checks were performed. The implementation was also exercised using headless Python logic tests with stub OpenGL modules; actual GLUT rendering and keyboard behavior still need a real machine test. Do not treat the mock test as a visual or performance guarantee.

Manually run these checks before submission:

1. Create all seven selectable body types; select, resize, change mass, move and edit velocity. Check that deletion and reset work in empty and full scenes. Test camera orbit, zoom, follow and right-click.
2. Run every preset; verify pause, single-step, speed, gravity toggle, force/acceleration/velocity/trail/prediction switches and gravity strength. Test asteroid belt and comet tail. Check that predictions do not move actual objects.
3. Test P A then P B, inspect the two reports. Test C with changed starting parameters. Test H capture, D/E collisions, F merger, and G/U with both eligible mass ranges. Check heating and P 0 eclipse alignment.
4. Test P 9 then Y after orbital motion begins. Test P 8 until entry/exit speeds appear. Verify there are no unbounded particle/trail lists or repeated mass additions.
5. Check actual visual output, HUD fit and frame rate on each team member's computer.
