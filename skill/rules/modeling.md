# Modeling rules

- **Metres only.** Set real dimensions first. Depth of field, light falloff and bevel size all depend on them. Typical lengths: sedan 4.5 m, motorcycle 2.1 m, adult 1.75 m tall.
- **Build from named parts.** One function per component, one object per physical part. No single script that emits the entire subject.
- **Bevel every hard edge.** Width 0.002 to 0.01 m for furniture and vehicle scale, about 0.5% to 1% of the part's smallest dimension for small objects. At least two segments. A zero-radius edge catches no light and looks computer-made.
- **Smooth by angle.** Use `shade_auto_smooth` or per-face smoothing. Faceted cylinders are a blocker.
- **Enough segments for the lens.** A circle that fills the frame needs 128 or more. Silhouettes must not show corners.
- **Break perfect repetition.** Vary rotation, offset or wear on repeated parts by small seeded amounts. Keep machined parts exact.
- **Show construction.** Seams, gaps, fasteners and thickness tell the viewer how an object is made. Panels have an edge; shells are not paper-thin.
- **Apply scale.** Object scale is `(1, 1, 1)` before bevels, rigging or keyframes.
- **Seed all randomness.** The same script must produce the same scene.

## Exit check

- Dimensions match the shotlist within 2%.
- No unintended intersections, stray geometry or flipped normals.
- The silhouette is recognisable in a plain grey render.
