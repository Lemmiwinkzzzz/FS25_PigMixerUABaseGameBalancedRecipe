"""Run from any directory with NumPy and the pinned I3D reader on PYTHONPATH."""
from collections import Counter, defaultdict
from pathlib import Path
import struct
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import numpy as np
from i3d_shapes_reader import parse_shapes_bytes
from i3d_shapes_models import parse_shape_entity

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip"
with ZipFile(ZIP) as archive:
    assert archive.testzip() is None
    files = set(archive.namelist())
    assert all(archive.read(name) == (ROOT / name).read_bytes() for name in files)
    desc = ET.fromstring(archive.read("modDesc.xml"))
    xml_name = desc.find("storeItems/storeItem").get("xmlFilename")
    cfg = ET.fromstring(archive.read(xml_name))
    i3d_name = cfg.findtext("base/filename")
    scene = ET.fromstring(archive.read(i3d_name))
    shapes_name = scene.find("Shapes").get("externalShapesFile")
    native = parse_shapes_bytes(archive.read(shapes_name))
    required = {"modDesc.xml", xml_name, i3d_name, shapes_name, desc.findtext("iconFilename"),
                cfg.findtext("storeData/image")}
    required.update(s.get("filename") for s in desc.findall("placeableSpecializations/specialization"))
    assert files == required
meshes = {}
for entity in native.entities:
    shape = parse_shape_entity(entity, native.header.version)
    assert shape.unread_bytes == 0 and shape.id not in meshes
    meshes[shape.id] = shape
root_node = scene.find("Scene")[0]
for level in root_node.find(".//TransformGroup[@name='visuals']"):
    for node in level.findall("Shape"):
        mesh = meshes[int(node.get("shapeId"))]
        part = (level.get("name"), node.get("name"))
        positions = np.array([(p.x, p.y, p.z) for p in mesh.positions])
        normals = np.array([(n.x, n.y, n.z) for n in mesh.normals])
        assert positions.shape == normals.shape and np.isfinite(positions).all(), part
        assert np.isfinite(normals).all() and np.all(np.linalg.norm(normals, axis=1) > 0.9), part
        for layer in mesh.uv_sets[:2]:
            assert len(layer) == len(positions) and np.isfinite([(uv.u, uv.v) for uv in layer]).all(), part
        indices = np.array([(f.p1 - 1, f.p2 - 1, f.p3 - 1) for f in mesh.triangles])
        assert indices.min() >= 0 and indices.max() < len(positions), part
        a, b, c = positions[indices].transpose(1, 0, 2)
        assert np.all(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1.0e-12), part
mapped = {}
for mapping in cfg.find("i3dMappings"):
    node = root_node
    prefix, indexes = mapping.get("node").split(">")
    assert prefix == "0"
    for index in indexes.split("|"):
        node = node[int(index)]
    mapped[mapping.get("id")] = node
for e in cfg.iter():
    if e.tag == "i3dMapping":
        continue
    for key in ("node", "triggerNode", "effectNode", "exactFillRootNode", "linkNode", "dischargeNode",
                "aiNode", "teleportNode", "startNode", "widthNode", "heightNode", "endNode"):
        if key in e.attrib:
            assert e.get(key) in mapped, (e.tag, key, e.get(key))


def matrix(node):
    angles = np.deg2rad(np.fromstring(node.get("rotation", "0 0 0"), sep=" "))
    x, y, z = np.cos(angles)
    a, b, c = np.sin(angles)
    rotation = np.array([[z*y, z*b*a-c*x, z*b*x+c*a], [c*y, c*b*a+z*x, c*b*x-z*a], [-b, y*a, y*x]])
    result = np.eye(4)
    result[:3, :3] = rotation @ np.diag(np.fromstring(node.get("scale", "1 1 1"), sep=" "))
    result[:3, 3] = np.fromstring(node.get("translation", "0 0 0"), sep=" ")
    return result


world = {}
solids = defaultdict(list)
counts = Counter()


def inspect(node, parent):
    transform = parent @ matrix(node)
    world[node] = transform
    group = node.get("collisionFilterGroup")
    if group in ("0x1034", "0x8"):
        assert node.get("static") == "true" and node.get("trigger") is None
        shape = meshes[int(node.get("shapeId"))]
        cooked = shape.attachments[0]
        assert cooked.flags == 1 and cooked.data[:4] == b"tm\x03\x00"
        vertices = np.frombuffer(cooked.data, "<f4", count=24, offset=16).reshape(8, 3)
        indexes = np.frombuffer(cooked.data, "<u2", count=36, offset=112).reshape(12, 3)
        assert len(np.unique(vertices, axis=0)) == 8 and len(np.unique(indexes)) == 8
        lo, hi = vertices.min(0), vertices.max(0)
        assert np.all(np.isclose(vertices, lo) | np.isclose(vertices, hi))
        quant_origin = np.frombuffer(cooked.data, "<f4", count=3, offset=184)
        quant_scale = np.frombuffer(cooked.data, "<f4", count=3, offset=216)
        leaves = []
        for i in range(23):
            offset = 256 + 16*i
            index = struct.unpack_from("<i", cooked.data, offset+12)[0]
            if index >= 0:
                limits = np.frombuffer(cooked.data, "<u2", 6, offset).reshape(2, 3)/quant_scale+quant_origin
                triangle = vertices[indexes[index]]
                assert np.all(triangle >= limits[0]-.0005) and np.all(triangle <= limits[1]+.0005)
                leaves.append(index)
        assert sorted(leaves) == list(range(12)), node.get("name")
        counts[group] += 1
        if group == "0x1034":
            solids[node.get("name")].append((np.linalg.inv(transform), lo, hi))
    for child in node:
        inspect(child, transform)


inspect(root_node, np.eye(4))


def contains(shape_family, point):
    game = np.array([point[1], point[2], point[0], 1.])
    for inv, lo, hi in shape_family:
        local = (inv @ game)[:3]
        if np.all(local >= lo-.0001) and np.all(local <= hi+.0001):
            return True
    return False


all_solids = [body for bodies in solids.values() for body in bodies]
lift_heights = sorted([z + (2.7 if z > 13.37 else 0.) for z in np.arange(.697, 14.13, .303)]
                      + list(np.arange(13.44, 16.12, .30)))
for tag, x, y, heights, side in (
    ("lift", -5.24, 3.94, lift_heights, np.array([.205, 0., 0.])),
    ("store", 6.8, 7.1, np.arange(.54, 8.9, .298), np.array([0., .22, 0.])),
):
    bars = solids[tag + "Rung"]
    rails = solids[tag + "LadderRail"]
    assert len(bars) == len(heights) and len(rails) == 2
    for height in heights:
        p = np.array([x, y, height])
        assert contains(bars, p) and all(contains(rails, p+k*side) for k in (-1, 1))
    for low, high in zip(heights, heights[1:]):
        assert not contains(bars + rails, (x, y, (low+high)/2))
    trigger = mapped[tag+"Climb"]
    assert trigger.get("trigger") == "true" and int(trigger.get("collisionFilterMask"), 0) & 0x100000
    assert meshes[int(trigger.get("shapeId"))].attachments[0].flags == 2

for y, inner in ((4.23, (1.5, 3.08)), (8.51, (2.3, 2.3))):
    side = np.sign(y-6.37)
    for out, target in zip((-1.65, 6.25), inner):
        direction = np.sign(target-out)
        a = np.array([out+direction*.045, y+side*.139, 1.27])
        b = np.array([target-direction*.045, y+side*.139, 2.82])
        assert all(contains(solids["storeDiagonal"], a+t*(b-a)) for t in (.12, .5, .88))
for x in (-12.4, -6.10):
    side = np.sign(x+9.25)
    for rise in (-1, 1):
        plane = x+side*(.163+(.028 if rise == 1 else 0))
        a = np.array([plane, 5.79+rise*2.11, .44])
        b = np.array([plane, 5.79-rise*2.11, 6.36])
        assert all(contains(solids["sideDiagonal"], a+t*(b-a)) for t in (.12, .5, .88))
    assert not contains(all_solids, (x+side*.163, 5.79, 1.1))
for x in (-5, -2, 0, 2, 5):
    for y in (0., 1., 2.):
        assert contains(solids["tubFloor"], (x, y, .785))
for x in (-5., -2., 1.6, 5.):
    assert not contains(all_solids, (x,.6,1.01))
for x in np.linspace(-11.0, -7.5, 6):
    for y in np.linspace(5.79-9.5, 5.79+9.5, 39):
        for z in (.1, 2.1, 4.2):
            assert not contains(all_solids, (x, y, z)), ("trailer lane", x, y, z)

station = cfg.find("productionPoint")
recipe = station.find("productions/production")
inputs = {i.get("fillType"): int(i.get("amount")) for i in recipe.findall("inputs/input")}
for crops, amount in (("MAIZE SORGHUM", 500), ("WHEAT BARLEY", 250), ("SOYBEAN CANOLA SUNFLOWER", 200),
                      ("POTATO SUGARBEET CARROT PARSNIP BEETROOT", 50)):
    assert sum(inputs[c] for c in crops.split()) == amount
output = recipe.find("outputs/output")
assert output.get("fillType") == "PIGFOOD" and output.get("amount") == "1000"
for path in ("loadingStation", "loadingStation/loadTrigger"):
    assert set(station.find(path).get("fillTypes").split()) == set(inputs) | {"PIGFOOD"}
receivers = {e.get("exactFillRootNode") for e in station.findall("sellingStation/unloadTrigger") if e.get("exactFillRootNode")}
assert receivers == {"exactFillNode", "frontWearReceiver", "rearWearReceiver"}
assert np.isclose(world[mapped["exactFillNode"]][1, 3], .801)
assert {e.get("triggerNode") for e in cfg.findall("ladders/ladder")} == {"storeClimb", "liftClimb"}
assert np.allclose(world[mapped["playerTrigger"]][[0, 2], 3], world[mapped["playerTriggerMarker"]][[0, 2], 3])
assert set(e.get("linkNode") for e in station.findall("sounds/active")) == {"soundNode"}
assert len(station.findall("animationNodes/animationNode")) == 6
streams = [mapped[name] for name in ("feedStream", "returnCropStream")]
for level in root_node.find(".//TransformGroup[@name='visuals']"):
    for name in ("access", "storeAccess"):
        mesh = meshes[int(level.find(f"Shape[@name='{name}']").get("shapeId"))]
        vertices = np.array([(p.x, p.y, p.z) for p in mesh.positions])
        normals = np.array([(p.x, p.y, p.z) for p in mesh.normals])
        faces = np.array([(t.p1 - 1, t.p2 - 1, t.p3 - 1) for t in mesh.triangles])
        triangles = vertices[faces]
        winding = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        agreement = (winding * normals[faces].mean(axis=1)).sum(axis=1)
        assert np.all(agreement >= -1e-8), (level.get("name"), name, agreement.min())
lod_counts = [
    sum(meshes[int(node.get("shapeId"))].triangle_count for node in level)
    for level in root_node.find(".//TransformGroup[@name='visuals']")
]
assert 0 < lod_counts[1] < lod_counts[0], lod_counts
active_count = lod_counts[0] + sum(meshes[int(node.get("shapeId"))].triangle_count for node in streams)
print(f"Passed {desc.findtext('version')} | {counts['0x1034']} solid bodies | {counts['0x8']} tip blockers | "
      f"{len(lift_heights)+len(np.arange(.54,8.9,.298))} rungs | {lod_counts[0]:,} near | "
      f"{lod_counts[1]:,} distant | {active_count:,} near triangles including both streams")
