"""Blender background QA: inspect a trusted single model in a disposable scene and render views."""
import argparse,itertools,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
args=argparse.ArgumentParser()
args.add_argument('model',help='FBX/GLB/OBJ after manual intake; smoke for built-in QA primitive')
args.add_argument('output',type=Path)
args.add_argument('--size',type=int,default=720)
args.add_argument('--beauty-only',action='store_true')
args.add_argument('--orbit-frames',type=int,default=0,help='camera rotation only, not character animation')
args.add_argument('--samples',type=int,default=16)
a=args.parse_args(sys.argv[sys.argv.index('--')+1:])
if not 128<=a.size<=2048 or not 1<=a.samples<=128 or not 0<=a.orbit_frames<=300: args.error('size/samples out of range')
p=a.output.resolve(); p.mkdir(parents=True,exist_ok=True)
if any(p.iterdir()): args.error('output must be an empty directory')
bpy.ops.wm.read_factory_settings(use_empty=True)
if a.model=='smoke':
    bpy.ops.mesh.primitive_monkey_add()
    ob=bpy.context.object; ob.name='QA primitive — not a game asset'
    m=bpy.data.materials.new('QA swatch'); m.diffuse_color=(.25,.48,.16,1); ob.data.materials.append(m)
else:
    src=Path(a.model).resolve(strict=True)
    loaders={'.glb':bpy.ops.import_scene.gltf,'.gltf':bpy.ops.import_scene.gltf,'.fbx':bpy.ops.import_scene.fbx,'.obj':bpy.ops.wm.obj_import}
    loader=loaders.get(src.suffix.lower())
    if not loader: args.error('unsupported model; inspect .blend separately without auto-run')
    opts={'disable_bone_shape': True} if src.suffix.lower() in {'.glb','.gltf'} else {}
    if 'FINISHED' not in loader(filepath=str(src),**opts): raise RuntimeError('import cancelled')
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not objs: raise RuntimeError('no meshes')
boxes=[o.matrix_world@Vector(b) for o in objs for b in o.bound_box]
lo=Vector([min(v[i] for v in boxes) for i in range(3)])
hi=Vector([max(v[i] for v in boxes) for i in range(3)])
ctr=(lo+hi)/2
size=max(hi-lo)
if not math.isfinite(size) or size<1e-6: raise RuntimeError('invalid bounds')
def mesh(o):
    d=o.data; d.calc_loop_triangles()
    edges={tuple(sorted(e.vertices)):0 for e in d.edges}
    for face in d.polygons:
        for edge in face.edge_keys: edges[tuple(sorted(edge))]+=1
    return dict(name=o.name,verts=len(d.vertices),tris=len(d.loop_triangles),uv=[u.name for u in d.uv_layers],
        boundary_edges=sum(x==1 for x in edges.values()),nonmanifold_overlaps=sum(x>2 for x in edges.values()),loose_edges=sum(x==0 for x in edges.values()),
        degenerate_triangles=sum(t.area<1e-12 for t in d.loop_triangles),
        negative_transform=o.matrix_world.to_3x3().determinant()<0,materials=[s.name for s in o.material_slots])
rep=dict(source=Path(a.model).name,meshes=[mesh(o) for o in objs],dimensions=list(hi-lo),bounds_min=list(lo),bounds_max=list(hi),
         armatures=[dict(name=o.name,bones=len(o.data.bones)) for o in bpy.context.scene.objects if o.type=='ARMATURE'],
         actions=[b.name for b in bpy.data.actions],
         external_image_checks=[dict(name=i.name,exists=Path(bpy.path.abspath(i.filepath,library=i.library)).is_file() if i.filepath and not i.packed_file else None) for i in bpy.data.images if i.source=='FILE'])
(p/'model.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=a.samples; scene.cycles.use_denoising=False
scene.render.resolution_x=a.size; scene.render.resolution_y=a.size; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=True
scene.world=bpy.data.worlds.new('Backdrop'); scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
def aim(o,target): o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
for k,xyz,power,color in [('key',(2,-3,3),170,(1,.83,.68)),('fill',(-3,-1,1.3),80,(.65,.8,1)),('rim',(1,3,2),150,(.7,1,.85))]:
    d=bpy.data.lights.new(k,'AREA'); d.energy=power*size**2; d.shape='DISK'; d.size=max(.5,2*size); d.color=color
    o=bpy.data.objects.new(k,d); scene.collection.objects.link(o); o.location=ctr+Vector(xyz)*size; aim(o,ctr)
cam=bpy.data.objects.new('QA camera',bpy.data.cameras.new('QA camera')); scene.collection.objects.link(cam); scene.camera=cam
cam.data.type='ORTHO'; cam.data.clip_end=max(100,10*size); cam.data.ortho_scale=1.28*(hi-lo).length
views=[('01_front',(0,-3,0)),('02_side',(3,0,0)),('03_back',(0,3,0)),('04_threequarter',(2,-3,1)),('05_beauty',(1.7,-3,.65))]
if a.orbit_frames:
    q=p/'frames'; q.mkdir()
    for frame in range(a.orbit_frames):
        angle=2*math.pi*frame/a.orbit_frames
        cam.location=ctr+Vector((3*math.sin(angle),-3*math.cos(angle),.65))*size
        aim(cam,ctr); scene.render.filepath=str(q/f'{frame:04d}.png'); bpy.ops.render.render(write_still=True)
for name,xyz in ([] if a.orbit_frames else views[-1:] if a.model=='smoke' or a.beauty_only or a.orbit_frames else views):
    cam.location=ctr+Vector(xyz)*size; aim(cam,ctr); scene.render.filepath=str(p/(name+'.png')); bpy.ops.render.render(write_still=True)
print('ROKAS_PREVIEW_PASS',len(objs),sum(x['tris'] for x in rep['meshes']))
