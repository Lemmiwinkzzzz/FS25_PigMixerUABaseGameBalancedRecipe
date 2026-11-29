"""Fit RLRM's runtime accessories to the staged visual models."""

from collections import defaultdict
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation

from stage_visuals import BASELINE, VANILLA_PACK, baseline_config_path, read_xml, rebase_reference


TEMPLATE_NAMES = {
    'eartags.i3d': 'earTagLeft', 'eartagsright.i3d': 'earTagRight', 'monitor.i3d': 'monitor',
    'bullring.i3d': 'noseRing', 'bumid.i3d': 'bumId', 'sprayedmarker_cattle.i3d': 'marker',
}
CATTLE_CALF = ('earTagLeft', 'monitor', 'earTagRight', 'marker')
CATTLE_ADULT = (*CATTLE_CALF, 'noseRing', 'bumId')
DONOR_TAG_NAMES = ('earTag', 'earTagLeft', 'earTagRight', 'sheepEartag01')


def vector(node, attribute, default):
    return np.array([float(item) for item in node.get(attribute, default).split()])


def transform(node):
    matrix = np.eye(4)
    matrix[:3, 3] = vector(node, 'translation', '0 0 0')
    rotation = Rotation.from_euler('xyz', vector(node, 'rotation', '0 0 0'), degrees=True).as_matrix()
    matrix[:3, :3] = rotation * vector(node, 'scale', '1 1 1')
    return matrix


class Rig:
    def __init__(self, xml):
        self.xml = xml
        self.scene = xml.find('Scene')
        self.parent = {child: node for node in self.scene.iter() for child in node}
        self.nodes = defaultdict(list)
        self.attachments = {}
        files = {node.get('fileId'): Path(node.get('filename')).name.lower() for node in xml.findall('Files/File')}
        for node in self.scene.iter():
            self.nodes[node.get('name')].append(node)
            key = TEMPLATE_NAMES.get(files.get(node.get('referenceId')))
            if key is not None:
                if key in self.attachments:
                    raise ValueError(f'Duplicate accessory {key} in donor rig')
                self.attachments[key] = node

    def find(self, *aliases):
        for name in aliases:
            if name in self.nodes:
                node, = self.nodes[name]
                return node
        raise ValueError(f'No unique node among {aliases}')

    def world(self, node):
        local = transform(node)
        parent = self.parent.get(node)
        return local if parent is None else self.world(parent) @ local


def placement(key, bone, matrix):
    scale = np.linalg.norm(matrix[:3, :3], axis=0)
    rotation = Rotation.from_matrix(matrix[:3, :3] / scale).as_euler('xyz', degrees=True)
    return {'key': key, 'bone': bone, 't': matrix[:3, 3].tolist(), 'r': rotation.tolist(), 's': scale.tolist()}


def baked(donor, key):
    node = donor.attachments[key]
    bone = donor.parent[node].attrib['name']
    donor.find(bone)
    return placement(key, bone, transform(node))


def fallback_highland_rump(donor):
    # The DLC's core RLRM placement applies to the donor's original spine joint.
    bone = 'cow_spine_skin_jnt_01'
    donor.find(bone)
    return {'key': 'bumId', 'bone': bone, 't': [-0.207106, 0.0704122, 0.0423419],
            'r': [-179.669, -3.87791, -177.846], 's': [1, 1, 1]}


def fit_vanilla(donor, original, key):
    original_node = original.attachments[key]
    left = donor.find('earTagLeft', 'earTag', 'sheepEartag01')
    left_pos = donor.world(left)[:3, 3]
    original_left_pos = original.world(original.attachments['earTagLeft'])[:3, 3]
    original_world = original.world(original_node)
    if key in ('earTagLeft', 'monitor'):
        bone = donor.parent[left]
        old_bone = original.parent[original.attachments['earTagLeft']]
        donor_origin, original_origin = left_pos, original_left_pos
    elif key == 'earTagRight':
        if 'earTagRight' in donor.nodes:
            right = donor.find('earTagRight')
            bone = donor.parent[right]
            donor_origin = donor.world(right)[:3, 3]
        else:
            bone = donor.find('Ear.R')
            donor_origin = left_pos * np.array([-1, 1, 1])
        old_bone = original.parent[original_node]
        original_origin = original_world[:3, 3].copy()
    elif key == 'noseRing':
        bone = donor.find('head')
        old_bone = original.parent[original_node]
        donor_origin, original_origin = donor.world(bone)[:3, 3], original.world(old_bone)[:3, 3]
    else:
        bone = donor.find('Spine_05')
        old_bone = original.parent[original_node]
        donor_origin, original_origin = donor.world(bone)[:3, 3], original.world(old_bone)[:3, 3]

    # Compare the floor-relative height of the matched anchors. Keep the original
    # attachment's animal-space orientation even when donor joint axes differ.
    ratio = donor.world(bone)[1, 3] / original.world(old_bone)[1, 3]
    if not 0.4 < ratio < 2.5:
        raise ValueError(f'Unexpected accessory scale ratio {ratio} for {key}')
    original_world[:3, 3] = donor_origin + (original_world[:3, 3] - original_origin) * ratio
    original_world[:3, :3] *= ratio
    name = bone.attrib['name']
    donor.find(name)
    return placement(key, name, np.linalg.solve(donor.world(bone), original_world))


def lua_text(placements):
    def tuple_text(values):
        return '{ ' + ', '.join(f'{number:.7g}' for number in values) + ' }'

    lines = ['RLRMMaleAccessoryPlacements = {']
    for path, models in sorted(placements.items()):
        lines.append(f'    [{json.dumps(path)}] = {{')
        for index, model in sorted(models.items()):
            lines.append(f'        [{index}] = {{')
            for item in model:
                parts = [f'{key} = {json.dumps(item[key])}' for key in ('key', 'bone')]
                parts.extend(f'{key} = {tuple_text(item[key])}' for key in ('t', 'r', 's'))
                lines.append('            { ' + ', '.join(parts) + ' },')
            lines.append('        },')
        lines.append('    },')
    return '\n'.join([*lines, '}', ''])


def bind_accessories(staging, baseline_archive):
    bindings = json.loads((staging / 'bindings.json').read_text(encoding='utf-8'))
    baseline = read_xml(baseline_archive, 'xml/animals.xml')
    donor_rigs = {}
    base_rigs = {}
    placements = defaultdict(dict)
    for row in bindings:
        donor_path = row['model']
        if donor_path not in donor_rigs:
            donor_rigs[donor_path] = Rig(ET.parse(staging / donor_path).getroot())
        donor = donor_rigs[donor_path]
        species = baseline.find(f"animal[@type='{row['type']}']")
        subtype = species.find(f"subType[@subType='{row['subtype']}']")
        age = int(row['min_age'])
        original_stage = subtype.find(f"visuals/visual[@minAge='{age}']")
        requirements = [key for key in TEMPLATE_NAMES.values() if key in original_stage.attrib]
        if subtype.get('breed') == 'BRAHMAN':
            requirements = CATTLE_ADULT if age >= 12 else CATTLE_CALF
        if subtype.get('breed') == 'HIGHLAND' and age >= 12:
            requirements = CATTLE_ADULT

        original = None
        if row['donor'] == VANILLA_PACK:
            config_path = baseline_config_path(species)
            models = read_xml(baseline_archive, config_path).findall('animals/animal')
            base_model = models[int(original_stage.attrib['visualAnimalIndex']) - 1]
            path = rebase_reference(base_model.find('assets').get('filename'), BASELINE, config_path, baseline_archive)
            member = path.split('/', 2)[2]
            if member not in base_rigs:
                base_rigs[member] = Rig(read_xml(baseline_archive, member))
            original = base_rigs[member]

        model_placements = []
        for key in requirements:
            try:
                if original is not None:
                    item = fit_vanilla(donor, original, key)
                elif key == 'bumId' and subtype.get('breed') == 'HIGHLAND':
                    item = fallback_highland_rump(donor)
                else:
                    item = baked(donor, key)
            except (ValueError, KeyError) as error:
                raise ValueError(f"{row['subtype']} age {age} accessory {key}") from error
            model_placements.append(item)
        placements[donor_path][row['model_index']] = model_placements

    for path, donor in donor_rigs.items():
        # Keep hierarchy and skin bindings stable. The pack uses RLRM's scaled
        # accessory templates at these positions instead of the donor meshes.
        for node in donor.scene.iter():
            if node in donor.attachments.values() or node.get('name') in DONOR_TAG_NAMES:
                node.set('visibility', 'false')
        ET.ElementTree(donor.xml).write(staging / path, encoding='utf-8', xml_declaration=True)

    return lua_text(placements), sum(len(slots) for slots in placements.values()), sum(
        len(items) for slots in placements.values() for items in slots.values())
