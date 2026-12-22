# Shading rules

## Every material

- **No uniform roughness.** Drive Roughness from procedural noise mapped into a narrow plausible range, such as 0.15 to 0.45. A single value makes metal, rubber and paint all look like the same plastic.
- **Two scales of variation.** Combine a broad pattern (handling, dust, wear) with a fine one (grain, pores).
- **No pure black or pure white.** Keep base colour between `#121316` and `#EBEBEB`.
- **Metallic is 0 or 1.** Blend only where a mask separates two real materials.
- **Convert colours.** Blender sockets take linear values. Convert hex from sRGB first; `antislop.srgb("#121316")` does this.
- **Bump is subtle.** If you notice the bump before the object, halve it.
- **Texture scale follows real size.** Use object coordinates so grain does not stretch.

## Starting values

| Material | Settings |
| --- | --- |
| Car paint | Metallic flake base, Coat Weight 1.0, Coat Roughness 0.03 to 0.06, Coat IOR 1.5 |
| Rubber | Base `#121316` or lighter, Roughness 0.72 to 0.85 with fine noise |
| Brushed metal | Metallic 1.0, Anisotropic 0.6 to 0.9, tangent along the machining direction, Roughness 0.18 to 0.40 |
| Glass | Transmission 1.0, IOR 1.52, Roughness 0.0 to 0.03, real wall thickness |
| Lamp behind glass | Emission Strength 15 to 40, paired with a real light that hits the scene |
| Skin | Subsurface Weight 0.15 to 0.30 with a warm radius, Roughness 0.35 on nose and forehead, 0.55 on cheeks |
| Eyes | Separate cornea layer, Roughness 0.02, with a visible catchlight |
| Wet asphalt | Dark aggregate at Roughness 0.75, puddle mask blending down to 0.05, bump removed inside puddles |

## Exit check

Render a close-up. Name each material from the image alone. If two different materials could be confused, look-dev is not finished.
