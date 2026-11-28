"""Generate an image-based orbit and a scrubbed camera route for WebGL-free browsers.

    blender -b -t 6 -P tools/render_farm_motion.py
"""

import argparse
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_farm_plates import ROOT, atlas, prepare_scene, render

ORBIT_VIEWS = 24
ROUTE_INTERVALS = 8


def orbit_pose(view, frame):
    x, y, z = view['offset']
    azimuth = atan2(x, z) + 2 * pi * frame / ORBIT_VIEWS
    radius = hypot(x, z)
    return dict(view, offset=[radius * sin(azimuth), y, radius * cos(azimuth)])


def route_pose(chapters, frame):
    chapter_index, part = divmod(frame, ROUTE_INTERVALS)
    left = chapters[chapter_index]
    right = chapters[chapter_index + 1]
    f = part / ROUTE_INTERVALS
    t = f * f * (3 - 2 * f)
    def mix(a, b):
        return a + (b - a) * t
    return {
        'target': [mix(a, b) for a, b in zip(left['target'], right['target'])],
        'offset': [mix(a, b) for a, b in zip(left['offset'], right['offset'])],
        'width': mix(left['width'], right['width']),
    }


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+', help='Frame names, for example farm-00 or step-03')
    opts = parser.parse_args(args)
    data = atlas()
    chapters = data['chapters']
    overview = next(spot for spot in data['spots'] if spot['id'] == 'overview')
    scene = prepare_scene()
    media = ROOT / 'public/media'
    for i in range(ORBIT_VIEWS):
        orbit_label = f'farm-{i:02d}'
        if opts.only is None or orbit_label in opts.only:
            render(scene, orbit_pose(overview, i), media / 'orbit' / (orbit_label + '.webp'), 836, 8, moving=True)
        # The station frames use the full-resolution chapter images in the app.
        step = i + 1
        if step < (len(chapters) - 1) * ROUTE_INTERVALS and step % ROUTE_INTERVALS:
            route_label = f'step-{step:02d}'
            if opts.only is None or route_label in opts.only:
                render(scene, route_pose(chapters, step), media / 'route' / (route_label + '.webp'), 836, 8, moving=True)


if __name__ == '__main__':
    main()
