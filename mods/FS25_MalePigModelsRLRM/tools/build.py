#!/usr/bin/env python3
"""Assemble the pig-only native RLRM Animal Pack in a private output directory."""

import argparse
from copy import deepcopy
from hashlib import file_digest
from pathlib import Path, PurePosixPath
import posixpath
from shutil import copyfile, copyfileobj
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from accessories import fit_accessories


MOD = Path(__file__).resolve().parents[1]
RLRM_SHA = '73645c892fc37049d9d97840a55c8c78ce1627defd50fd85360ce19b27fcf15f'
DONOR_SHA = '3edd84a8d0c187180c3462f9055c20d1e7385566dbb0a27913f5e426b8a1d217'
DONOR_CONFIG = 'animals/domesticated/pig/husbandryAnimalsPig.xml'
GAME_PATHS = ('$data/', '$dataS/')
CONFIG_ASSET_ATTRIBUTES = ('filename', 'filenamePosed', 'animation')
VISUAL_AGES = (0, 3, 6)
COAT_ATLASES = (
    'pigs_FM_GS0102_diffuse.dds',
    'pigs_F_GS0304_diffuse.dds',
    'pigs_M_GS0304_diffuse.dds',
)
BREED_SOURCES = {'LANDRACE': 'LANDRACE', 'BERKSHIRE': 'BERKSHIRE', 'BLACK_PIED': 'LANDRACE'}


def open_verified(path, checksum, version):
    with path.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != checksum:
            raise ValueError(f'{path.name} does not match the pinned version {version}')
    archive = ZipFile(path)
    try:
        if read_xml(archive, 'modDesc.xml').findtext('version') != version:
            raise ValueError(f'Unexpected version in {path.name}')
    except Exception:
        archive.close()
        raise
    return archive


def read_xml(archive, name):
    return ET.fromstring(archive.read(name))


def write_xml(root, file):
    ET.indent(root, space='    ')
    ET.ElementTree(root).write(file, encoding='utf-8', xml_declaration=True)


def relative_member(archive, config, reference):
    parent = PurePosixPath(config).parent
    candidates = {reference, posixpath.normpath(str(parent / reference))}
    found = candidates & archive.NameToInfo.keys()
    if len(found) != 1:
        raise ValueError(f'{config}: cannot resolve path {reference}')
    return found.pop()


def rebase_nodes(xml, archive, config, folder):
    for node in xml.iter():
        for key in CONFIG_ASSET_ATTRIBUTES:
            reference = node.get(key)
            if reference is not None and not reference.startswith(GAME_PATHS):
                node.set(key, f'{folder}/{relative_member(archive, config, reference)}')


def stage_references(pack, config, archives):
    pending = {
        value for node in config.iter() for key, value in node.attrib.items()
        if key in CONFIG_ASSET_ATTRIBUTES and not value.startswith(GAME_PATHS)
    }
    written = set()
    while pending:
        relative = pending.pop()
        if relative in written:
            continue
        folder, member = relative.split('/', 1)
        if not member or member.startswith(('/', '../')) or '\\' in member or posixpath.normpath(member) != member:
            raise ValueError(f'Unsafe asset path {relative}')
        archive = archives[folder]
        dest = pack / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = archive.read(member)
        written.add(relative)

        if dest.suffix.lower() == '.i3d':
            model = ET.fromstring(data)
            changed = False
            refs = [(node, 'filename') for node in model.findall('./Files/File')]
            refs += [(node, 'externalShapesFile') for node in model.findall('Shapes') if node.get('externalShapesFile')]
            refs += [(node, 'externalAnimFile') for node in model.findall('Animation') if node.get('externalAnimFile')]
            for node, attr in refs:
                ref = node.attrib[attr]
                if ref.startswith(GAME_PATHS):
                    continue
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(member), ref))
                if resolved not in archive.NameToInfo and PurePosixPath(ref).suffix.lower() in ('.png', '.tga'):
                    ref = str(PurePosixPath(ref).with_suffix('.dds'))
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(member), ref))
                    node.set(attr, ref)
                    changed = True
                if resolved not in archive.NameToInfo:
                    raise ValueError(f'{relative}: missing asset {ref}')
                pending.add(f'{folder}/{resolved}')
            if changed:
                write_xml(model, dest)
                continue
        elif dest.suffix.lower() == '.xml':
            # Locomotion XML resolves its animation XML relative to its own directory.
            for node in ET.fromstring(data).iter():
                for key in CONFIG_ASSET_ATTRIBUTES:
                    ref = node.get(key)
                    if ref is None or ref.startswith(GAME_PATHS):
                        continue
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(member), ref))
                    if resolved not in archive.NameToInfo:
                        raise ValueError(f'{relative}: missing asset {ref}')
                    pending.add(f'{folder}/{resolved}')
        dest.write_bytes(data)
    return len(written)


def build_configs(baseline, donor):
    pigs = read_xml(baseline, 'xml/animals.xml').find('animal[@type="PIG"]')
    base_config = pigs.findtext('configFilename').strip()
    config = read_xml(baseline, base_config)
    stock = config.find('animals')
    stock_rows = stock.findall('animal')
    rebase_nodes(config, baseline, base_config, 'rlrm')

    src_subtypes = read_xml(donor, 'xmls/animals/pig.xml')
    src_models = read_xml(donor, DONOR_CONFIG).findall('./animals/animal')
    overlay = ET.Element('animals')
    configs = ET.SubElement(overlay, 'configOverrides')
    ET.SubElement(configs, 'override', type='PIG', configFilename='pig-models.xml')
    overrides = ET.SubElement(overlay, 'animal', type='PIG')
    picked_models = {}
    rig_sources = {}
    count = 0

    for subtype in pigs.findall('subType'):
        name = subtype.attrib['subType']
        sex = 'SOW' if subtype.attrib['gender'] == 'female' else 'BOAR'
        breed = subtype.attrib['breed']
        model_source = src_subtypes.find(f'.//subType[@subType="{sex}_{BREED_SOURCES[breed]}"]')
        stages = subtype.findall('./visuals/visual')
        if tuple(int(v.attrib['minAge']) for v in stages) != VISUAL_AGES:
            raise ValueError(f'{name}: unexpected RLRM visual ages')

        out = ET.SubElement(ET.SubElement(overrides, 'subType', subType=name), 'visuals')
        for stage in stages:
            age = stage.attrib['minAge']
            stock_row = stock_rows[int(stage.attrib['visualAnimalIndex']) - 1]
            source = model_source.find(f'./visuals/visual[@minAge="{age}"]')
            donor_index = int(source.attrib['visualAnimalIndex'])
            # Breed coats can share a model slot when the stock behavior settings also agree.
            row_key = (
                donor_index,
                tuple(sorted(stock_row.attrib.items())),
                tuple(ET.tostring(n) for n in stock_row if n.tag not in ('assets', 'locomotion')),
            )
            if row_key not in picked_models:
                donor_row = src_models[donor_index - 1]
                model = deepcopy(stock_row)
                for tag in ('assets', 'locomotion'):
                    node = deepcopy(donor_row.find(tag))
                    rebase_nodes(node, donor, DONOR_CONFIG, 'donor')
                    at = list(model).index(model.find(tag))
                    model.remove(model[at])
                    model.insert(at, node)
                asset = model.find('assets')
                texture_tiles = asset.findall('texture')
                tiles = [(int(t.attrib['tileUIndex']), int(t.attrib['tileVIndex'])) for t in texture_tiles]
                if tiles != [(u, v) for v in range(3) for u in range(2)] or any(
                    (t.attrib['numTilesU'], t.attrib['numTilesV']) != ('2', '4') for t in texture_tiles
                ):
                    raise ValueError('Unexpected pig texture atlas layout')
                for column in range(2):
                    ET.SubElement(asset, 'texture', multi='true', tileUIndex=str(column), tileVIndex='3',
                                  numTilesU='2', numTilesV='4', mirrorV='false')
                # RLRM reads model indices from document order, starting at one.
                final_index = len(stock.findall('animal')) + 1
                if 'visualAnimalIndex' in model.attrib:
                    model.set('visualAnimalIndex', str(final_index))
                stock.append(model)
                picked_models[row_key] = final_index
                reference = stock_row.find('assets').attrib['filename']
                if rig_sources.setdefault(asset.attrib['filename'], reference) != reference:
                    raise ValueError(f'{name} at {age} months uses an incompatible accessory rig')

            final_index = picked_models[row_key]
            old_count = len(stage.findall('./textureIndexes/value')) or len(stock_row.findall('./assets/texture'))
            textures = [int(n.text) for n in source.findall('./textureIndexes/value')]
            if breed == 'BLACK_PIED':
                textures = [7, 8]
            # Existing save files store the ordinal in the filtered list. Retain its length.
            if old_count < 1 or old_count > len(textures):
                raise ValueError(f'{name} at {age} months has no compatible coat selection')
            visual = ET.SubElement(out, 'visual', minAge=age, visualAnimalIndex=str(final_index))
            values = ET.SubElement(visual, 'textureIndexes')
            for index in textures[:old_count]:
                ET.SubElement(values, 'value').text = str(index)
            count += 1

    total = len(stock.findall('animal'))
    if total > 32 or len(rig_sources) != 6 or count != 18:
        raise ValueError(f'Unexpected pig model allocation ({total} slots, {count} assignments)')
    return config, overlay, rig_sources, count, total


def copy_coats(pack, directory):
    target = pack / 'donor/animals/domesticated/pig/textures'
    for name in COAT_ATLASES:
        original = (target / name).read_bytes()
        updated = (directory / name).read_bytes()
        if updated[:128] != original[:128] or len(updated) != len(original) or updated == original:
            raise ValueError(f'{name}: expected a modified atlas in the donor format')
        (target / name).write_bytes(updated)


def assemble(baseline, donor, output, coats):
    if output.name != MOD.name + '.zip':
        raise ValueError(f'Archive must be named {MOD.name}.zip')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='male-pig-models-') as tmp:
        pack = Path(tmp)
        config, overlay, rigs, stages, slots = build_configs(baseline, donor)
        count = stage_references(pack, config, {'rlrm': baseline, 'donor': donor})
        copy_coats(pack, coats)
        fit_accessories(pack, rigs)
        write_xml(config, pack / 'pig-models.xml')
        write_xml(overlay, pack / 'animals.xml')
        (pack / 'LICENSE.RLRM.txt').write_bytes(baseline.read('LICENSE'))
        for file in ('modDesc.xml', 'rlrm_pack.xml', 'icon_MalePigModelsRLRM.dds', 'scripts/PigAccessories.lua'):
            copyfile(MOD / file, pack / file)

        # Finish and verify the ZIP before exposing its final filename.
        with TemporaryDirectory(dir=output.parent, prefix='.male-pig-build-') as staging:
            candidate = Path(staging, output.name)
            with ZipFile(candidate, 'w') as archive:
                for path in sorted(pack.rglob('*')):
                    if path.is_file():
                        info = ZipInfo(path.relative_to(pack).as_posix())
                        info.compress_type = ZIP_DEFLATED
                        with path.open('rb') as source, archive.open(info, 'w') as sink:
                            copyfileobj(source, sink)
            with ZipFile(candidate) as archive:
                if archive.testzip() is not None:
                    raise ValueError('Built ZIP failed CRC verification')
            # Hard-link publication refuses to replace an existing build.
            output.hardlink_to(candidate)
    with output.open('rb') as stream:
        checksum = file_digest(stream, 'sha256').hexdigest()
    print(f'{stages} visual assignments, {slots} pig slots, {count} staged assets')
    print(f'{output.name}: {output.stat().st_size:,} bytes, SHA-256 {checksum}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rlrm_zip', type=Path)
    parser.add_argument('animal_package_zip', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--black-pied-atlases', type=Path, required=True, help='Private output from make_black_pied.py')
    args = parser.parse_args()
    with open_verified(args.rlrm_zip, RLRM_SHA, '1.4.2.0') as rlrm, \
         open_verified(args.animal_package_zip, DONOR_SHA, '1.0.2.1') as donor:
        assemble(rlrm, donor, args.output, args.black_pied_atlases)


if __name__ == '__main__':
    main()
