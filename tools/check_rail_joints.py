"""Probe the fabricated guardrails and walk-through ladders in both packaged meshes."""

from pathlib import Path
import sys

import numpy as np

from check_model_surfaces import X, Y, Z, measure, unit


def expect_depth(level, group, name, points, directions, expected, tolerance):
    points = np.atleast_2d(points)
    depths = level.ray(group, points, directions, front=False)
    failed = np.abs(depths - expected) > tolerance
    if failed.any():
        i = np.flatnonzero(failed)[0]
        raise AssertionError(
            f"{level.name} {group} {name} at {points[i].round(4)}: "
            f"hit {depths[i]:.5f} m, expected {expected:.5f} +/- {tolerance:.5f} m"
        )
    return len(points)


def test_rungs(level, group, centre, across, forward, spacing, half_stile, heights):
    # Start inside every rung and look across its welded junction. An overlapping
    # stile face or a flat plug inside the rung must register as an early hit.
    points = []
    directions = []
    for z in heights:
        for sign in (-1, 1):
            for lateral, vertical in ((0, 0), (0.003, 0.002), (-0.004, -0.004)):
                points.append(
                    centre
                    + z * Z
                    + sign * (spacing - 0.060) * across
                    + lateral * forward
                    + vertical * Z
                )
                directions.append(sign * across)
    return expect_depth(
        level, group, "rung weld", points, directions, 0.060 + half_stile, 0.0003
    )


def test_crown(level, group, start, forward, across):
    # Measure the round grip in a plane perpendicular to its tangent at seven
    # points along each half-circle. Both meshes have stations at these angles.
    points = []
    directions = []
    for angle in np.linspace(0, np.pi, 7):
        radial = np.cos(angle) * forward - np.sin(angle) * Z
        centre = start + 0.119 * ((1 - np.cos(angle)) * forward + np.sin(angle) * Z)
        for phi in np.arange(8) * np.pi / 4:
            points.append(centre)
            directions.append(across * np.cos(phi) + radial * np.sin(phi))
    return expect_depth(
        level, group, "rolled handhold", points, directions, 0.02415, 0.0021
    )


def test_transition(level, group, start, shift, across):
    points = []
    directions = []
    for t in (0, 0.25, 0.5, 0.75, 1):
        centre = start + shift * t * t * (3 - 2 * t) + 0.350 * t * Z
        tangent = unit(shift * 6 * t * (1 - t) + 0.350 * Z)
        u = unit(across - np.dot(across, tangent) * tangent)
        v = np.cross(tangent, u)
        for phi in np.arange(8) * np.pi / 4:
            points.append(centre)
            directions.append(np.cos(phi) * u + np.sin(phi) * v)
    return expect_depth(
        level, group, "flared round grip", points, directions, 0.02415, 0.0023
    )


def check_grating(level, group, lift):
    # Look down through each clear cell, then along the cross-rod through its
    # junction with the bearing bar. Intersecting boxes leave faces inside it.
    if lift:
        xx = np.linspace(-5.755, -2.975, 33)
        yy = np.arange(4.11, 5.80, 0.19)
        top = 16.8335
    else:
        xx = np.arange(4.565, 6.748, 0.070)
        yy = np.arange(6.735, 7.487, 0.12)
        top = 8.8845
    crosses = np.array(
        [
            [x, y, top]
            for x in xx[1:-1]
            for y in yy
            if not (lift and -5.10 < x < -3.75 and 4.94 < y < 5.62)
        ]
    )
    count = expect_depth(
        level, group, "grating tread", crosses + 0.02 * Z, -Z, 0.020, 0.00045
    )
    for name, start, direction, distance in (
        ("welded cross-rod", crosses - 0.021 * X - 0.004 * Z, X, 0.043),
        ("open grating cell", crosses + 0.020 * X + 0.023 * Y + 0.018 * Z, -Z, 0.049),
    ):
        hit = level.ray(group, start, direction, front=False)
        if np.any(hit < distance):
            raise AssertionError(
                f"{group} {name} obstructed at {start[np.argmin(hit)]}"
            )
        count += len(start)
    return count


def check_mounts(level, group, lift, centre, across, forward):
    if lift:
        levels = sorted(
            [z + (2.7 if z > 13.37 else 0) for z in np.arange(2.69, 13.92, 1.01)]
            + [13.81, 14.82, 15.83]
        )
        outside = 0.231
    else:
        levels = np.arange(2.45, 8.70, 1.03)
        outside = 0.248
    count = 0
    for side in (-1, 1):
        wall = centre + side * (outside + 0.004) * across
        points = np.array([wall + z * Z + 0.004 * forward + 0.016 * Z for z in levels])
        count += expect_depth(
            level,
            group,
            "formed cage ear",
            points + side * 0.023 * across,
            -side * across,
            0.023,
            0.0003,
        )
        bolts = np.array([wall + z * Z - 0.006 * forward for z in levels])
        count += expect_depth(
            level,
            group,
            "hoop mounting bolt",
            bolts + side * 0.023 * across,
            -side * across,
            0.023 - 0.00662,
            0.0004,
        )
    if lift:
        seats = [
            [x + 0.039, 3.9755 + 0.022, z + 0.034]
            for x in (-5.445, -5.035)
            for z in (1.2, 3.3, 5.4, 7.5, 9.6, 11.7, 14.92, 16.5)
        ]
        count += expect_depth(
            level, group, "stand-off end plate", seats, -Y, 0.022, 0.0004
        )
    return count


def inspect_level(level):
    count = 0
    lift_heights = sorted(
        [z + (2.70 if z > 13.37 else 0) for z in np.arange(0.697, 14.13, 0.303)]
        + list(np.arange(13.44, 16.12, 0.30))
    )
    for (
        lift,
        group,
        origin,
        across,
        forward,
        spacing,
        half,
        spread,
        deep,
        z0,
        deck,
        heights,
    ) in (
        (
            True,
            "access",
            [-5.24, 3.94, 0],
            X,
            Y,
            0.205,
            0.026,
            0.410,
            0.100,
            16.765,
            16.80,
            lift_heights,
        ),
        (
            False,
            "storeAccess",
            [6.80, 7.10, 0],
            Y,
            -X,
            0.220,
            0.028,
            0.430,
            0.136,
            8.895,
            8.86,
            np.arange(0.54, 8.90, 0.298),
        ),
    ):
        origin = np.asarray(origin)
        if level.name == "LOD0":
            count += check_grating(level, group, lift)
            count += check_mounts(level, group, lift, origin, across, forward)
        if level.name == "LOD1":
            heights = sorted(set(list(heights[::2]) + [heights[-1]]))
        count += test_rungs(
            level, group, origin, across, forward, spacing, half, heights
        )
        top = deck + (1.025 if lift else 1.04)
        knee = deck + (0.58 if lift else 0.51)
        for side in (-1, 1):
            stem = origin + side * spread * across + deep * forward
            handle = stem - 0.238 * forward
            count += test_crown(
                level, group, handle + (top + 0.059) * Z, forward, across
            )
            shift = side * (spread - spacing) * across + (deep - 0.238) * forward
            count += test_transition(
                level,
                group,
                origin + side * spacing * across + (z0 + 0.062) * Z,
                shift,
                across,
            )
            # There is a real coped connection at both heights on the return post.
            approach = -side * across if lift else -forward
            for z in (top, knee):
                end = stem + z * Z
                count += expect_depth(
                    level,
                    group,
                    "end-post cope",
                    end - 0.060 * approach,
                    approach,
                    0.060 + 0.02415,
                    0.0021,
                )
            # The post sits on its shoe and the shoe sits on the edge girder.
            along = across if lift else forward
            foot_z = deck + (0.047 if lift else 0.035)
            shoe = stem + foot_z * Z
            count += expect_depth(
                level,
                group,
                "anchor plate",
                shoe + 0.039 * along + 0.025 * Z,
                -Z,
                0.025,
                0.0003,
            )
            if level.name == "LOD0":
                for sign in (-1, 1):
                    count += expect_depth(
                        level,
                        group,
                        "anchor head",
                        shoe + sign * 0.049 * along + 0.025 * Z,
                        -Z,
                        0.025 - 0.00812,
                        0.0004,
                    )

    for y in (6.67, 7.53):
        for x in (4.602, 5.639):
            count += expect_depth(
                level,
                "storeAccess",
                "knee-rail cope",
                [x + 0.065, y, 9.37],
                -X,
                (0.065 if x < 5 else x + 0.065 - 4.602) + 0.02415,
                0.002,
            )
        count += expect_depth(
            level,
            "storeAccess",
            "stanchion to handrail",
            [5.639, y, 9.82],
            Z,
            0.080 + 0.02415,
            0.002,
        )
        bend = np.array([4.602 + 0.108, y, 9.90 - 0.108])
        for theta in np.linspace(0, np.pi / 2, 4):
            centre = bend + 0.108 * (-np.sin(theta) * X + np.cos(theta) * Z)
            count += expect_depth(
                level, "storeAccess", "rolled hatch end", centre, Y, 0.02415, 0.002
            )
    for x, sx in ((-5.81, 1), (-2.92, -1)):
        for y, sy in ((4.04, 1), (5.80, -1)):
            for z, radius in ((17.825, 0.02415), (17.38, 0.01685)):
                origin = np.array([x + sx * 0.083, y + sy * 0.083, z])
                points = [
                    origin - 0.083 * (sx * np.cos(t) * X + sy * np.sin(t) * Y)
                    for t in np.linspace(0, np.pi / 2, 4)
                ]
                count += expect_depth(
                    level, "access", "rolled deck corner", points, Z, radius, 0.002
                )
    return count


if __name__ == "__main__":
    default = (
        Path(__file__).resolve().parents[1]
        / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
    )
    package = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    results = [(level.name, inspect_level(level)) for level in measure(package)]
    print(
        "Rung welds, handholds, guard joints, cage mounts, stand-offs and grating passed.",
        results,
    )
