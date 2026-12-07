"""Check both ladder transfers, the roof manway and the elevator head on the packaged model."""

from itertools import pairwise

import numpy as np
from check_model_surfaces import X, Y, Z, measure
from check_station import ZIP, all_solids, contains, solids


def walk(path, foot_z):
    """Sweep a 600 mm shoulder envelope from the ladder into the standing area."""
    counts = 0
    bodies = np.array([b[0] for b in all_solids])
    low = np.array([b[1] for b in all_solids])
    high = np.array([b[2] for b in all_solids])
    section = []
    for height, radius in (
        (0.11, 0.13),
        (0.36, 0.20),
        (0.85, 0.26),
        (1.38, 0.30),
        (1.76, 0.15),
    ):
        for phi in np.arange(16) * np.pi / 8:
            section.append([radius * np.cos(phi), radius * np.sin(phi), height])
        section.append([0, 0, height])
    for a, b in pairwise(path):
        for xy in np.linspace(
            a, b, int(np.ceil(np.linalg.norm(np.subtract(b, a)) / 0.035)) + 1
        ):
            pts = np.array([*xy, foot_z]) + section
            native = np.c_[pts[:, [1, 2, 0]], np.ones(len(pts))]
            local = np.einsum("bij,pj->bpi", bodies[:, :3], native)
            hit = (
                (local >= low[:, None] - 0.0001) & (local <= high[:, None] + 0.0001)
            ).all(2)
            if hit.any():
                body, probe = np.argwhere(hit)[0]
                key = next(
                    k
                    for k, vs in solids.items()
                    if any(v is all_solids[body] for v in vs)
                )
                raise AssertionError(f"Occupied ladder route at {pts[probe]}, in {key}")
            counts += len(pts)
    return counts


def pad(level, group, centres, axis, distance, tol=0.002):
    centres = np.atleast_2d(centres)
    actual = level.ray(group, centres + distance * axis, -axis)
    if not np.all(abs(actual - distance) < tol):
        raise AssertionError(
            f"{level.name}, {group} missing surface at {centres[abs(actual - distance) >= tol][:3]}"
        )


def main():
    routes = [
        (
            "headLanding",
            16.834,
            [(-5.24, 3.95), (-5.24, 4.46), (-3.37, 4.46), (-3.37, 5.17)],
        ),
        ("storeWalkway", 8.886, [(6.80, 7.10), (6.49, 7.10), (4.70, 7.10)]),
    ]
    total = 0
    for name, z, path in routes:
        total += walk(path, z)
        # Past the threshold there must be continuous cooked flooring under a boot.
        for a, b in pairwise(path[1:]):
            for xy in np.linspace(a, b, 45):
                assert contains(solids[name], (*xy, z - 0.02)), (name, xy)
    contacts = {
        "headJunctionBox": (-3.832, 5.175, 17.56),
        "headBoxBracket": (-3.900, 5.175, 17.698),
        "headMotorBed": (-3.69, 5.98, 17.908),
        "headMotor": (-3.475, 5.98, 18.19),
        "headGearbox": (-3.94, 5.97, 18.18),
        "headDistributor": (-4.45, 6.31, 17.62),
        "headDischargeThroat": (-4.51, 6.054, 18.04),
        "headHoodCrown": (-4.45, 5.28, 18.718),
        "liftGuardRail": (-3.28, 4.04, 17.825),
        "storeHandrail": (5.56, 7.53, 9.90),
        "storeHatchLid": (4.05555, 7.14, 8.845),
        "elevatorTrunk": (-4.163, 5.28, 17.52),
    }
    for name, point in contacts.items():
        assert contains(solids[name], point), (name, point)
    # Check both sides of every rolled ladder crown on the cooked shapes.
    for key, origin, lateral, forward, spread, extension, top in (
        ("liftExitGrab", [-5.24, 3.94, 0], X, Y, 0.410, 0.100, 17.825),
        ("storeExitGrab", [6.80, 7.10, 0], Y, -X, 0.430, 0.136, 9.90),
    ):
        for sign in (-1, 1):
            start = (
                np.array(origin)
                + sign * spread * lateral
                + (extension - 0.238) * forward
                + (top + 0.059) * Z
            )
            for angle in np.linspace(0, np.pi, 31):
                centre = start + 0.119 * (
                    (1 - np.cos(angle)) * forward + np.sin(angle) * Z
                )
                assert contains(solids[key], centre), (key, centre)
                assert not contains(solids[key], centre + sign * 0.050 * lateral), (
                    key,
                    "oversized grip",
                )
    for yy in (6.78, 7.39):
        z = 8.64 - (yy - 6.46) * 0.46 / 2.41
        assert contains(solids["storeRoofSheet"], (3.53, yy, z - 0.022)), yy

    for model in measure(ZIP):
        # A real approach opening in the visible rails is required at both LODs.
        for group, origin, lateral, approach in (
            ("access", np.array([-5.24, 3.94, 16.834]), X, Y),
            ("storeAccess", np.array([6.80, 7.10, 8.886]), Y, -X),
        ):
            pts = np.array(
                [
                    origin + lateral * w + Z * h - approach * 0.16
                    for w in np.linspace(-0.275, 0.275, 19)
                    for h in np.linspace(0.31, 1.85, 45)
                ]
            )
            depths = model.ray(group, pts, approach, front=False)
            assert np.all(depths > 0.51), (
                model.name,
                group,
                pts[np.argmin(depths)],
                min(depths),
            )

        # Isolate the roof group from the separate hinged door. A closed lid on
        # an uncut roof, or an aperture without a lid, fails at either detail level.
        xx, yy = np.meshgrid(np.linspace(3.64, 4.47, 57), np.linspace(6.62, 7.66, 67))
        shape = np.hypot(xx - 4.05555, np.maximum(abs(yy - 7.14) - 0.10, 0))
        inside = shape < 0.373
        x, y = xx[inside], yy[inside]
        z = 8.64 - (y - 6.46) * 0.46 / 2.41
        eyes = np.c_[x, y, z + 0.025]
        assert np.all(model.ray("roofConnections", eyes, -Z, front=False) > 0.15), (
            model.name + " solid roof under manway"
        )
        pad(model, "storeAccess", np.c_[x, y, np.full(len(x), 8.833)], -Z, 0.016)
        exterior = shape > 0.431
        x, y = xx[exterior], yy[exterior]
        pad(
            model,
            "roofConnections",
            np.c_[x, y, 8.64 - (y - 6.46) * 0.46 / 2.41],
            Z,
            0.016,
            0.010,
        )
        # Bin roof ribs and walkway are outside the opening and its lid. Measure
        # the actual right tip of the lid and the first grating in the exported mesh.
        pad(model, "storeAccess", [[4.44, 7.14, 8.865]], Z, 0.04)
        deck_top = 8.8845 if model.name == "LOD0" else 8.8875
        pad(model, "storeAccess", [[4.565, 7.14, deck_top]], Z, 0.04)
        strip = np.c_[
            np.linspace(4.468, 4.514, 15), np.full(15, 7.14), np.full(15, 8.905)
        ]
        depth = model.ray("storeAccess", strip, -Z, front=False)
        assert np.all(depth > 0.054), (
            model.name,
            "lid or grating overlaps maintenance gap",
            min(depth),
        )
        if model.name == "LOD0":
            # The bracket weld feet, folded spine and four attachment screws are
            # observed from the side, outside the box and its removable door.
            for zz in (17.422, 17.698):
                pad(model, "elevator", [[-3.918, 5.175, zz]], X, 0.008)
                pad(model, "electricalServices", [[-3.886, 5.175, zz]], X, 0.010)
                for dy in (-0.081, 0.081):
                    out = zz + np.sign(zz - 17.56) * 0.008
                    pad(
                        model,
                        "electricalServices",
                        [[-4.45 + 0.577 + 0.0053 - 0.00028, 5.175 + dy, out]],
                        X,
                        0.015,
                    )
    print(
        f"Both ladder routes passed {total:,} cooked-body clearance samples. Both visible exits, the roof opening, closed lid, head collision and box mounts passed."
    )


if __name__ == "__main__":
    main()
