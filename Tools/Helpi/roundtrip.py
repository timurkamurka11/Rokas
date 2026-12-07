"""One-way FBX -> GLB test on a copied input; exports only to a new scratch GLB."""
import json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
src,dst=map(Path,sys.argv[sys.argv.index('--')+1:])
if src.suffix.lower()!='.fbx' or dst.suffix.lower()!='.glb' or dst.exists():
    raise ValueError('need an FBX and an unused GLB path')
def measure():
    mes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not mes: raise RuntimeError('empty scene')
    bpy.context.view_layer.update()
    vec=[o.matrix_world@Vector(v) for o in mes for v in o.bound_box]
    for o in mes: o.data.calc_loop_triangles()
    return dict(meshes=len(mes),dims=[max(v[i] for v in vec)-min(v[i] for v in vec) for i in range(3)],
                bones=sorted(len(o.data.bones) for o in bpy.context.scene.objects if o.type=='ARMATURE'),
                actions=len(bpy.data.actions),triangles=sum(len(o.data.loop_triangles) for o in mes))
def require(result):
    if 'FINISHED' not in result: raise RuntimeError(str(result))
bpy.ops.wm.read_factory_settings(use_empty=True)
require(bpy.ops.import_scene.fbx(filepath=str(src.resolve(strict=True))))
before=measure()
require(bpy.ops.export_scene.gltf(filepath=str(dst.resolve()),export_format='GLB',export_animations=True))
bpy.ops.wm.read_factory_settings(use_empty=True)
require(bpy.ops.import_scene.gltf(filepath=str(dst.resolve(strict=True)),disable_bone_shape=True))
after=measure()
errors=[k for k in ('meshes','bones','triangles') if before[k]!=after[k]]
if any(not math.isclose(x,y,rel_tol=.02,abs_tol=.001) for x,y in zip(before['dims'],after['dims'])): errors.append('dims')
if before['actions'] and not after['actions']: errors.append('actions')
print('ROKAS_ROUNDTRIP',json.dumps(dict(before=before,after=after,errors=errors)))
if errors: raise RuntimeError(str(errors))
