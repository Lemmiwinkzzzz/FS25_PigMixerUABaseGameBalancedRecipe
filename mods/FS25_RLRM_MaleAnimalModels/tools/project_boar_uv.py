"""Project FS25 boar texture coordinates onto the matching FS22 mesh surface."""

import argparse
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def project(source, target, size):
    # The GS03 target is a smaller growth stage of the adult boar design.
    source_positions = source['positions'] / 1.216
    source_triangles = source['triangles']
    source_uv = source['uv']
    target_positions = target['positions']
    target_uv = target['uv']
    tree = BVHTree.FromPolygons(source_positions.tolist(), source_triangles.tolist(), all_triangles=True)
    locations = np.full((size, size, 2), np.nan, np.float32)
    separation = np.full((size, size), np.nan, np.float32)

    for indices in target['triangles']:
        face = target_uv[indices] * size - 0.5
        start = np.maximum(np.ceil(face.min(0)).astype(int), 0)
        stop = np.minimum(np.floor(face.max(0)).astype(int), size - 1)
        edges = (face[1:] - face[0]).T
        if np.any(stop < start) or abs(np.linalg.det(edges)) < 1e-7:
            continue
        x, y = np.meshgrid(np.arange(start[0], stop[0] + 1), np.arange(start[1], stop[1] + 1))
        coords = np.column_stack((x.ravel(), y.ravel()))
        weights = (coords - face[0]) @ np.linalg.inv(edges).T
        inside = np.all(weights >= -1e-6, axis=1) & (weights.sum(1) <= 1.000001)
        weights = np.column_stack((1 - weights.sum(1), weights))[inside]
        world = weights @ target_positions[indices]

        for (column, row), position in zip(coords[inside], world):
            nearest, _, polygon, distance = tree.find_nearest(Vector(position))
            if nearest is None or separation[row, column] < distance:
                continue
            vertices = source_triangles[polygon]
            a, b, c = source_positions[vertices]
            source_edges = np.array([b - a, c - a])
            point = np.array(nearest) - a
            w1, w2 = np.linalg.solve(source_edges @ source_edges.T, source_edges @ point)
            locations[row, column] = np.array([1 - w1 - w2, w1, w2]) @ source_uv[vertices]
            separation[row, column] = distance

    return locations, separation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fs22_mesh', type=Path, help='NPZ arrays positions, uv and zero-based triangles')
    parser.add_argument('fs25_mesh', type=Path, help='NPZ arrays positions, uv and zero-based triangles')
    parser.add_argument('output', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    with np.load(args.fs22_mesh) as source, np.load(args.fs25_mesh) as target:
        locations, separation = project(source, target, 1024)
    np.savez(args.output, projected=locations, separation=separation)
    p50, p95, p99 = np.nanpercentile(separation, [50, 95, 99])
    print(f'Projected {np.isfinite(separation).sum()} pixels, distances in meters '
          f'p50={p50:.6f}, p95={p95:.6f}, p99={p99:.6f}')


if __name__ == '__main__':
    main()
