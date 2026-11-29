"""Project the adult boar's FS25 UV samples onto the FS22 reference body surface."""

from pathlib import Path
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
import numpy as np


def project(source, target, size=1024):
    reference = source['positions']
    positions = target['positions']
    # The FS25 mesh is an earlier growth stage of the donor boar reference.
    reference = reference * (np.ptp(positions[:, 2]) / np.ptp(reference[:, 2]))
    triangles = source['triangles']
    surface = BVHTree.FromPolygons(reference.tolist(), triangles.tolist(), all_triangles=True)
    points = [Vector(v) for v in reference]
    texture = [Vector((u, v, 0)) for u, v in source['uv']]
    uv = np.full((size, size, 2), np.nan, np.float32)
    errors = np.full((size, size), np.inf, np.float32)

    for face in target['triangles']:
        coords = target['uv'][face] * size - 0.5
        origin = coords[0]
        edges = (coords[1:] - origin).T
        if abs(np.linalg.det(edges)) < 1e-7:
            continue
        lo = np.maximum(np.ceil(coords.min(0)).astype(int), 0)
        hi = np.minimum(np.floor(coords.max(0)).astype(int), size - 1)
        if np.any(hi < lo):
            continue
        grid = np.stack(np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)), axis=-1)
        weights = (grid - origin) @ np.linalg.inv(edges).T
        inside = (weights >= -1e-6).all(axis=-1) & (weights.sum(axis=-1) <= 1 + 1e-6)
        a, b, c = positions[face]
        hits = a + weights[inside] @ np.array([b - a, c - a])
        for (x, y), hit in zip(grid[inside], hits, strict=True):
            point, _, index, distance = surface.find_nearest(Vector(hit))
            if distance >= errors[y, x]:
                continue
            i, j, k = triangles[index]
            sample = barycentric_transform(point, points[i], points[j], points[k], texture[i], texture[j], texture[k])
            uv[y, x] = (sample.x, sample.y)
            errors[y, x] = distance
    valid = np.isfinite(errors)
    if valid.mean() < 0.5 or np.quantile(errors[valid], 0.95) > 0.015:
        raise ValueError('The adult boar surfaces do not align reliably')
    median, p95 = np.quantile(errors[valid], [0.5, 0.95]) * 1000
    print(f'{valid.sum():,} adult boar UV samples, median separation {median:.2f} mm, 95th percentile {p95:.2f} mm')
    # Images use a top-left origin. I3D UVs use a bottom-left origin.
    return uv[::-1], valid[::-1]


def main():
    source, target, output = map(Path, sys.argv[sys.argv.index('--') + 1:])
    with np.load(source) as ref, np.load(target) as donor:
        uv, valid = project(ref, donor)
    np.savez(output, uv=uv, valid=valid)


if __name__ == '__main__':
    main()
