# Quality gate

## Preview set

Render seven stills at 25% of final resolution to `renders/previews/`:

| File | Checks |
| --- | --- |
| `wide` | Composition, silhouette, setting |
| `eye_level` | Ground contact, scale |
| `orbit_45` | Form, hidden gaps |
| `closeup_material` | Surface response, bevels |
| `frame_start`, `frame_mid`, `frame_end` | Shot camera, motion, clipping |

For a still, the three frame views may be replaced by one render from the shot camera named `frame_mid`.

## Blind review

1. Send the critic the image paths and the brief. Do not send code, node settings or your own opinion.
2. It returns a score, blockers and fixes.
3. Fix blockers first, then the lowest-scoring area. Change one cause at a time.
4. Render again and repeat, up to five rounds.

Pass is 8.5 or higher with zero blockers. If subagents are unavailable, review the images yourself against the critic's checklist and tell the user the review was not independent.

## Automatic blockers

- Any part floating, sinking or intersecting
- Faceted curves or razor-sharp edges visible at final size
- Uniform plastic-looking material on a main surface
- Clipped highlights or crushed shadows on the subject
- Missing geometry, black frames or wrong framing
- Sliding wheels or feet

## Export

1. Get the user's approval of the previews before a long render, and give a time estimate measured from one full-size frame.
2. Render PNG frames to `renders/frames/`.
3. Encode with `scripts/export_video.mjs`: H.264, `yuv420p`, fast start, followed by a black-frame scan.
4. Watch the start, middle and end before reporting that the shot is finished.
