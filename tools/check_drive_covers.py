"""Test sight into the motor grilles on the shipped near and distant meshes."""

import math
import sys
from pathlib import Path

import numpy as np
from embreex import mesh_construction, rtcore_scene

from check_model_surfaces import ROOT, X, Y, Z, measure, unit


def motor_covers():
    for x in (-3.92, 0, 3.92):
        yield f"Mixer at {x:g}", "mixerBody", np.array([x, 1.776, 0.52]), Y, 0.144
    yield "Cross reclaim", "transfer", np.array([6.94, 6.37, 1.68]), X, 0.169
    yield "Elevator head", "elevator", np.array([-3.19, 5.98, 18.19]), X, 0.179
    intake_z = 1.135 + (4.60 - 2.52) * (0.84 - 1.135) / (4.86 - 2.52)
    yield "Straight takeaway", "takeAway", np.array([-5.27, 4.60, intake_z]), -X, 0.123
    low = np.array([2.24, 5.87, 1.47])
    high = np.array([2.24, 2.26, 3.62])
    incline = unit(high - low)
    yield "Inclined return", "reclaim", high + 0.91 * incline, incline, 0.117
    yield "Trailer gate", "loadoutGate", np.array([-13.23, 3.68, 5.18]), -X, 0.141


def front_depth(triangles, origin, direction):
    # Renderers cull backwards-facing triangles before depth testing. Doing the
    # same also resolves thin folded edges without stepping a ray through them.
    normal = unit(
        np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    )
    visible = normal @ direction < -0.00001
    faces = triangles[visible]
    if not len(faces):
        return np.full(len(origin), np.inf)
    normal = normal[visible]
    scene = rtcore_scene.EmbreeScene()
    _mesh = mesh_construction.TriangleMesh(
        scene,
        vertices=faces.reshape(-1, 3).astype("f"),
        indices=np.arange(3 * len(faces), dtype="i").reshape(-1, 3),
    )
    hits = scene.run(
        origin.astype("f"), np.broadcast_to(direction, origin.shape).astype("f")
    )
    found = hits >= 0
    depth = np.full(len(origin), np.inf)
    rows = hits[found]
    depth[found] = np.einsum(
        "ij,ij->i", faces[rows, 0] - origin[found], normal[rows]
    ) / (normal[rows] @ direction)
    return depth


def inspect_cover(model, group, centre, axis, radius):
    # The camera looks past the slats. Only front-facing surfaces in this
    # motor's fan chamber can block the background in the field screenshot.
    u = unit(np.cross(Y if abs(axis @ Y) < 0.9 else Z, axis))
    v = np.cross(axis, u)
    cut = []
    for row in np.linspace(-0.715, 0.715, 31):
        for col in np.linspace(-0.715, 0.715, 33):
            if math.hypot(row, col) <= 0.715:
                cut.append(centre + 0.054 * axis + radius * (row * u + col * v))
    aperture = np.array(cut)
    faces = model.meshes[group][0]
    reach = 1.07 * radius + 0.092
    faces = faces[
        (
            (faces.min(axis=1) <= centre + reach)
            & (faces.max(axis=1) >= centre - reach)
        ).all(axis=1)
    ]
    positions, directions, depths = [], [], []
    for tilt in (0, 27, 48, 66, 74):
        angle = math.radians(tilt)
        azimuths = [0] if tilt == 0 else np.arange(8) * math.tau / 8 + 0.073
        for azimuth in azimuths:
            view = axis * math.cos(angle) + (
                u * math.cos(azimuth) + v * math.sin(azimuth)
            ) * math.sin(angle)
            positions.append(aperture + 0.0007 * view)
            directions.append(np.broadcast_to(-view, aperture.shape))
            depths.append(front_depth(faces, positions[-1], -view))
    positions, directions = np.concatenate(positions), np.concatenate(directions)
    distance = np.concatenate(depths)
    finite = np.isfinite(distance)
    rel = positions + np.where(finite, distance, 0.0)[:, None] * directions - centre
    axial = rel @ axis
    radial = np.linalg.norm(rel - axial[:, None] * axis, axis=1)
    in_chamber = (
        finite & (axial >= -0.092) & (axial <= 0.058) & (radial <= 1.055 * radius)
    )
    # An open grille must expose the recessed mechanism as well as the slats.
    frontal = axial[: len(aperture)]
    near_guard = np.count_nonzero(in_chamber[: len(aperture)] & (frontal > 0.050))
    recessed = np.count_nonzero(in_chamber[: len(aperture)] & (frontal < 0.026))
    return len(distance), np.count_nonzero(~in_chamber), near_guard, recessed


def main():
    archive = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
    )
    failed = []
    for model in measure(archive):
        for name, group, centre, axis, radius in motor_covers():
            count, misses, guard, recess = inspect_cover(
                model, group, centre, axis, radius
            )
            print(
                f"{model.name} | {name} | {count} sightlines | {misses} escaped | {guard} grille | {recess} recessed"
            )
            if misses or min(guard, recess) < 30:
                failed.append((model.name, name))
    if failed:
        raise SystemExit(f"Motor cover inspection failed for {failed}")


if __name__ == "__main__":
    main()
