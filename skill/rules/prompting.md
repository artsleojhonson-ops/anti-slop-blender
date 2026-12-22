# Prompting rules

A weak prompt names a subject and a mood. A strong prompt describes something a crew could build, light and shoot. Rewrite every request into the second kind before opening Blender.

## The shot brief

Fill all eight fields. Mark anything the user did not specify as an assumption.

| Field | Write | Avoid |
| --- | --- | --- |
| 1. Subject | One object, named exactly, with its defining parts | "a cool car" |
| 2. Size | Real dimensions in metres | "big", "small" |
| 3. Materials | Each surface: base, finish, wear | "realistic textures" |
| 4. Setting | Ground, background, time of day, weather | "nice background" |
| 5. Light | Source, direction, softness, colour temperature | "cinematic lighting" |
| 6. Camera | Focal length, height, distance, aperture, framing | "epic angle" |
| 7. Motion | What moves, how far, over which frames, with what easing | "dynamic movement" |
| 8. Output | Resolution, frame rate, duration, still or video | "high quality" |

## Ten rules

1. **One subject per shot.** Split a second idea into a second shot.
2. **Use numbers where a number exists.** "85 mm, f/2.8, camera at 0.4 m" can be checked. "Close and dramatic" cannot.
3. **Describe causes, not effects.** Write "a soft light behind the subject, 40 degrees left", not "beautiful rim lighting".
4. **Give every surface two properties and one flaw.** "Brushed aluminium, fine radial grain, light scuffs near the bolt holes."
5. **Delete empty adjectives.** Stunning, epic, ultra-realistic, 8K, masterpiece, award-winning and cinematic carry no instructions. Replace each with the decision it was hiding.
6. **Say what must not happen.** List failures as constraints: no floating parts, no clipped highlights, no uniform roughness.
7. **Define done.** State which views to render and what must be true in them.
8. **Change one thing per revision.** Name the view, the fault and the fix. Keep everything else locked.
9. **Ask for stages, not a finished film.** Build, look-dev, light, review, export. Stop at the preview gate.
10. **Match ambition to method.** A scripted scene does hard-surface objects, products, architecture and abstract forms well. Frame or stylise anything it does badly, such as close-up faces.

## Template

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

## Weak to strong

**Weak**

```text
Make a cinematic ultra-realistic car wheel in the rain, 8K, epic lighting.
```

**Strong**

```text
SUBJECT:    One road-car wheel standing upright: tyre with circumferential grooves,
            five twin-spoke rim, drilled brake disc, painted caliper
SIZE:       0.66 m diameter, 0.23 m wide
MATERIALS:  Tyre: charcoal rubber, matte, slight sheen variation
            Rim: brushed aluminium, radial grain, uneven polish
            Caliper: red paint under clearcoat
SETTING:    Wet asphalt with shallow puddles, dark background, night after rain
LIGHT:      Key: large soft source, front left, 5000 K
            Rim: narrow strip, behind right, 3200 K. Fill: dim blue sky
CAMERA:     85 mm, f/4, height 0.35 m, three-quarter view, subject fills 70% of frame height
MOTION:     None
OUTPUT:     1600 x 1000, still
MUST NOT:   Tyre floating or sinking; rim reading as grey plastic; clipped highlights
DONE WHEN:  Contact is visible in the eye-level view, the grain reads in the close-up,
            and the puddle reflects the rim light
```

## Revision prompts

Use this shape for every round:

```text
VIEW:   closeup_material
FAULT:  The rim highlight is one smooth band, so it reads as plastic.
FIX:    Raise anisotropy and widen the roughness range on the rim only.
KEEP:   Camera, lights, tyre and ground unchanged.
```

"Make it more realistic" is not a revision. Name the fault first.

## Motion prompts

- Give distance and duration together: "rolls 2.0 m over 72 frames at 24 fps".
- Name one camera move per shot: push, orbit, track, crane or locked.
- State the easing at both ends.
- For a loop, require the last frame to lead into the first without repeating it.
