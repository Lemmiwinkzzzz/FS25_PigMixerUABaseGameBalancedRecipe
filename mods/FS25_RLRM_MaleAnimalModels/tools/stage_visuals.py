#!/usr/bin/env python3
"""Verify the CO-01 source archives and stage matched RLRM model definitions."""

import argparse
from contextlib import ExitStack
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import posixpath
import shutil
from xml.etree import ElementTree as ET
from zipfile import ZipFile

BASELINE = 'FS25_RealisticLivestockRM'
VANILLA_PACK = 'FS25_AnimalPackage_vanillaEdition'
COW_PACK = 'FS25_CowBreedsRLRM'
SHEEP_PACK = 'FS25_SheepBreedsRLRM'
PIG_TEXTURE_PACK = 'FS22_EnhancedAnimalSystem'

SOURCES = {
    BASELINE: ('1.4.2.0', '73645c892fc37049d9d97840a55c8c78ce1627defd50fd85360ce19b27fcf15f'),
    VANILLA_PACK: ('1.0.2.1', '3edd84a8d0c187180c3462f9055c20d1e7385566dbb0a27913f5e426b8a1d217'),
    COW_PACK: ('1.2.0.0', 'dd19772975e6af741e35271b1ac80773db2c71fe1505deb369efc8bb25853c92'),
    SHEEP_PACK: ('0.2.0.0', '6a0749bb2210e8353e5af90427ef73157c9580076574ecc2752b422fa197ce07'),
    PIG_TEXTURE_PACK: ('2.2.1.2', 'cde3e5b686ea2b758e1b317fa668e83f9855a5194afdf99cc346c8be8b428869'),
}

VANILLA_PAIRS = {
    'COW': {
        'SWISS_BROWN': ('COW_BROWNSWISS', 'BULL_BROWNSWISS'),
        'HOLSTEIN': ('COW_HOLSTEIN', 'BULL_HOLSTEIN'),
        'ANGUS': ('COW_ANGUS', 'BULL_ANGUS'),
        'LIMOUSIN': ('COW_LIMOUSIN', 'BULL_LIMOUSIN'),
    },
    'PIG': {
        'LANDRACE': ('SOW_LANDRACE', 'BOAR_LANDRACE'),
        'BERKSHIRE': ('SOW_BERKSHIRE', 'BOAR_BERKSHIRE'),
    },
    'SHEEP': {'GOAT': ('DOE_THURINGIAN', 'BUCK_THURINGIAN')},
}
VANILLA_CONFIG = {
    'COW': ('cow', 'animals/domesticated/cattle/husbandryAnimalsCattle.xml'),
    'PIG': ('pig', 'animals/domesticated/pig/husbandryAnimalsPig.xml'),
    'SHEEP': ('sheep', 'animals/domesticated/sheep/husbandryAnimalsSheep.xml'),
}
STAGE_SELECTION = {'COW': (0, 1, 2, 3), 'PIG': (0, 1, 2), 'SHEEP': (0, 1, 2)}
COW_VARIANTS = {'HEREFORD', 'HIGHLAND', 'BRAHMAN', 'WATER_BUFFALO'}
RAM_VARIANTS = {'LANDRACE', 'STEINSCHAF', 'SWISS_MOUNTAIN', 'BLACK_WELSH'}
BLACK_PIED_ATLASES = (
    'pigs_FM_GS0102_diffuse.dds', 'pigs_F_GS0304_diffuse.dds', 'pigs_M_GS0304_diffuse.dds',
)
GAME_PREFIXES = ('$data/', '$dataS/', '$pdlcdir$')


def read_xml(archive, member):
    return ET.fromstring(archive.read(member))


def open_sources(directory, stack):
    archives = {}
    for name, (version, digest) in SOURCES.items():
        path = directory / (name + '.zip')
        with path.open('rb') as stream:
            if file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError(f'{path.name} differs from the audited {version} archive')

        archive = stack.enter_context(ZipFile(path))
        if archive.testzip() is not None or read_xml(archive, 'modDesc.xml').findtext('version') != version:
            raise ValueError(f'{path.name} failed the version or ZIP integrity check')
        archives[name] = archive
    return archives


def rebase_reference(reference, source, config_path, archive):
    if reference.startswith(GAME_PREFIXES):
        return reference

    root_relative = PurePosixPath(reference)
    config_relative = PurePosixPath(config_path).parent / root_relative
    paths = {path for path in (str(root_relative), str(config_relative)) if path in archive.NameToInfo}
    if len(paths) != 1:
        raise ValueError(f'{source}:{config_path} has an unresolved or ambiguous path {reference}')
    return f'assets/{source}/{paths.pop()}'


def rebase_model(model, source, config_path, archive):
    for child in model.iter():
        for attribute in ('filename', 'filenamePosed', 'animation'):
            if attribute in child.attrib:
                child.set(attribute, rebase_reference(child.get(attribute), source, config_path, archive))


def baseline_config_path(species):
    path = species.findtext('configFilename')
    path = path.strip() if path is not None else ''
    return path.removeprefix(f'$moddir${BASELINE}/')


def get_donor_stages(subtype, animal_type, baseline_stages, archives, black_pied):
    breed = subtype.attrib['breed']
    subtype_id = subtype.attrib['subType']
    if animal_type == 'COW' and breed in COW_VARIANTS:
        source, config_path = COW_PACK, 'models/cow/animals.xml'
        donor_root = read_xml(archives[source], 'animals.xml')
        donor_type = donor_root.find(f'./animal/subType[@subType="{subtype_id}"]')
        return source, config_path, subtype_id, 'cattle body selection', donor_type.findall('./visuals/visual')

    if animal_type == 'SHEEP' and breed in RAM_VARIANTS:
        # The first twelve donor model slots are the four RLRM sheep breeds in baseline order.
        return SHEEP_PACK, 'models/sheep/animals.xml', subtype_id, 'ram anatomy', baseline_stages

    if animal_type == 'PIG' and breed == 'BLACK_PIED' and black_pied:
        pair = VANILLA_PAIRS['PIG']['LANDRACE']
    else:
        pair = VANILLA_PAIRS[animal_type].get(breed)
    if pair is None:
        return None

    donor_id = pair[('female', 'male').index(subtype.attrib['gender'])]
    donor_file, config_path = VANILLA_CONFIG[animal_type]
    donor_root = read_xml(archives[VANILLA_PACK], f'xmls/animals/{donor_file}.xml')
    donor_type = donor_root.find(f'.//subType[@subType="{donor_id}"]')
    donor_stages = donor_type.findall('./visuals/visual')
    return VANILLA_PACK, config_path, donor_id, None, [donor_stages[i] for i in STAGE_SELECTION[animal_type]]


def stage_species(species, archives, overrides, black_pied):
    animal_type = species.attrib['type']
    original_path = baseline_config_path(species)
    model_config = read_xml(archives[BASELINE], original_path)
    model_container = model_config.find('animals')
    original_models = model_container.findall('animal')
    rebase_model(model_config, BASELINE, original_path, archives[BASELINE])

    output_path = f'{animal_type.lower()}-models.xml'
    ET.SubElement(overrides.find('configOverrides'), 'override', type=animal_type, configFilename=output_path)
    output_species = ET.SubElement(overrides, 'animal', type=animal_type)
    bindings = []

    for subtype in species.findall('subType'):
        baseline_stages = subtype.findall('./visuals/visual')
        selected = get_donor_stages(subtype, animal_type, baseline_stages, archives, black_pied)
        if selected is None:
            continue
        source, donor_config_path, donor_id, runtime, donor_stages = selected
        donor_models = read_xml(archives[source], donor_config_path).find('animals').findall('animal')
        subtype_id = subtype.attrib['subType']
        output_visuals = ET.SubElement(ET.SubElement(output_species, 'subType', subType=subtype_id), 'visuals')
        for baseline_stage, donor_stage in zip(baseline_stages, donor_stages, strict=True):
            donor_model = donor_models[int(donor_stage.attrib['visualAnimalIndex']) - 1]
            baseline_model = original_models[int(baseline_stage.attrib['visualAnimalIndex']) - 1]
            model = deepcopy(baseline_model)
            donor_assets = deepcopy(donor_model.find('assets'))
            rebase_model(donor_assets, source, donor_config_path, archives[source])
            new_coats = animal_type == 'PIG' and subtype.get('breed') == 'BLACK_PIED'
            if new_coats:
                if len(donor_assets.findall('texture')) != 6:
                    raise ValueError(f'Unexpected Black Pied model atlas for {subtype_id}')
                for tile_u in range(2):
                    ET.SubElement(donor_assets, 'texture', multi='true', tileUIndex=str(tile_u), tileVIndex='3',
                                  numTilesU='2', numTilesV='4', mirrorV='false')
            old_assets = model.find('assets')
            position = list(model).index(old_assets)
            model.remove(old_assets)
            model.insert(position, donor_assets)
            donor_locomotion = deepcopy(donor_model.find('locomotion'))
            rebase_model(donor_locomotion, source, donor_config_path, archives[source])
            old_locomotion = model.find('locomotion')
            position = list(model).index(old_locomotion)
            model.remove(old_locomotion)
            model.insert(position, donor_locomotion)
            model_index = len(model_container.findall('animal')) + 1
            if 'visualAnimalIndex' in model.attrib:
                model.set('visualAnimalIndex', str(model_index))
            model_container.append(model)

            visual = ET.SubElement(output_visuals, 'visual', minAge=baseline_stage.attrib['minAge'], visualAnimalIndex=str(model_index))
            texture_values = donor_stage.find('textureIndexes')
            if new_coats:
                texture_values = ET.fromstring('<textureIndexes><value>7</value><value>8</value></textureIndexes>')
            if texture_values is not None:
                for value in texture_values.findall('value'):
                    if not 1 <= int(value.text) <= len(donor_assets.findall('texture')):
                        raise ValueError(f'Invalid texture index for {subtype_id}')
                visual.append(deepcopy(texture_values))
            bindings.append({'type': animal_type, 'subtype': subtype_id, 'min_age': baseline_stage.attrib['minAge'],
                             'donor': source, 'donor_subtype': donor_id, 'donor_min_age': donor_stage.attrib['minAge'],
                             'model': donor_assets.attrib['filename'], 'model_index': model_index, 'runtime': runtime})

    return output_path, model_config, bindings


def stage_assets(configs, archives, output):
    pending = set()
    for _, config in configs:
        for node in config.iter():
            for value in node.attrib.values():
                if value.startswith('assets/'):
                    _, source, member = value.split('/', 2)
                    pending.add((source, member))

    copied = set()
    while pending:
        source, member = pending.pop()
        if (source, member) in copied:
            continue
        if member.startswith(('/', '../')) or '\\' in member or posixpath.normpath(member) != member:
            raise ValueError(f'Invalid archive member {source}:{member}')
        archive = archives[source]
        target = output / 'assets' / source / member
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(member) as stream, target.open('wb') as result:
            shutil.copyfileobj(stream, result)
        copied.add((source, member))

        if not member.lower().endswith('.i3d'):
            continue
        model = ET.parse(target).getroot()
        refs = [node.attrib['filename'] for node in model.findall('./Files/File')]
        refs.extend(node.attrib['externalShapesFile'] for node in model.findall('./Shapes') if 'externalShapesFile' in node.attrib)
        for reference in refs:
            if not reference.startswith(GAME_PREFIXES):
                parent = PurePosixPath(member).parent
                resolved = posixpath.normpath(f'{parent}/{reference}')
                # GIANTS exporters can retain the original image extension in I3D
                # when the mod ZIP only contains the engine-optimized DDS.
                if resolved not in archive.NameToInfo and PurePosixPath(resolved).suffix.lower() in {'.png', '.tga'}:
                    resolved = str(PurePosixPath(resolved).with_suffix('.dds'))
                if resolved not in archive.NameToInfo:
                    raise ValueError(f'{source}:{member} references missing file {reference}')
                pending.add((source, resolved))
    return sorted(f'assets/{source}/{member}' for source, member in copied)


def write_xml(element, path):
    ET.indent(element, space='  ')
    ET.ElementTree(element).write(path, encoding='utf-8', xml_declaration=True)


def stage_pig_atlases(staging, private_atlases):
    for filename in BLACK_PIED_ATLASES:
        original = staging / 'assets' / VANILLA_PACK / 'animals' / 'domesticated' / 'pig' / 'textures' / filename
        modified = private_atlases / filename
        with original.open('rb') as old, modified.open('rb') as new:
            if old.read(128) != new.read(128) or original.stat().st_size != modified.stat().st_size:
                raise ValueError(f'Incompatible DDS header or mip payload length for {filename}')
        shutil.copyfile(modified, original)


def verify_staging(baseline, overrides, configs, archives):
    original_types = {species.attrib['type']: species for species in baseline.findall('animal')}
    model_configs = dict(configs)
    coverage = []
    for animal_type, species in original_types.items():
        replacement = overrides.find(f'./animal[@type="{animal_type}"]')
        if replacement is not None:
            if replacement.attrib != {'type': animal_type} or any(node.tag != 'subType' for node in replacement):
                raise ValueError(f'Unexpected animal definition for {animal_type}')
            original_path = baseline_config_path(species)
            original_models = read_xml(archives[BASELINE], original_path)
            rebase_model(original_models, BASELINE, original_path, archives[BASELINE])
            staged_models = deepcopy(model_configs[f'{animal_type.lower()}-models.xml'])
            models = staged_models.find('animals')
            original_count = len(original_models.find('animals').findall('animal'))
            staged_count = len(models.findall('animal'))
            for model in models.findall('animal')[original_count:]:
                models.remove(model)
            if ET.tostring(original_models) != ET.tostring(staged_models):
                raise ValueError(f'Original model slots changed for {animal_type}')

        for subtype in species.findall('subType'):
            subtype_id = subtype.attrib['subType']
            stages = {int(node.attrib['minAge']): node for node in subtype.findall('./visuals/visual')}
            change = None if replacement is None else replacement.find(f'./subType[@subType="{subtype_id}"]')
            new_stages = {}
            if change is not None:
                if change.attrib != {'subType': subtype_id} or [node.tag for node in change] != ['visuals']:
                    raise ValueError(f'Unexpected subtype definition for {subtype_id}')
                for node in change.findall('./visuals/visual'):
                    age = int(node.attrib['minAge'])
                    index = int(node.attrib['visualAnimalIndex'])
                    if (set(node.attrib) != {'minAge', 'visualAnimalIndex'} or age not in stages or age in new_stages
                            or not original_count < index <= staged_count
                            or any(child.tag != 'textureIndexes' for child in node)):
                        raise ValueError(f'Unexpected visual stage for {subtype_id} at {age}')
                    new_stages[age] = node

            for age, stage in stages.items():
                updated = new_stages.get(age, stage)
                coverage.append({'type': animal_type, 'subtype': subtype_id, 'sex': subtype.attrib['gender'],
                                 'breed': subtype.attrib['breed'], 'required_dlc': subtype.get('requiredDLC'),
                                 'min_age': age, 'baseline_index': int(stage.attrib['visualAnimalIndex']),
                                 'staged_index': int(updated.attrib['visualAnimalIndex']),
                                 'textures': [int(value.text) for value in updated.findall('./textureIndexes/value')]})
    if len(overrides.findall('./animal/subType/visuals/visual')) != sum(
            row['baseline_index'] != row['staged_index'] for row in coverage):
        raise ValueError('An override does not match an existing baseline subtype and age')
    return coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path, help='Directory of the five pinned source ZIPs')
    parser.add_argument('output', type=Path, help='New directory for staging XML and mapping evidence')
    parser.add_argument('--stage-assets', action='store_true', help='Copy required files into private local staging')
    parser.add_argument('--black-pied-atlases', type=Path, help='Stage the three locally generated Black Pied atlases')
    args = parser.parse_args()
    if args.black_pied_atlases is not None and not args.stage_assets:
        parser.error('--black-pied-atlases requires --stage-assets')
    with ExitStack() as stack:
        archives = open_sources(args.archives, stack)
        baseline = read_xml(archives[BASELINE], 'xml/animals.xml')
        overrides = ET.Element('animals')
        ET.SubElement(overrides, 'configOverrides')
        configs = []
        bindings = []
        for species in baseline.findall('animal'):
            if species.get('type') in VANILLA_PAIRS:
                path, config, records = stage_species(species, archives, overrides, args.black_pied_atlases is not None)
                configs.append((path, config))
                bindings.extend(records)

        coverage = verify_staging(baseline, overrides, configs, archives)
        args.output.mkdir()
        for path, config in configs:
            write_xml(config, args.output / path)
        write_xml(overrides, args.output / 'animals.xml')
        (args.output / 'bindings.json').write_text(json.dumps(bindings, indent=2) + '\n', encoding='utf-8')
        (args.output / 'coverage.json').write_text(json.dumps(coverage, indent=2) + '\n', encoding='utf-8')
        if args.stage_assets:
            assets = stage_assets(configs, archives, args.output)
            if args.black_pied_atlases is not None:
                stage_pig_atlases(args.output, args.black_pied_atlases)
            (args.output / 'assets.txt').write_text('\n'.join(assets) + '\n', encoding='utf-8')
            print(f'Staged {len(assets)} archive files')
        print(f'Verified five source archives and staged {len(bindings)} visual overrides')


if __name__ == '__main__':
    main()
