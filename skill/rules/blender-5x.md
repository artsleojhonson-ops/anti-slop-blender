# Blender 5.x API rules

Checked against Blender 5.3. When unsure, inspect `bl_rna` in the installed version instead of guessing.

| Removed or wrong | Use |
| --- | --- |
| `BLENDER_EEVEE_NEXT` | `BLENDER_EEVEE` |
| `scene.node_tree` | `scene.compositing_node_group = bpy.data.node_groups.new(name, "CompositorNodeTree")` |
| `CompositorNodeComposite` | `NodeGroupOutput` with an Image output socket on the group interface |
| `CompositorNodeMixRGB` | `ShaderNodeMix` |
| `ShaderNodeTexMusgrave` | `ShaderNodeTexNoise` with `noise_type` set |
| `ShaderNodeMixRGB` | `ShaderNodeMix` with `data_type = "RGBA"` |
| `mesh.use_auto_smooth` | `bpy.ops.object.shade_auto_smooth()` |
| `action.fcurves` | `action.layers[0].strips[0].channelbags[0].fcurves` |
| `file_format = "FFMPEG"` on its own | Set `image_settings.media_type = "VIDEO"` first |
| Principled `Subsurface`, `Clearcoat`, `Transmission`, `Specular` | `Subsurface Weight`, `Coat Weight`, `Transmission Weight`, `Specular IOR Level` |

## Practice

- Start with `bpy.ops.wm.read_factory_settings(use_empty=True)`, but only in a background process. Never run it in a session where the user has a file open.
- Run headless: `blender -b --factory-startup --python-exit-code 1 -P scene.py -- --your-flags`. Custom flags go after `--`. Without `--python-exit-code`, a failed script still exits with 0.
- Compositing uses `scene.compositing_node_group` in 5.x. Blender 5.3 prints a warning that this name is due to change in 6.0; it is safe to ignore on 5.x.
- Prefer `bpy.data` over `bpy.ops`; operators depend on context.
- Call `bpy.context.view_layer.update()` before reading `matrix_world`.
- Read modified geometry through `evaluated_get(depsgraph)`.
- `ShaderNodeMix` has several sockets with the same name. For colour, use inputs 6 and 7 and output 2.
- Fix the Cycles seed, and enable denoising with `OPENIMAGEDENOISE`.
- Render video as a PNG sequence, then encode. A crash then costs one frame, not the whole shot.
