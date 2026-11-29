"""Use the stock RLRM accessory rigs at the donor pig's ear anchors."""

import json
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation


ACCESSORIES = {'eartags.i3d': 'earTagLeft', 'eartagsright.i3d': 'earTagRight', 'monitor.i3d': 'monitor'}


def vector(node, name, default):
    return np.fromstring(node.get(name, default), sep=' ')


def scene_transforms(root):
    parents = {}
    transforms = {root: np.eye(4)}
    for parent in root.iter():
        for child in parent:
            parents[child] = parent
            matrix = np.eye(4)
            matrix[:3, :3] = Rotation.from_euler('xyz', vector(child, 'rotation', '0 0 0'), degrees=True).as_matrix()
            matrix[:3, :3] *= vector(child, 'scale', '1 1 1')
            matrix[:3, 3] = vector(child, 'translation', '0 0 0')
            transforms[child] = transforms[parent] @ matrix
    return parents, transforms


def stock_anchors(model):
    files = {
        f.attrib['fileId']: ACCESSORIES.get(PurePosixPath(f.attrib['filename']).name.lower())
        for f in model.findall('./Files/File')
    }
    anchors = {}
    for node in model.find('Scene').iter():
        key = files.get(node.get('referenceId'))
        if key is not None:
            if key in anchors:
                raise ValueError(f'Duplicate stock attachment {key}')
            anchors[key] = node
    if set(anchors) != set(ACCESSORIES.values()):
        raise ValueError(f'Unexpected stock pig accessories: {sorted(anchors)}')
    return anchors


def lua_vector(values):
    return '{ ' + ', '.join(f'{value:.7g}' for value in values) + ' }'


def placement(key, bone, matrix):
    scale = np.linalg.norm(matrix[:3, :3], axis=0)
    rotation = Rotation.from_matrix(matrix[:3, :3] / scale).as_euler('xyz', degrees=True)
    return (f'        {{ key = "{key}", bone = {json.dumps(bone)}, t = {lua_vector(matrix[:3, 3])}, '
            f'r = {lua_vector(rotation)}, s = {lua_vector(scale)} }},')


def fit_accessories(pack, rig_sources):
    lines = ['-- Generated from the pinned RLRM and Animal Package archives.', 'MalePigAccessoryPlacements = {']
    for filename, stock_filename in sorted(rig_sources.items()):
        stock = ET.parse(pack / stock_filename).getroot()
        donor = ET.parse(pack / filename).getroot()
        anchors = stock_anchors(stock)
        stock_parents, stock_world = scene_transforms(stock.find('Scene'))
        donor_scene = donor.find('Scene')
        donor_parents, donor_world = scene_transforms(donor_scene)
        left, = donor_scene.findall('.//*[@name="sheepEartag01"]')
        right, = donor_scene.findall('.//*[@name="earTagRight"]')
        lines.append(f'    [{json.dumps(filename)}] = {{')
        for key, original in anchors.items():
            is_right = key == 'earTagRight'
            reference = right if is_right else left
            old_reference = anchors['earTagRight' if is_right else 'earTagLeft']
            bone = donor_parents[reference]
            bone_name = bone.attrib['name']
            if len(donor_scene.findall(f'.//*[@name="{bone_name}"]')) != 1:
                raise ValueError(f'{filename}: ambiguous attachment bone {bone_name}')
            ratio = donor_world[bone][1, 3] / stock_world[stock_parents[old_reference]][1, 3]
            if not 0.4 < ratio < 2.5:
                raise ValueError(f'{filename}: unexpected attachment scale {ratio}')
            transform = stock_world[original].copy()
            displacement = transform[:3, 3] - stock_world[old_reference][:3, 3]
            transform[:3, 3] = donor_world[reference][:3, 3] + displacement * ratio
            transform[:3, :3] *= ratio
            lines.append(placement(key, bone_name, np.linalg.solve(donor_world[bone], transform)))
        lines.append('    },')
        # Retain the donor's rig and mesh. Hide the static tags in the pen model.
        left.set('visibility', 'false')
        right.set('visibility', 'false')
        ET.ElementTree(donor).write(pack / filename, encoding='utf-8', xml_declaration=True)
    scripts = pack / 'scripts'
    scripts.mkdir()
    (scripts / 'PigAccessoryPlacements.lua').write_text('\n'.join([*lines, '}', '']), encoding='utf-8')
