# Anti-Slop Blender

A Claude Code skill for Blender 5.x scenes that hold up on a second look.

![The words ANTI SLOP in thick charcoal letters on a plain white background, with a brushed steel ring as the letter O, a red ball and a small black cube](assets/hero.png)

*Modelled, shaded, lit and rendered from one Python script: [`examples/hero.py`](examples/hero.py).*

## Why

AI-written Blender scenes tend to fail in the same six ways. This skill gives each one a rule and a check.

| Problem | What the skill does |
| --- | --- |
| Boxy geometry with razor-sharp edges | Real dimensions, separate parts, bevels on every hard edge |
| Everything looks like plastic | Varied roughness and tested starting values for paint, rubber, metal, glass, skin and wet ground |
| Flat light in an empty void | Key, rim and environment light, each with a stated reason |
| Objects that float or sink | Measures the lowest point of the model and moves it to the ground |
| The agent approves its own work | A separate reviewer sees only the images, never the code |
| Full renders of broken scenes | Seven quarter-size previews must pass before the final render |

## Install

Requires [Node.js](https://nodejs.org) 20 or later, Git, Claude Code and Blender 5.x. Video export also needs FFmpeg.

```bash
npm install -g github:artsleojhonson-ops/anti-slop-blender
anti-slop-blender
```

The first command downloads the installer. The second adds the skill and its reviewer to your Claude Code folder.

To do both in one step without a global install:

```bash
npx github:artsleojhonson-ops/anti-slop-blender
```

| Option | Effect |
| --- | --- |
| `--project` | Install into `./.claude` for the current project only |
| `--hook` | Block scripts that use removed Blender calls before they are saved |
| `--force` | Replace an existing installation, for example when updating |

To remove it, run `anti-slop-blender uninstall`. Add `--project` if you installed it that way.

## Use

Start a new Claude Code session and describe the shot, or call the skill by name:

```text
/anti-slop-blender A brass desk lamp on a walnut table, 0.45 m tall, evening window
light from the left, 85 mm lens, still image, 1600 x 1000
```

The skill writes a brief, builds the scene, renders previews, sends them to the reviewer and fixes what it finds. It stops for your approval before a long render.

## Prompting rules

Good prompts describe something a crew could build, light and shoot.

1. **One subject per shot.** Split a second idea into a second shot.
2. **Use numbers.** "85 mm, f/2.8, camera at 0.4 m" can be checked. "Close and dramatic" cannot.
3. **Describe causes, not effects.** Write "soft light behind the subject, 40 degrees left", not "beautiful rim lighting".
4. **Give every surface two properties and one flaw.** "Brushed aluminium, radial grain, light scuffs near the bolts."
5. **Delete empty adjectives.** Epic, stunning, 8K and ultra-realistic carry no instructions.
6. **Say what must not happen.** No floating parts, no clipped highlights, no uniform roughness.
7. **Define done.** Name the views and what must be true in each.
8. **Change one thing per revision.** Name the view, the fault and the fix. Keep the rest locked.
9. **Ask for stages.** Build, look-dev, light, review, export.
10. **Match ambition to method.** Scripts do products, vehicle parts and architecture well. Stylise or reframe what they do badly.

Copy this template:

```text
SUBJECT:    [object], [defining parts]
SIZE:       [length x width x height in metres]
MATERIALS:  [surface]: [base], [finish], [flaw]
SETTING:    [ground], [background], [time and weather]
LIGHT:      Key [source, direction, softness, kelvin]. Rim [same]. Fill [same].
CAMERA:     [focal length] mm, f/[aperture], height [m], distance [m], [framing]
MOTION:     [part] moves [amount] from frame [a] to [b], [easing]
OUTPUT:     [width x height], [fps], [seconds], [still or video]
MUST NOT:   [three failures to prevent]
DONE WHEN:  [checks visible in the preview images]
```

A worked example, revision prompts and motion prompts are in [`skill/rules/prompting.md`](skill/rules/prompting.md).

## How a shot moves through the skill

| Stage | Moves on when |
| --- | --- |
| 1. Brief | Subject, size, lens, light, frames and output are written down |
| 2. Build and rig | Scale is real, edges are bevelled, the model touches the ground |
| 3. Look-dev | Each material can be named from a close-up |
| 4. Light and camera | The subject reads first and stays inside the safe area |
| 5. Review | The reviewer scores it 8.5 or higher with no blockers, within five rounds |
| 6. Export | Frames are rendered, encoded and checked for black frames |

## What is inside

```text
bin/cli.mjs                   Installer
skill/SKILL.md                Entry point and pipeline
skill/rules/                  Prompting, modeling, shading, rigging, light and camera,
                              Blender 5.x API, quality gate
skill/agents/                 The image-only reviewer
skill/scripts/antislop.py     Materials, grounding, wheels, lights, cameras, previews
skill/scripts/*.mjs           Removed-API checker and video exporter
skill/templates/              Shot list
examples/hero.py              The scene shown above
```

## Render the example

From a copy of this repository:

```bash
blender -b --factory-startup --python-exit-code 1 -P examples/hero.py -- --out renders/hero.png
```

Add `--previews renders/previews` to render the seven review stills instead, or `--scale 50 --samples 32` for a quick draft.

## Limits

- The rules and API notes were checked on Blender 5.3. Older 4.x releases are not supported.
- The reviewer is an AI model. Look at the previews yourself before a long render.
- Scripts are a poor way to make photoreal faces and animals. The skill will say so and suggest another framing or style.

## License

[MIT](LICENSE)
