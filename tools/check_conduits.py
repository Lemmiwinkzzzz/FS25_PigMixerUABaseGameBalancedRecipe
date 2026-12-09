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


def boot_mounts(model, routes):
    # Trace the actual support path in three places: the front of the boot,
    # the rear face of the head crossmember and the fixed side of the conveyor.
    # Each sample is outside the pipe so the pipe alone cannot pass as a clip.
    up = np.array([0.0, 0.0, 1.0])
    ex, ey = -4.45, 5.28
    face_y = 4.804

    def height(y):
        return 1.135 - (y - 2.52) * 0.295 / 2.34

    web_z = height(4.60) - 0.240
    mounts = []
    for x, z, od in [
        (ex + 0.399, 0.515, 0.032),
        (ex + 0.399, 0.97, 0.032),
        (ex + 0.302, 0.96, 0.022),
    ]:
        mounts.append(("boot", [x, ey - 0.431, z], [x, face_y, z], up, od))
    for x in (ex + 0.17, ex - 0.234):
        mounts.append(("takeAway", [x, 4.715, web_z], [x, 4.746, web_z], X, 0.022))
    z = height(4.09) - 0.14
    mounts.append(
        (
            "takeAway",
            [ex - 0.25, 4.09, z],
            [ex - 0.335, 4.09, z],
            unit([0, 1, -0.295 / 2.34]),
            0.022,
        )
    )
    for group, seat, centre, along, od in mounts:
        seat, centre = np.array(seat), np.array(centre)
        outward = unit(centre - seat)
        across = unit(np.cross(along, outward))
        separation = np.linalg.norm(centre - seat)
        for side in (-1, 1):
            # Confirm the face carrying the stand-off, then the two bolt heads,
            # then the saddle crown. Distance gates exclude other nearby parts.
            root = seat + side * 0.026 * across
            carrier = model.ray(group, (root + 0.004 * outward)[None], -outward)[0]
            if abs(carrier - 0.004) > 0.0004:
                raise AssertionError(f"Missing {group} saddle seat at {root}")
            expected = separation - od / 2 - 0.0004 + 0.0018 + 0.004 - 0.00028
            head = model.ray(
                "electricalServices", (root + 0.12 * outward)[None], -outward
            )[0]
            if abs(0.12 - head - expected) > 0.001:
                raise AssertionError(f"Missing saddle fixing at {root}")
        crown = model.ray(
            "electricalServices", (centre + 0.055 * outward)[None], -outward
        )[0]
        if abs(0.055 - crown - (od / 2 + 0.002)) > 0.0005:
            raise AssertionError(f"Missing pipe saddle at {centre}")

    main = next(r for r in routes if r["from"] == "Elevator boot J in")
    end = np.array(main["metres"][-1])
    if np.linalg.norm(end - [-4.051, 4.804, 0.300]) > 0.001:
        raise AssertionError("Boot feeder does not terminate at its cast-in sleeve")
    for x in (-0.033, 0.033):
        probe = (end + x * X + 0.032 * up)[None]
        sleeve = model.ray("electricalServices", probe, -up)[0]
        foundation = model.ray("elevator", probe, -up, material=9)[0]
        if not (
            0.005 < foundation - sleeve < 0.015
            and abs(probe[0, 2] - foundation - 0.260) < 0.0005
        ):
            raise AssertionError(f"Missing sleeve flange or concrete at {probe[0]}")
    branch = np.array(
        next(r for r in routes if r["from"] == "Elevator boot J feeder")["metres"]
    )
    over_body = np.abs(branch[:, 0] - ex) < 0.25
    if not over_body.any() or np.any(
        branch[over_body, 2] > height(branch[over_body, 1]) - 0.20
    ):
        raise AssertionError(
            "Boot branch must cross beneath the removable conveyor lid"
        )


def main():
    pkg = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
    routes = json.loads((ROOT / "qa/conduit-routes.json").read_text())["runs"]
    for model in measure(pkg):
        current = [r for r in routes if model.name in r["visible_at"]]
        if not current:
            raise ValueError(f"No conduit reference data for {model.name}")
        if model.name == "LOD0":
            boot_mounts(model, current)
        checks = np.sum([sweep(model, route) for route in current], axis=0)
        print(
            f"{model.name}: {len(current)} conduit runs, {checks[0]} clearance rays, {checks[1]} conductor surface rays."
        )


if __name__ == "__main__":
    main()
