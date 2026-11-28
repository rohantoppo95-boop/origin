"""Render the studio image and 20-angle turntable. Run: blender -b -P tools/render_biochar.py"""
from math import tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'public' / 'media'
STUDIO = MEDIA / 'biochar.webp'
TURNTABLE = MEDIA / 'specimen'
TURNTABLE.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'public' / 'models' / 'biochar.glb'))
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .024
scene.render.threads_mode = 'FIXED'
scene.render.threads = 5
scene.render.film_transparent = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 832
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'WEBP'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.quality = 94
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
world = bpy.data.worlds.new('Studio')
scene.world = world
world.use_nodes = True
background = world.node_tree.nodes.get('Background')
background.inputs[0].default_value = (.25, .27, .285, 1)
background.inputs[1].default_value = .25


def aim(obj):
    obj.rotation_euler = (-obj.location).to_track_quat('-Z', 'Y').to_euler()


def strip(name, location, power, color, length, width):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy = power
    lamp.color = color
    lamp.shape = 'RECTANGLE'
    lamp.size = length
    lamp.size_y = width
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = location
    aim(obj)


strip('Raking silver key', (-2.9, -3.0, 3.25), 335, (.93, .96, 1), 3.2, 1.25)
strip('Cool edge', (1.15, 2.25, 3.2), 490, (.85, .92, 1), 2.9, 1.15)
strip('Warm fibre edge', (2.5, .2, .83), 122, (1, .74, .49), 2.0, .68)
strip('Open end bounce', (-3.1, -2.1, -.18), 74, (1, .88, .78), 2.4, 2.1)
data = bpy.data.cameras.new('Specimen')
camera = bpy.data.objects.new('Specimen', data)
scene.collection.objects.link(camera)
camera.location = (-3.55, -4.75, 1.75)
aim(camera)
data.type = 'ORTHO'
scene.camera = camera

# Center the real silhouette. The split fibres protrude farther on one side.
geometry = [o for o in scene.objects if o.type == 'MESH']
eye = camera.location.copy()
aspect = scene.render.resolution_x / scene.render.resolution_y

def frame(minimum_scale):
    axes = camera.rotation_euler.to_matrix().inverted()
    projected = [axes @ (obj.matrix_world @ vert.co) for obj in geometry for vert in obj.data.vertices]
    left, right = min(p.x for p in projected), max(p.x for p in projected)
    low, high = min(p.y for p in projected), max(p.y for p in projected)
    data.ortho_scale = max(minimum_scale, (right-left)/.865, (high-low)*aspect/.82)
    offset = Vector(((right+left)/2, (high+low)/2, 0))
    camera.location = eye + camera.rotation_euler.to_matrix() @ offset

frame(0)
studio_scale = data.ortho_scale
if '--turntable-only' not in sys.argv:
    scene.render.filepath = str(STUDIO)
    bpy.ops.render.render(write_still=True)

rig = bpy.data.objects.new('Turntable', None)
scene.collection.objects.link(rig)
for mesh in geometry:
    if mesh.parent is None:
        mesh.parent = rig
# A stable camera and grazing lights reveal new facets as the fragment rotates.
scene.render.resolution_x = 720
scene.render.resolution_y = 499
scene.cycles.samples = 40
scene.cycles.adaptive_threshold = .036
scene.render.image_settings.quality = 87
for step in range(20):
    rig.rotation_euler.z = tau * step / 20
    bpy.context.view_layer.update()
    frame(studio_scale)
    scene.render.filepath = str(TURNTABLE / f'spec-{step:02d}.webp')
    bpy.ops.render.render(write_still=True)
