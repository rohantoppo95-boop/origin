"""Render the Origin Carbon field atlas from its production glTF models.

    blender -b -t 6 -P tools/render_farm_plates.py
    blender -b -t 6 -P tools/render_farm_plates.py -- --only chapter-field spot-kiln
"""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASPECT = 1.52


def blender_vector(coordinates):
    """glTF and Three.js use Y up; Blender uses Z up."""
    x, y, z = coordinates
    return Vector((x, -z, y))


def face(subject, target):
    subject.rotation_euler = (Vector(target) - subject.location).to_track_quat('-Z', 'Y').to_euler()


def softbox(name, position, power, diameter, color):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'DISK'
    data.size = diameter
    data.energy = power
    data.color = color
    light = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(light)
    light.location = position
    face(light, (0, 0, 0))


def prepare_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .045
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 3
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.use_denoising = False
    scene.render.use_persistent_data = True
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .12
    world = bpy.data.worlds.new('Studio skylight')
    world.use_nodes = True
    scene.world = world
    background = world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (.78, .84, .98, 1)
    background.inputs['Strength'].default_value = .64

    for name in ('land.glb', 'farm-life.glb'):
        bpy.ops.import_scene.gltf(filepath=str(ROOT / 'public/models' / name))
    softbox('Low warm key', (-13, -18, 24), 6000, 11, (1, .89, .71))
    softbox('Sunlit edge', (7, 12, 18), 4200, 10, (1, .93, .76))
    softbox('Cool frontal bounce', (16, -9, 10), 1000, 14, (.79, .89, 1))
    bpy.ops.mesh.primitive_plane_add(size=220, location=(0, 0, -2.18))
    floor = bpy.context.object
    floor.name = 'Invisible shadow receiver'
    paper = bpy.data.materials.new('Studio paper')
    paper.use_nodes = True
    paper.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.76, .73, .66, 1)
    paper.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .91
    floor.data.materials.append(paper)

    camera_data = bpy.data.cameras.new('Atlas orthographic')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = 300
    camera_data.sensor_fit = 'HORIZONTAL'
    camera = bpy.data.objects.new('Atlas camera', camera_data)
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    return scene


def atlas():
    return json.loads((ROOT / 'public/atlas.json').read_text())


def ordered_plates(data):
    plates = {'chapter-' + item['id']: item for item in data['chapters']}
    plates.update({'spot-' + item['id']: item for item in data['spots'] if item['id'] != 'overview'})
    priority = ['chapter-field', 'spot-paddy', 'spot-maize', 'spot-vegetables', 'spot-tea']
    return [(key, plates[key]) for key in dict.fromkeys([*priority, *plates])]


def denoise_motion_frame(image):
    """A small edge-aware spatial filter reduces shimmer at the sequence sample budget."""
    image = image.convert('RGBA')
    pixels = np.asarray(image, dtype=np.float32)
    padded = np.pad(pixels, ((1, 1), (1, 1), (0, 0)), mode='edge')
    center = pixels[..., :3]
    weighted = center * 2
    total_weight = np.full(center.shape[:2], 2, dtype=np.float32)
    h, w = total_weight.shape
    for y, x in ((0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)):
        nearby = padded[y:y+h, x:x+w]
        color_distance = ((nearby[..., :3] - center) ** 2).mean(axis=2)
        alpha_distance = (nearby[..., 3] - pixels[..., 3]) ** 2
        spatial_weight = .58 if y != 1 and x != 1 else .86
        weight = spatial_weight * np.exp(-(color_distance + alpha_distance) / 338)
        weighted += nearby[..., :3] * weight[..., None]
        total_weight += weight
    pixels[..., :3] = weighted / total_weight[..., None]
    return Image.fromarray(np.round(pixels).clip(0, 255).astype('uint8'))


def feather_shadow(mask):
    """Let the studio shadow disappear smoothly before the picture boundary."""
    values = np.asarray(mask, dtype=np.float32)
    h, w = values.shape
    y, x = np.ogrid[:h, :w]
    side = np.minimum(x, w - 1 - x) / max(1, w * .045)
    vertical = np.minimum(y, h - 1 - y) / max(1, h * .045)
    t = np.minimum(side, vertical).clip(0, 1)
    return Image.fromarray(np.round(values * t * t * (3 - 2*t)).astype('uint8'))


def render(scene, pose, destination, width, samples, moving=False):
    destination.parent.mkdir(parents=True, exist_ok=True)
    height = round(width / ASPECT)
    target = blender_vector(pose['target'])
    camera = scene.camera
    camera.location = target + blender_vector(pose['offset'])
    face(camera, target)
    camera.data.ortho_scale = pose['width']

    floor = bpy.data.objects['Invisible shadow receiver']
    subjects = [obj for obj in scene.objects if obj.type == 'MESH' and obj != floor]
    with tempfile.TemporaryDirectory(prefix='origin-farm-plate-') as scratch:
        # The studio shadow has no fine structure. Render it separately and blur
        # the visibility sample mask without sacrificing any leaf or soil detail.
        for obj in subjects:
            obj.visible_camera = False
        floor.is_shadow_catcher = True
        floor.visible_camera = True
        scene.render.resolution_x = max(280, round(width * .39))
        scene.render.resolution_y = round(scene.render.resolution_x / ASPECT)
        scene.cycles.samples = 7 if moving else 22
        scene.render.filepath = str(Path(scratch) / 'shadow.png')
        bpy.ops.render.render(write_still=True)
        with Image.open(scene.render.filepath) as pixels:
            opacity = pixels.convert('RGBA').getchannel('A').filter(ImageFilter.GaussianBlur(2.15))
            opacity = opacity.point(lambda a: max(0, min(165, (a - 12) * .75)))
            opacity = feather_shadow(opacity).resize((width, height), Image.Resampling.BICUBIC)
        plate = Image.new('RGBA', (width, height), (39, 39, 25))
        plate.putalpha(opacity)

        for obj in subjects:
            obj.visible_camera = True
        floor.visible_camera = False
        floor.is_shadow_catcher = False
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.cycles.samples = samples
        scene.render.filepath = str(Path(scratch) / 'farm.png')
        bpy.ops.render.render(write_still=True)
        with Image.open(scene.render.filepath) as pixels:
            beauty = denoise_motion_frame(pixels) if moving else pixels.convert('RGBA')
            plate.alpha_composite(beauty)
        temporary = destination.with_suffix('.webp.part')
        plate.save(temporary, 'WEBP', quality=76 if moving else 91, alpha_quality=84 if moving else 96, method=5)
        os.replace(temporary, destination)
        print('Finished', destination, flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+')
    opts = parser.parse_args(args)
    scene = prepare_scene()
    for label, pose in ordered_plates(atlas()):
        if opts.only is None or label in opts.only:
            hero = label == 'chapter-field'
            render(scene, pose, ROOT / 'public/media' / (label + '.webp'),
                   width=1292 if hero else 988, samples=44 if hero else 32)


if __name__ == '__main__':
    main()
