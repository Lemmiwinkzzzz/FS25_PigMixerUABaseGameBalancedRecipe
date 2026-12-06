"""Check named solid surfaces and intentional openings in both shipped I3D detail levels.

Run with the pinned I3D reader, NumPy and embreex used by check-station.yml.
An optional argument selects another mod ZIP for comparison.
"""

import math
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from embreex import mesh_construction, rtcore_scene
from i3d_shapes_models import parse_shape_entity
from i3d_shapes_reader import parse_shapes_bytes


ROOT = Path(__file__).resolve().parents[1]
X, Y, Z = np.eye(3)
# Include the edges and corners that a regular low-resolution grid can miss.
STATIONS = np.array(
    [0.002, 0.011, 0.044, 0.132, 0.254, 0.386, 0.503, 0.617, 0.747, 0.871, 0.959, 0.988, 0.998]
)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-15)


def section(cx, cy, z, width, depth, clip=0):
    x, y = width / 2, depth / 2
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    if clip:
        corners = [
            (-x + clip, -y),
            (x - clip, -y),
            (x, -y + clip),
            (x, y - clip),
            (x - clip, y),
            (-x + clip, y),
            (-x, y - clip),
            (-x, -y + clip),
        ]
    return np.array([(cx + i, cy + j, z) for i, j in corners])


def quad(a, b, c, d):
    u, v = np.meshgrid(STATIONS, STATIONS)
    u, v = u.reshape(-1, 1), v.reshape(-1, 1)
    return (1 - v) * ((1 - u) * a + u * b) + v * ((1 - u) * d + u * c)


# Signatures include the material parameters, shader, and bound stock texture
# paths from release 1.4.2.0. Hash only structured XML data, so reformatting
# the I3D has no effect on the comparison.
REFERENCE_FINISHES = {
    "agiSilos_mat": "184e714735040da969f3316bd84166cc59241e61ed9fc645576999c288b414b6",
    "beton_mat": "e406d04b2585f5e13d15cfa22a43315a764557f14a8108533fe82f1a5eb6690c",
    "bgaTile_mat": "6d3d516694205644efabda25a29b8a9aa866bd45f54e01ad815adb46313f0041",
    "mixer_mat": "4723f0d028fce811621dd15e8b74c91eb414d35c1ab92564b9d1e3db29ac0c16",
    "roofVents_mat": "deeda19c4a5637f9a5fcf725b0f0ebb696d779433cac6a0e8d8f558fbca81dee",
}


def validate_finishes(scene):
    files = {f.get("fileId"): f.get("filename") for f in scene.find("Files")}
    active = {
        i
        for node in scene.find(".//TransformGroup[@name='visuals']").iter("Shape")
        for i in node.get("materialIds").split()
    }

    def signature(node):
        return [node.tag, sorted(node.attrib.items()), [signature(child) for child in node]]

    for m in scene.find("Materials"):
        if m.get("materialId") not in active:
            continue
        refs = {m.get("customShaderId")} | {e.get("fileId") for e in m}
        assets = sorted((i, files[i]) for i in refs if i is not None)
        data = json.dumps([signature(m), assets], separators=(",", ":")).encode()
        assert hashlib.sha256(data).hexdigest() == REFERENCE_FINISHES.get(m.get("name")), m.get("name")


def measure(path):
    with ZipFile(path) as archive:
        scene = ET.fromstring(archive.read("PigMixerUA.i3d"))
        native = parse_shapes_bytes(archive.read(scene.find("Shapes").get("externalShapesFile")))
    validate_finishes(scene)
    shapes = {s.id: s for e in native.entities for s in [parse_shape_entity(e, native.header.version)]}
    return [Surface(level, shapes) for level in scene.find(".//TransformGroup[@name='visuals']")]


def conveyor_lid(level, mesh, points, indices, materials):
    # The removable straight lid measures 0.5 m across and 2.01 m along the
    # conveyor. Check the physical sheet itself, omitting the flanges above it.
    tri = points[indices]
    centre = tri.mean(axis=1)
    top_z = 1.335 - (centre[:, 1] - 2.52) * 0.295 / 2.34
    up = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    lid = (
        (np.abs(centre[:, 0] + 4.45) < 0.251)
        & (centre[:, 1] > 2.85)
        & (centre[:, 1] < 4.86)
    )
    lid &= (np.abs(centre[:, 2] - top_z) < 0.0001) & (up[:, 2] > 0.98)
    triangles = tri[lid]
    if not len(triangles) or not np.all(materials[lid] == 16):
        raise AssertionError(
            f"{level}: conveyor lid must use the original galvanized sheet"
        )
    plan = triangles[:, :, :2]
    delta = plan[:, 1:] - plan[:, :1]
    covered = np.abs(np.linalg.det(delta)).sum() / 2
    if not 0.99 < covered < 1.01:
        raise AssertionError(
            f"{level}: incomplete conveyor lid, {covered:.4f} square metres"
        )
    uv = np.array([(v.u, v.v) for v in mesh.uv_sets[0]])[indices[lid]]
    # Confirm continuous, equally scaled mapping across both sides of the lid.
    expected = plan * 0.19 + 0.37
    if not np.allclose(uv, expected, rtol=0, atol=0.00001):
        raise AssertionError(
            f"{level}: stretched or discontinuous galvanized sheet UVs"
        )


class Surface:
    def __init__(self, level, shapes):
        self.meshes = {}
        self.cache = {}
        self.results = defaultdict(lambda: [0, 0, 0])  # rays, failures, example coordinates
        self.name = level.get("name")
        for node in level.findall("Shape"):
            mesh = shapes[int(node.get("shapeId"))]
            # These station visual nodes use one common authored frame. Fail clearly if it changes.
            assert node.get("rotation", "0 0 0") == "0 0 0" and node.get("scale", "1 1 1") == "1 1 1", (
                node.get("name")
            )
            pos = np.array([(p.x, p.y, p.z) for p in mesh.positions]) + np.fromstring(
                node.get("translation", "0 0 0"), sep=" "
            )
            idx = np.array([(f.p1 - 1, f.p2 - 1, f.p3 - 1) for f in mesh.triangles])
            materials = np.repeat(
                [int(i) for i in node.get("materialIds").split()], [s.num_indices // 3 for s in mesh.subsets]
            )
            world = pos[:, [2, 0, 1]]
            if node.get("name") == "takeAway":
                self.lid_data = mesh, world, idx, materials
            self.meshes[node.get("name")] = world[idx], materials

    def ray(self, groups, start, direction, material=None, front=True):
        key = (tuple(groups.split()), material)
        if key not in self.cache:
            faces = np.concatenate(
                [
                    self.meshes[g][0]
                    if material is None
                    else self.meshes[g][0][self.meshes[g][1] == material]
                    for g in key[0]
                ]
            )
            if len(faces) == 0:
                return np.full(len(start), np.inf)
            normals = unit(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]))
            plane = np.sum(normals * faces[:, 0], axis=1)
            scene = rtcore_scene.EmbreeScene()
            handle = mesh_construction.TriangleMesh(
                scene,
                vertices=faces.reshape(-1, 3).astype("f"),
                indices=np.arange(3 * len(faces), dtype="i").reshape(-1, 3),
            )
            self.cache[key] = scene, handle, normals, plane
        scene, _, normals, plane = self.cache[key]
        direction = np.broadcast_to(direction, start.shape).copy()
        active = np.arange(len(start))
        origin = start.copy()
        depth = np.full(len(start), np.inf)
        # GIANTS culls the reverse side of a sheet. Walk through backfaces until a front face is hit.
        for _ in range(48):
            if not len(active):
                break
            hits = scene.run(origin[active].astype("f"), direction[active].astype("f"))
            active = active[hits >= 0]
            n = normals[hits[hits >= 0]]
            dot = np.sum(n * direction[active], axis=1)
            t = (plane[hits[hits >= 0]] - np.sum(n * start[active], axis=1)) / np.where(
                abs(dot) > 1.0e-10, dot, 1.0e-10
            )
            visible = (dot < -0.00001) if front else np.ones(len(dot), dtype=bool)
            depth[active[visible]] = t[visible]
            active = active[~visible]
            origin[active] = start[active] + (t[~visible, None] + 0.00005) * direction[active]
        return depth

    def record(self, name, points, failed):
        row = self.results[name]
        row[0] += len(points)
        row[1] += int(np.sum(failed))
        if np.any(failed):
            row[2] = points[np.flatnonzero(failed)[0]].round(4).tolist()

    def skin(self, name, groups, points, outward, margin=0.016, material=None, grazing=False, cover=False):
        points = np.asarray(points)
        outward = unit(np.broadcast_to(outward, points.shape))
        directions = [outward]
        if grazing:
            reference = np.where((abs(outward[:, 2]) < 0.9)[:, None], Z, Y)
            tangent = unit(np.cross(reference, outward))
            directions.extend([unit(0.31 * outward + sign * 0.95 * tangent) for sign in (-1, 1)])
        for n in directions:
            span = margin / np.sum(n * outward, axis=1)
            start = points + span[:, None] * n
            depths = self.ray(groups, start, -n, material)
            miss = depths > 2 * span + 0.00015
            if cover and miss.any():
                # A bearing, flange or framing plate can legitimately cover an area
                # where the buried contact face was removed. Prove sight is blocked
                # before the nominal surface, including from each grazing direction.
                idx = np.flatnonzero(miss)
                eye = points[idx] + n[idx] * (0.30 + span[idx, None])
                first = self.ray(groups, eye, -n[idx], material)
                miss[idx] = first > 0.30 + span[idx] + 0.00025
            self.record(name, points, miss)

    def sleeve(self, name, group, low, high, material=None, margin=0.009):
        for i in range(len(low)):
            k = (i + 1) % len(low)
            p = quad(low[i], low[k], high[k], high[i])
            n = unit(np.cross(low[k] - low[i], high[i] - low[i]))
            self.skin(name, group, p, n, margin, material, True, cover=True)


def inspection(a):
    # Lift-head front, back, arched skin, opposite cheek, and two actual grip loops.
    ex, ey, cz = -4.45, 5.28, 18.17
    gx, gz = np.meshgrid(np.linspace(-0.665, 0.665, 91), np.linspace(-0.385, 0.545, 73))
    shell = (gx / 0.67) ** 2 + (np.maximum(gz - 0.02, 0) / 0.53) ** 2 < 0.976
    opening = (abs(gx + 0.12) < 0.196) & (abs(gz - 0.08) < 0.176)
    for side in (-1, 1):
        mask = shell & (~opening if side > 0 else True)
        p = np.c_[ex + gx[mask], np.full(mask.sum(), ey + side * 0.48), cz + gz[mask]]
        a.skin("Elevator head cheeks", "elevator distributor", p, side * Y, 0.008, grazing=True, cover=True)
    inside = opening & (abs(gx + 0.12) < 0.185) & (abs(gz - 0.08) < 0.168)
    p = np.c_[ex + gx[inside], np.full(inside.sum(), ey - 0.474), cz + gz[inside]]
    a.skin("Elevator head interior opposite the throat", "elevator", p, Y, 0.0025)
    count = 22 if a.name == "LOD0" else 14
    ang = np.linspace(0, math.pi, count + 1)
    rim = np.c_[ex + 0.67 * np.cos(ang), ey + 0 * ang, cz + 0.02 + 0.53 * np.sin(ang)]
    for start, stop in zip(rim, rim[1:]):
        p = quad(start - 0.478 * Y, stop - 0.478 * Y, stop + 0.478 * Y, start + 0.478 * Y)
        n = unit(np.cross(stop - start, Y))
        # The outer normal points away from the shaft centre.
        if n @ (p.mean(0) - [ex, ey, cz]) < 0:
            n = -n
        a.skin("Elevator arched hood", "elevator", p, n, 0.004, grazing=True, cover=True)
    for x in (ex - 0.48, ex + 0.45):
        p = np.array([[x + dx, ey - 0.562, 18.431] for dx in np.linspace(-0.043, 0.043, 13)])
        for dx in (-0.070, 0.070):
            p = np.vstack((p, [[x + dx, ey - 0.48 - yy, 18.431] for yy in (0.004, 0.014, 0.031, 0.047)]))
        a.skin("Hood pull bridge and both welded legs", "elevator", p, Z, 0.004)

    # Sample skin and all corner fragments of the green mixer, including 24 mm pressed rib ends.
    levels = [(0.58, 0), (1.15, 0)]
    for h in (1.37, 1.64, 1.91):
        levels += [(h - 0.036, 0), (h - 0.012, 0.024), (h + 0.012, 0.024), (h + 0.036, 0)]
    levels += [(2.93, 0), (2.94, 0.014), (3.01, 0.014), (3.05, 0)]

    def halfwidth(z, b):
        return 1.18 + 0.34 * np.clip((z - 0.58) / 0.57, 0, 1) + b

    for (lo, r0), (hi, r1) in zip(levels, levels[1:]):
        w0, w1 = halfwidth(lo, r0), halfwidth(hi, r1)
        for sign in (-1, 1):
            x = sign * 6.10
            p = quad(
                np.array([x, 1 - w0, lo]),
                np.array([x, 1 + w0, lo]),
                np.array([x, 1 + w1, hi]),
                np.array([x, 1 - w1, hi]),
            )
            edge = np.array(
                [
                    [x, 1 + sg * (halfwidth(z, b) - 0.001), z]
                    for f in (0.11, 0.47, 0.91)
                    for z, b in [(lo + f * (hi - lo), r0 + f * (r1 - r0))]
                    for sg in (-1, 1)
                ]
            )
            a.skin(
                "Mixer bulkheads and pressed corner returns",
                "mixerBody",
                np.vstack((p, edge)),
                sign * X,
                0.0025,
                grazing=True,
            )
            p = quad(
                np.array([-6.10, 1 + sign * w0, lo]),
                np.array([6.10, 1 + sign * w0, lo]),
                np.array([6.10, 1 + sign * w1, hi]),
                np.array([-6.10, 1 + sign * w1, hi]),
            )
            if sign > 0:
                p = p[(p[:, 0] < -4.781) | (p[:, 0] > -4.119) | (p[:, 2] > 1.481)]
            a.skin(
                "Mixer exterior side pressings",
                "mixerBody takeAway mixerKnife",
                p,
                sign * Y,
                0.002,
                grazing=True,
                cover=True,
            )
    p = quad(*section(0, 1, 0.79, 12.10, 2.48))
    p = p[np.all([np.linalg.norm(p[:, :2] - [x, 1], axis=1) > 0.29 for x in (-3.92, 0.0, 3.92)], axis=0)]
    a.skin("Wear pan and visible underside", "mixerBody", p, Z, 0.003)
    a.skin("Wear pan and visible underside", "mixerBody", p - 0.10 * Z, -Z, 0.013, cover=True)
    for x in (-1.96, 1.96):
        sign = np.sign(x)
        z = 0.767
        foot = np.array([x, 1 - halfwidth(z, 0) - 0.083, z])
        shoulder = np.array([sign * 1.585, -0.603, 1.15])
        head = np.array([sign * 0.11, -0.603, 2.863])
        lower_normal = unit(np.array([0.0, -1, -0.34 / 0.57]))
        spans = ((foot, shoulder, lower_normal), (shoulder, head, -Y))
        for span, (v, w, n) in enumerate(spans):
            p = v + np.linspace(0.01, 0.99, 37)[:, None] * (w - v) + n * 0.020
            a.skin("Front support feet, mitres and upper webs", "mixerBody", p, n, 0.018)
            # Inspect both sides of the 6 mm channel web, including either
            # edge and the knee. A back skin folding across the face still
            # hits a centreline ray, but leaves black strips in the game view.
            start = v + 0.014 * (lower_normal if span == 0 else -Y)
            stop = w - 0.014 * Y
            along = unit(stop - start)
            across = unit(np.cross(along, n))
            length = np.linalg.norm(stop - start)
            # End shoes legitimately cover the back skin close to the bolts.
            stations = np.linspace(0.18 if span == 0 else 0.003, length - (0.003 if span == 0 else 0.18), 49)
            locations = np.array(
                [
                    start + t * along + s * across
                    for t in stations
                    for s in (-0.027, -0.013, 0.0, 0.017, 0.027)
                ]
            )
            eyes = locations + 0.075 * n
            front = a.ray("mixerBody", eyes, -n, 12)
            nearest = a.ray("mixerBody", eyes, -n, 12, front=False)
            found = (front > 0.04) & (front < 0.095)
            back_eyes = eyes - (np.where(found, front, 0.075) + 0.020)[:, None] * n
            back = a.ray("mixerBody", back_eyes, n, 12)
            thickness = 0.020 - back
            failed = (~found) | (nearest + 0.0001 < front) | (thickness < 0.0040) | (thickness > 0.0090)
            a.record("Both faces and thickness of the mixer brace webs", locations, failed)

    # Raw hopper, finished hopper and both bin bodies include all four faces and their chamfers.
    for name, group, low, high in (
        (
            "Ingredient-bin sides",
            "ingredientStore",
            section(2.30, 6.37, 3.20, 8.40, 4.80),
            section(2.30, 6.37, 8.18, 8.40, 4.80),
        ),
        (
            "Raw hopper slopes",
            "ingredientStore",
            section(2.30, 6.37, 1.72, 7.70, 1.0),
            section(2.30, 6.37, 3.20, 8.40, 4.80),
        ),
        (
            "Finished-bin sides",
            "loadout gantry",
            section(-9.25, 5.79, 7.55, 4.36, 4.36, 0.14),
            section(-9.25, 5.79, 10.92, 4.36, 4.36, 0.14),
        ),
        (
            "Finished hopper slopes",
            "loadout",
            section(-9.25, 5.79, 5.16, 0.57, 0.57, 0.075),
            section(-9.25, 5.79, 7.58, 4.34, 4.34, 0.14),
        ),
    ):
        a.sleeve(name, group, low, high)
    for cx, cy, dim, orig, roof, name in (
        (
            -9.25,
            5.79,
            (4.50, 4.50),
            10.94,
            lambda x, y: 12.22 - (np.maximum(abs(x + 9.25), abs(y - 5.79)) - 0.26) * 1.28 / 1.99,
            "Finished",
        ),
        (
            2.30,
            6.37,
            (8.56, 5.0),
            8.18,
            lambda x, y: 8.64 - np.maximum(0, abs(y - 6.37) - 0.09) * 0.46 / 2.41,
            "Raw",
        ),
    ):
        finished = cx < 0
        group = "loadout roofConnections" if finished else "roofConnections"
        vx, vy = (-8.23, 6.13) if finished else (4.66, 6.38)
        radius = 0.315
        x, y = np.meshgrid(
            np.linspace(cx - dim[0] / 2 + 0.02, cx + dim[0] / 2 - 0.02, 57),
            np.linspace(cy - dim[1] / 2 + 0.02, cy + dim[1] / 2 - 0.02, 45),
        )
        inside = np.hypot(x - vx, y - vy) > radius
        if finished:
            low = section(cx, cy, 10.94, 4.50, 4.50, 0.14)
            high = section(cx, cy, 12.22, 0.52, 0.52, 0.07)
            for i in range(len(low)):
                k = (i + 1) % len(low)
                p = quad(low[i], low[k], high[k], high[i])
                p = p[np.hypot(p[:, 0] - vx, p[:, 1] - vy) > 0.315]
                n = unit(np.cross(low[k] - low[i], high[i] - low[i]))
                a.skin(name + " roof sheet", group, p, n, 0.009, grazing=True, cover=True)
        else:
            inside &= (abs(x - 1.65) > 0.315) | (abs(y - 6.37) > 0.315)
            # The roof is punched to the welded manway coaming. Check its entire
            # perimeter here and the actual open throat and closed lid independently.
            aperture = np.hypot(x - 4.05555, np.maximum(abs(y - 7.14) - .10, 0))
            inside &= aperture > .381
            p = np.c_[x[inside], y[inside], roof(x[inside], y[inside])]
            a.skin(name + " roof sheet", group, p, Z, 0.010, grazing=True, cover=True)
        eave = 10.92 if finished else orig
        inner = section(cx, cy, eave, 4.36, 4.36, 0.14) if finished else section(cx, cy, eave, 8.40, 4.80)
        outer = section(cx, cy, eave, *dim, 0.14 if finished else 0.0)
        for i in range(len(inner)):
            k = (i + 1) % len(inner)
            p = quad(inner[i], inner[k], outer[k], outer[i])
            a.skin(name + " eave underside", group, p, -Z, 0.004, grazing=True, cover=True)
        # Rays from below the vent cap, within its lip, must hit the underside.
        top = 11.75 + 0.225 if finished else 8.68 + 0.160
        theta, rad = np.meshgrid(np.arange(43) * math.tau / 43 + 0.072, np.linspace(0.015, 0.326, 17))
        t, r = theta.ravel(), rad.ravel()
        cap = top + 0.211 - r * (0.211 - 0.067) / 0.34
        p = np.c_[vx + r * np.cos(t), vy + r * np.sin(t), cap]
        group = "loadout" if finished else "ingredientStore"
        a.skin(name + " vent cap underside and steel finish", group, p, -Z, 0.015, material=16)
        # A horizontal sightline between two support lugs has an intentional airflow path.
        start = np.array([[vx, vy, top + 0.032]])
        for angle in (0.04, 1.49, 3.10, 4.81):
            direct = np.array([math.cos(angle), math.sin(angle), 0])
            depth = a.ray(group, start, direct)
            a.record(name + " vent air passages", start, depth < 0.36)

    # Both twin leg casings, boot, conveyor and reclaim drag in contact with the crop.
    for x in (ex - 0.287, ex + 0.287):
        a.sleeve(
            "Twin elevator trunk sheets",
            "elevator",
            section(x, ey, 1.145, 0.49, 0.54),
            section(x, ey, 17.78, 0.49, 0.54),
        )
    for side in (-1, 1):
        p = quad(
            np.array([ex + side * 0.585, 4.868, 0.324]),
            np.array([ex + side * 0.585, 5.692, 0.324]),
            np.array([ex + side * 0.585, 5.692, 1.145]),
            np.array([ex + side * 0.585, 4.868, 1.145]),
        )
        a.skin("Elevator boot side enclosures", "boot elevator", p, side * X, 0.012, grazing=True, cover=True)
    for y in np.r_[2.91, np.linspace(3.0, 4.80, 19)]:
        z = 1.135 + (y - 2.52) * (-0.295) / 2.34
        for side in (-1, 1):
            a.skin(
                "Straight ingredient takeaway",
                "takeAway",
                np.array([[ex + side * 0.25, y, z + h] for h in np.linspace(-0.19, 0.19, 11)]),
                side * X,
                0.009,
                cover=True,
            )
            a.skin(
                "Straight ingredient takeaway",
                "takeAway",
                np.array([[ex + x, y, z + side * 0.2] for x in np.linspace(-0.23, 0.23, 13)]),
                side * Z,
                0.009,
                cover=True,
            )
    for x in np.linspace(-4.21, 1.69, 27):
        z = 1.53 + 0.10 * (x + 4.45) / 6.44
        for side in (-1, 1):
            a.skin(
                "Raw recovery conveyor",
                "reclaim",
                np.array([[x, 5.875 + side * 0.155, z + h] for h in np.linspace(-0.145, 0.145, 11)]),
                side * Y,
                0.008,
                cover=True,
            )
            a.skin(
                "Raw recovery conveyor",
                "reclaim",
                np.array([[x, 5.875 + y, z + side * 0.15] for y in np.linspace(-0.15, 0.15, 13)]),
                side * Z,
                0.008,
                cover=True,
            )
    # Test around the full inclined tube instead of probing only its centreline.
    low = np.array([2.24, 5.87, 1.47])
    high = np.array([2.24, 2.26, 3.62])
    v = unit(np.cross(unit(high - low), X))
    for t in np.linspace(0.04, 0.95, 23):
        c = low + t * (high - low)
        ang = np.arange(31) * math.tau / 31 + 0.04
        rad = np.cos(ang)[:, None] * X + np.sin(ang)[:, None] * v
        a.skin("Inclined return auger barrel", "reclaim transfer", c + 0.165 * rad, rad, 0.022)
    for side, roof in ((-1, np.array([-9.25, 5.79, 12.39])), (1, np.array([1.65, 6.37, 8.81]))):
        # A long round chute can be open along its side while still passing a
        # centreline crop test. Sample every azimuth along the straight and the bend.
        head = np.array([ex + side * (0.263 + 0.22), ey + 1.03, 17.18])
        toward = unit(roof + 0.36 * Z - head)
        turn = math.acos(toward @ (-Z))
        first = roof + 0.36 * Z - toward * 0.43 * math.tan(turn / 2)
        up = unit(-Z - toward * (toward @ (-Z)))
        origin = first + 0.43 * up
        axis = unit(np.cross(toward, up))
        samples = [(head + t * (first - head), toward) for t in np.linspace(0.003, 0.998, 32)]
        for t in np.linspace(0.002, turn - 0.002, 21):
            samples.append(
                (
                    origin + 0.43 * (-up * math.cos(t) + toward * math.sin(t)),
                    toward * math.cos(t) + up * math.sin(t),
                )
            )
        for center, along in samples:
            ortho = np.cross(along, axis)
            angles = np.arange(33) * math.tau / 33 + 0.039
            radial = np.cos(angles)[:, None] * axis + np.sin(angles)[:, None] * ortho
            a.skin(
                ("Finished" if side < 0 else "Ingredient") + " gravity spout and elbow",
                "distributor",
                center + 0.170 * radial,
                radial,
                0.015,
                cover=True,
            )
    # The operator panel has a door and an outer case, with game-facing controls
    # in front. The service cabinet is mounted on the raw-store end frame.
    for g, face, center, width, height in (
        ("controls", 6.3465, [-0.06, 1.52], 0.49, 0.68),
        ("electricalServices", 6.701, [4.775, 1.82], 0.57, 0.62),
    ):
        cy, cz = center
        pts = quad(
            *np.array(
                [
                    [face, cy + u * width / 2, cz + v * height / 2]
                    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                ]
            )
        )
        a.skin("Operator and distribution cabinet doors", g, pts, X, 0.024, cover=True)
    # Feet and ground line, player access and open material passages have their own
    # collision and motion tests. They are intentionally open to daylight.


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
    failed = 0
    for model in measure(path):
        inspection(model)
        conveyor_lid(model.name, *model.lid_data)
        for name, (rays, misses, example) in model.results.items():
            print(
                f"{model.name} | {name} | {rays} rays | {misses} misses"
                + (f" | example {example}" if misses else "")
            )
            failed += misses
    if failed:
        raise SystemExit(f"{failed} enclosure or opening probes failed")


if __name__ == "__main__":
    main()
