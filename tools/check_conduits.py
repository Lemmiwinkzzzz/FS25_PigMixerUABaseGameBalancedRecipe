"""Sweep each routed tube through the exported machine, including its outside diameter."""

import json
import math
import sys
from pathlib import Path

import numpy as np

from check_model_surfaces import ROOT, X, Y, measure, unit


def sweep(model, route):
    points = np.array(route["metres"])
    radius = route["outside_mm"] / 2000
    external = " ".join(g for g in model.meshes if g != "electricalServices")
    starts = []
    angles = []
    lengths = []
    cross_sections = []
    radial_dirs = []
    for start, stop in zip(points, points[1:]):
        d = stop - start
        length = np.linalg.norm(d)
        axis = d / length
        u = unit(np.cross(axis, Y if abs(axis[1]) < 0.88 else X))
        v = np.cross(axis, u)
        theta = np.arange(8) * math.tau / 8 + 0.124
        radial = np.cos(theta)[:, None] * u + np.sin(theta)[:, None] * v
        # Along center and outside edges catches transverse plates. Radial
        # spokes catch a long tube grazing a parallel flange or bracket.
        for p in np.vstack([start, start + radius * 0.985 * radial]):
            starts.append(p + axis * 0.00002)
            angles.append(axis)
            lengths.append(length - 0.00004)
        for p in start + np.linspace(0.10, 0.90, max(2, math.ceil(length / 0.018)))[:, None] * d:
            starts.extend(np.broadcast_to(p, radial.shape))
            angles.extend(radial)
            lengths.extend(np.full(8, radius * 1.01))
        for f in (0.25, 0.50, 0.75):
            cross_sections.extend(np.broadcast_to(start + f * d, radial.shape))
            radial_dirs.extend(radial)
    starts = np.asarray(starts)
    angles = np.asarray(angles)
    depth = model.ray(external, starts, angles, front=False)
    contacts = np.flatnonzero(depth < np.asarray(lengths) - 0.00005)
    if len(contacts):
        i = contacts[0]
        raise AssertionError(
            f"{model.name}, {route['from']} to {route['to']} intersects equipment at {np.round(starts[i] + angles[i] * depth[i], 4)}"
        )
    # A stale reference polyline through empty space must not pass clearance.
    ds = model.ray("electricalServices", np.asarray(cross_sections), np.asarray(radial_dirs), front=False)
    ok = (ds > radius * 0.12) & (ds < radius * 1.6)
    if not np.all(ok):
        i = np.flatnonzero(~ok)[0]
        raise AssertionError(
            f"{model.name}, {route['from']} to {route['to']} has an unverified pipe section at {np.round(cross_sections[i], 4)}"
        )
    return len(depth), len(ds)


def main():
    pkg = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
    routes = json.loads((ROOT / "qa/conduit-routes.json").read_text())["runs"]
    for model in measure(pkg):
        current = [r for r in routes if model.name in r["visible_at"]]
        if not current:
            raise ValueError(f"No conduit reference data for {model.name}")
        checks = np.sum([sweep(model, route) for route in current], axis=0)
        print(
            f"{model.name}: {len(current)} conduit runs, {checks[0]} clearance rays, {checks[1]} conductor surface rays."
        )


if __name__ == "__main__":
    main()
