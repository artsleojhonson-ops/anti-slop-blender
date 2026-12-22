# Rigging and motion rules

- **One root.** Parent everything to an empty named `ROOT_<Asset>`. Move the asset only through it.
- **Pivots at true centres.** Each moving part gets a `PIVOT_<Part>` empty at its hinge or axle. Measure the centre from geometry.
- **Measured grounding.** Compute the world-space bounding box of evaluated meshes and move the root so the minimum is at `z = 0`. Run it after every transform or modifier change. Helper: `antislop.ground(root)`.
- **Wheels roll by distance.** Rotation in radians is `distance / radius`. Match the sign to the direction of travel. Helper: `antislop.roll_wheel(...)`.
- **Clamp joints.** Set rotation limits on every hinge and bone. Elbows, knees and doors do not bend both ways.
- **Drive motion from frames.** Time is `frame / fps`. Never read the system clock. For a loop, use `2 * pi * frame / total_frames`.
- **Ease with intent.** Objects with mass accelerate and settle. Use linear interpolation only for constant-speed motion, such as a turntable.
- **Weight shows.** Heavy things start slowly, overshoot little and load whatever they rest on.

## Exit check

At the first, middle and last frame: nothing floats, nothing sinks, no parts collide and no wheel slides.
