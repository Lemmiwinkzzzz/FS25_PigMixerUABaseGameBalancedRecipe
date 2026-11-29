#!/usr/bin/env python3
"""Assemble a private, installable ZIP from the verified CO-01 staging tree."""

import argparse
from hashlib import file_digest
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from PIL import Image, ImageDraw

from bind_accessories import bind_accessories
from stage_visuals import BASELINE, GAME_PREFIXES, SOURCES


MOD_FILENAME = 'FS25_RLRM_MaleAnimalModels.zip'
MODEL_CONFIGS = ('cow-models.xml', 'pig-models.xml', 'sheep-models.xml')
SOURCE_DIR = Path(__file__).resolve().parent.parent


def fix_i3d_paths(pack):
    for path in (pack / 'assets').rglob('*.i3d'):
        document = ET.parse(path)
        changed = False
        for node in document.findall('./Files/File'):
            filename = node.attrib['filename']
            if filename.startswith(GAME_PREFIXES) or (path.parent / filename).is_file():
                continue
            dds = Path(filename).with_suffix('.dds')
            if Path(filename).suffix.lower() not in {'.png', '.tga'} or not (path.parent / dds).is_file():
                raise FileNotFoundError(f'{path.relative_to(pack)}: {filename}')
            node.set('filename', dds.as_posix())
            changed = True
        if changed:
            document.write(path, encoding='utf-8', xml_declaration=True)


def create_icon(path):
    image = Image.new('RGBA', (256, 256), '#17251d')
    canvas = ImageDraw.Draw(image)
    canvas.rounded_rectangle((29, 29, 226, 226), radius=26, fill='#304936', outline='#b6c6a4', width=3)
    for offset, color in [(0, '#d8b284'), (24, '#ead8ab')]:
        canvas.polygon([(67 + offset, 78), (100 + offset, 78), (126 + offset, 105),
                        (126 + offset, 150), (67 + offset, 150)], fill=color)
        canvas.ellipse((103 + offset, 93, 114 + offset, 104), fill='#304936')
    canvas.text((128, 184), 'RLRM', anchor='mm', fill='#f4f2e3', font_size=30)
    image.save(path, format='DDS', pixel_format='DXT1')


def local_reference(pack, parent, reference):
    if reference.startswith(GAME_PREFIXES):
        return
    target = (parent / reference).resolve()
    if not target.is_relative_to(pack) or not target.is_file():
        raise FileNotFoundError(f'{parent.relative_to(pack)}: {reference}')


def validate_pack(pack):
    descriptor = ET.parse(pack / 'modDesc.xml')
    bridge = ET.parse(pack / 'rlrm_pack.xml').getroot()
    if (descriptor.findtext('author') != bridge.get('author')
            or descriptor.findtext('version') != bridge.get('version')
            or descriptor.findtext('./dependencies/dependency') != BASELINE):
        raise ValueError('Mod and pack descriptors disagree')

    local_reference(pack, pack, descriptor.findtext('iconFilename'))
    for script in descriptor.findall('extraSourceFiles/sourceFile'):
        local_reference(pack, pack, script.attrib['filename'])

    overlay = ET.parse(pack / bridge.find('animals').attrib['path'])
    configs = {}
    for entry in overlay.findall('./configOverrides/override'):
        config = ET.parse(pack / entry.attrib['configFilename'])
        configs[entry.attrib['type']] = config.findall('./animals/animal')
        for node in config.iter():
            for name in ('filename', 'filenamePosed', 'animation'):
                if name in node.attrib:
                    local_reference(pack, pack, node.attrib[name])
    for species in overlay.findall('animal'):
        models = configs[species.attrib['type']]
        for visual in species.findall('./subType/visuals/visual'):
            index = int(visual.attrib['visualAnimalIndex'])
            if not 1 <= index <= len(models):
                raise ValueError(f'Missing model slot for {visual.attrib}')
            textures = models[index - 1].findall('./assets/texture')
            for node in visual.findall('./textureIndexes/value'):
                if not 1 <= int(node.text) <= len(textures):
                    raise ValueError(f'Missing texture slot {node.text} for {visual.attrib}')

    for path in (pack / 'assets').rglob('*.i3d'):
        tree = ET.parse(path)
        for node in tree.findall('./Files/File'):
            local_reference(pack, path.parent, node.attrib['filename'])
        shapes = tree.find('Shapes')
        if shapes is not None and 'externalShapesFile' in shapes.attrib:
            local_reference(pack, path.parent, shapes.attrib['externalShapesFile'])


def assemble(staging, baseline_zip, destination):
    with baseline_zip.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != SOURCES[BASELINE][1]:
            raise ValueError('RLRM ZIP differs from the audited 1.4.2.0 archive')

    with TemporaryDirectory(prefix='fs25-rlrm-pack-') as temporary:
        pack = Path(temporary) / 'mod'
        shutil.copytree(staging, pack)
        with ZipFile(baseline_zip) as archive:
            bindings, models, accessories = bind_accessories(pack, archive)
            (pack / 'GPL-3.0.txt').write_bytes(archive.read('LICENSE'))
        if models != 112:
            raise ValueError(f'Expected complete Black Pied staging, got {models} model assignments')
        (pack / 'scripts').mkdir()
        (pack / 'scripts/AccessoryPlacements.lua').write_text(bindings, encoding='utf-8')
        for path in (SOURCE_DIR / 'scripts').glob('*.lua'):
            shutil.copyfile(path, pack / 'scripts' / path.name)
        for path in (SOURCE_DIR / 'pack').glob('*.xml'):
            shutil.copyfile(path, pack / path.name)
        create_icon(pack / 'icon.dds')
        fix_i3d_paths(pack)
        validate_pack(pack)

        members = [pack / name for name in ('modDesc.xml', 'rlrm_pack.xml', 'animals.xml', 'icon.dds',
                                            'GPL-3.0.txt', *MODEL_CONFIGS)]
        for folder in ('scripts', 'assets'):
            members.extend(path for path in (pack / folder).rglob('*') if path.is_file())
        with ZipFile(destination, 'x') as archive:
            for path in sorted(members):
                info = ZipInfo(path.relative_to(pack).as_posix())
                info.compress_type = ZIP_DEFLATED
                with path.open('rb') as source, archive.open(info, 'w') as output:
                    shutil.copyfileobj(source, output)

    with ZipFile(destination) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(members):
            raise ValueError('Final ZIP failed its integrity check')
    print(f'Packaged {len(members)} files with {models} visual assignments and {accessories} accessory placements')
    with destination.open('rb') as stream:
        checksum = file_digest(stream, 'sha256').hexdigest()
    print(f'{destination.stat().st_size:,} bytes, SHA-256 {checksum}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('staging', type=Path)
    parser.add_argument('baseline_zip', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.destination.name != MOD_FILENAME:
        parser.error(f'The destination filename must be {MOD_FILENAME}')
    assemble(args.staging, args.baseline_zip, args.destination)


if __name__ == '__main__':
    main()
