#!/usr/bin/env python3
"""Read the two boar body shapes into private NumPy arrays for UV projection."""

import argparse
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from i3d_shapes_models import parse_shape_entity
from i3d_shapes_reader import read_shapes_file
import numpy as np

from stage_visuals import PIG_TEXTURE_PACK, VANILLA_PACK, open_sources


BODY_SHAPES = (
    (PIG_TEXTURE_PACK, 'boar.i3d.shapes', 1, 'fs22-boar.npz'),
    (VANILLA_PACK, 'Pigs_M_GS03_type01.i3d.shapes', 3, 'fs25-boar.npz'),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('output', type=Path, help='New private output directory')
    args = parser.parse_args()
    with ExitStack() as stack:
        archives = open_sources(args.archives, stack)
        scratch = stack.enter_context(TemporaryDirectory())
        args.output.mkdir()
        for source, name, shape_id, output in BODY_SHAPES:
            archive = archives[source]
            member, = (member for member in archive.namelist() if member.endswith('/' + name))
            shapes = read_shapes_file(archive.extract(member, scratch))
            decoded = (parse_shape_entity(entity, shapes.header.version) for entity in shapes.entities)
            mesh, = (shape for shape in decoded if shape.id == shape_id)
            np.savez(args.output / output,
                     positions=np.array([(p.x, p.y, p.z) for p in mesh.positions]),
                     uv=np.array([(p.u, p.v) for p in mesh.uv_sets[0]]),
                     triangles=np.array([(t.p1 - 1, t.p2 - 1, t.p3 - 1) for t in mesh.triangles]))
            print(f'{source}: {mesh.vertex_count} vertices and {mesh.triangle_count} triangles')


if __name__ == '__main__':
    main()
