from __future__ import annotations
import argparse,json,sys
from pathlib import Path
import bpy
from mathutils import Vector,Matrix

DIRS=[]
for x in (-1,0,1):
    for y in (-1,0,1):
        for z in (-1,0,1):
            if x==0 and y==0 and z==0:continue
            DIRS.append((f"d{x:+d}{y:+d}{z:+d}",Vector((x,y,z)).normalized()))

def args():
    av=sys.argv;av=av[av.index('--')+1:] if '--' in av else []
    p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--out-dir',required=True);return p.parse_args(av)

def clear():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)

def import_join(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not objs:raise RuntimeError(f'no mesh {path}')
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    obj=bpy.context.view_layer.objects.active
    obj.parent=None
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    center=(lo+hi)*.5;span=max(hi.x-lo.x,hi.y-lo.y,hi.z-lo.z)
    if span<=1e-9:raise RuntimeError('degenerate bbox')
    T=Matrix.Translation(-center);S=Matrix.Scale(1.0/span,4)
    obj.matrix_world=S@T@obj.matrix_world
    return obj

def neutralize(obj):
    mat=bpy.data.materials.new('NeutralWhite');mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(.82,.82,.82,1)
    bsdf.inputs['Roughness'].default_value=.9
    bsdf.inputs['Metallic'].default_value=0
    obj.data.materials.clear();obj.data.materials.append(mat)

def look(obj,target=Vector((0,0,0))):
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()

def setup():
    sc=bpy.context.scene
    # Blender 5.2 exposes Eevee as BLENDER_EEVEE. Keep this explicit so the
    # preregistered renderer fails closed instead of silently switching engines.
    sc.render.engine='BLENDER_EEVEE'
    sc.render.resolution_x=224;sc.render.resolution_y=224;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8'
    sc.render.film_transparent=True
    cd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cd);sc.collection.objects.link(cam);sc.camera=cam;cd.type='ORTHO';cd.ortho_scale=1.35
    kd=bpy.data.lights.new('Key','AREA');kd.energy=700;kd.size=4;key=bpy.data.objects.new('Key',kd);sc.collection.objects.link(key)
    fd=bpy.data.lights.new('Fill','AREA');fd.energy=250;fd.size=5;fill=bpy.data.objects.new('Fill',fd);sc.collection.objects.link(fill)
    return cam,key,fill

def main():
    a=args();items=json.loads(Path(a.manifest).read_text(encoding='utf-8'));out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    for i,it in enumerate(items,1):
        clear();obj=import_join(Path(it['glb']));neutralize(obj);cam,key,fill=setup();od=out/it['review_id'];od.mkdir(parents=True,exist_ok=True)
        for did,d in DIRS:
            cam.location=d*3;look(cam)
            key.location=d*2+Vector((.2,-.15,.25));look(key)
            fill.location=-d*2+Vector((-.2,.1,.3));look(fill)
            bpy.context.scene.render.filepath=str(od/f'{did}.png')
            bpy.ops.render.render(write_still=True)
        print(f'[{i}/{len(items)}] {it["review_id"]} rendered 26 views',flush=True)
if __name__=='__main__':main()
