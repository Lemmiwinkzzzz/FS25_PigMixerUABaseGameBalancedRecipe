#!/usr/bin/env python3
"""Audit inherited RLRM accessory paths against the staged I3D scene trees."""

import argparse
from collections import Counter
from contextlib import ExitStack
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

from stage_visuals import BASELINE, GAME_PREFIXES, baseline_config_path, open_sources, read_xml, rebase_reference


ACCESSORIES = ('marker', 'monitor', 'earTagLeft', 'earTagRight', 'noseRing', 'bumId')


def scene_node(root, indexes):
    for index in indexes:
        if int(index) >= len(root):
            return None
        root = root[int(index)]
    return root


def audit(baseline, archive, staging):
    overlays = ET.parse(staging / 'animals.xml')
    for overlay in overlays.findall('animal'):
        animal_type = overlay.attrib['type']
        species = baseline.find(f'./animal[@type="{animal_type}"]')
        config_path = baseline_config_path(species)
        original_models = read_xml(archive, config_path).findall('./animals/animal')
        staged_models = ET.parse(staging / f'{animal_type.lower()}-models.xml').findall('./animals/animal')
        for subtype in overlay.findall('subType'):
            subtype_id = subtype.attrib['subType']
            original = species.find(f'./subType[@subType="{subtype_id}"]')
            for visual in subtype.findall('./visuals/visual'):
                age = visual.attrib['minAge']
                old = original.find(f'./visuals/visual[@minAge="{age}"]')
                old_path = original_models[int(old.attrib['visualAnimalIndex']) - 1].find('assets').attrib['filename']
                new_path = staged_models[int(visual.attrib['visualAnimalIndex']) - 1].find('assets').attrib['filename']
                if old_path.startswith(GAME_PREFIXES) or new_path.startswith(GAME_PREFIXES):
                    yield subtype_id, age, '', '', '', '', '', 'External game model'
                    continue
                old_asset = rebase_reference(old_path, BASELINE, config_path, archive)
                old_scene = read_xml(archive, old_asset.split('/', 2)[2]).find('Scene')
                new_scene = ET.parse(staging / new_path).find('Scene')
                donor_names = Counter(node.get('name') for node in new_scene.iter())
                for key in ACCESSORIES:
                    path = old.get(key)
                    if path is None:
                        continue
                    indexes = path.split('|')
                    anchor = scene_node(old_scene, indexes[:-1])
                    old_node = scene_node(old_scene, indexes)
                    new_node = scene_node(new_scene, indexes)
                    old_name = old_node.get('name') if old_node is not None else None
                    new_name = new_node.get('name') if new_node is not None else None
                    anchor_name = anchor.get('name') if anchor is not None else None
                    if old_name is None:
                        status = 'Baseline path could not be resolved'
                    elif old_name == new_name:
                        status = 'Same node name'
                    else:
                        status = 'Donor path differs'
                    yield subtype_id, age, key, path, old_name, new_name, donor_names[anchor_name], status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('staging', type=Path)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    with ExitStack() as stack:
        archives = open_sources(args.archives, stack)
        source = archives[BASELINE]
        baseline = read_xml(source, 'xml/animals.xml')
        rows = list(audit(baseline, source, args.staging))
        with args.report.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(('Subtype', 'Age', 'Accessory', 'Path', 'Baseline node', 'Donor node',
                             'Same anchor name in donor', 'Status'))
            writer.writerows(rows)
        for status, count in sorted(Counter(row[-1] for row in rows).items()):
            print(f'{status}: {count}')


if __name__ == '__main__':
    main()
