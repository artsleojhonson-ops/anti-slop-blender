---
name: anti-slop-blender
description: Production rules and tools for building, shading, rigging, lighting, animating and rendering 3D scenes in Blender 5.x with Python. Use for any Blender or bpy work, product renders, vehicles, props, characters, camera moves, turntables or rendered video, and whenever a render looks plastic, flat, floating or fake.
---

# Anti-Slop Blender

Work as a small studio, not as one script. Model, rig, shade, light and review are separate steps, and a reviewer that never sees the code decides whether the shot is finished.

## Before writing code

1. Read `rules/prompting.md` and turn the request into a shot brief. Fill gaps with stated assumptions; ask only when the answer changes the subject or the deliverable.
2. Copy `templates/shotlist.json` to `shots/shotlist.json` in the project and fill it in.
3. Find the Blender executable and confirm its version with `blender --version`. These rules target 5.x.

## Load only the rules you need

| Working on | Read |
| --- | --- |
| Turning a request into a brief, or writing a prompt | `rules/prompting.md` |
| Meshes, scale, bevels | `rules/modeling.md` |
| Materials | `rules/shading.md` |
| Pivots, grounding, wheels, joints, animation | `rules/rigging.md` |
| Lights, lenses, framing, colour | `rules/lighting-camera.md` |
| Any `bpy` code | `rules/blender-5x.md` |
| Previews, review, export | `rules/quality-gate.md` |

## Pipeline

Each stage has an exit gate. Do not start the next stage until the gate passes.

| Stage | Exit gate |
| --- | --- |
| 1. Brief | Shotlist has subject, real dimensions, lens, light mood, frame range and output size |
| 2. Build and rig | Metric scale, bevels on hard edges, moving parts on pivots, lowest point at `z = 0` |
| 3. Look-dev | Every visible material has roughness variation and plausible values |
| 4. Light and camera | Key, rim and environment each have a reason; subject inside safe margins |
| 5. Preview and review | `visual-critic` returns PASS: 8.5 or higher, zero blockers |
| 6. Export | Full frames rendered, video encoded, black-frame check clean |

## Hard rules

- Build geometry, materials and lighting from scripts in the project, or from scene files the user already has in it. If a subject is beyond what a script can model convincingly, say so and propose a tighter framing or a stylised version.
- Never judge your own render from the code. Look at the image, then send it to the critic.
- Never render the full sequence before the preview gate passes.
- Never hardcode a height to make something touch the floor. Measure it.
- Stop after five review rounds. Report the remaining problems instead of lowering the bar.

## Tools

`scripts/antislop.py` is a helper module for scene scripts:

```python
import sys
sys.path.insert(0, "<skill folder>/scripts")
import antislop as a

scene = a.reset_scene()
paint = a.car_paint("Paint", (0.35, 0.01, 0.015))
a.bevel(body, width=0.004)
a.ground(root)
a.roll_wheel(pivot, radius=0.33, distance=6.0, start=1, end=120)
a.render_previews("renders/previews", target=(0, 0, 0.5), radius=4.0)
```

`scripts/check_api_drift.mjs` rejects removed Blender calls. Run it on every scene script before Blender does:

```
node <skill folder>/scripts/check_api_drift.mjs scene.py
```

`scripts/export_video.mjs` encodes a frame folder to H.264 and checks for black frames:

```
node <skill folder>/scripts/export_video.mjs renders/frames renders/final/shot.mp4 --fps 24
```
