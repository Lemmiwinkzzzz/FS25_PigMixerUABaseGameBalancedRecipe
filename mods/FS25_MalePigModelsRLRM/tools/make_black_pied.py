#!/usr/bin/env python3
"""Fit both Black Pied pigmentation patterns to the six existing FS25 pig rigs."""

import argparse
from io import BytesIO
from pathlib import Path
import struct
from subprocess import run
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree

from build import COAT_ATLASES, DONOR_SHA, open_verified, read_xml
from read_pig_mesh import read_mesh


COAT_REFERENCE_SHA = 'cde3e5b686ea2b758e1b317fa668e83f9855a5194afdf99cc346c8be8b428869'
SOURCE_TEXTURES = ('piglet_diffuse.dds', 'pigFattening_diffuse.dds', 'boar_diffuse.dds')
PIG_TEXTURES = 'animals/domesticated/pig/textures'


def coat_tiles(reference):
    definitions = read_xml(reference, 'xml/eas_animals.xml')
    models = read_xml(reference, 'animals/domesticated/pig/husbandryAnimalsPig.xml').findall('./animals/animal')
    stages = (
        definitions.find('.//subType[@subType="PIG_BLACK_PIED"]/visuals/visual[@minAge="0"]'),
        definitions.find('.//subType[@subType="PIG_BLACK_PIED"]/visuals/visual[@minAge="3"]'),
        definitions.find('.//subType[@subType="BOAR_BLACK_PIED"]/visuals/visual[@minAge="6"]'),
    )
    for stage in stages:
        model = models[int(stage.attrib['visualAnimalIndex']) - 1]
        tiles = model.findall('./assets/texture')
        picks = [int(n.text) - 1 for n in stage.findall('./textureIndexes/value')]
        if len(picks) != 2 or any((n.get('numTilesU'), n.get('numTilesV')) != ('2', '2') for n in tiles):
            raise ValueError('Unexpected Black Pied reference coat layout')
        yield [(int(tiles[i].attrib['tileUIndex']), int(tiles[i].attrib['tileVIndex'])) for i in [0, *picks]]


def texture_tile(image, u, v, rows):
    width = image.width // 2
    height = image.height // rows
    left, top = u * width, (rows - 1 - v) * height
    return image.crop((left, top, left + width, top + height))


def tint_mask(light, dark):
    light = np.asarray(light, dtype=np.float32)[..., 0]
    dark = np.asarray(dark, dtype=np.float32)[..., 0]
    return np.clip(((light - dark) / (light + 1) - 0.09) / 0.48, 0, 1)


def transfer_mask(mask, uv, valid):
    h, w = mask.shape
    result = np.zeros(valid.shape, dtype=np.float32)
    u, v = uv[valid].T
    result[valid] = map_coordinates(mask, ((1 - v) * h - 0.5, u * w - 0.5), order=1, mode='nearest')
    distance, nearest = distance_transform_edt(~valid, return_indices=True)
    padding = (distance > 0) & (distance <= 8)
    result[padding] = result[tuple(nearest[:, padding])]
    return result


def coat_image(base, mask):
    opacity = Image.fromarray((mask * 255).round().astype(np.uint8)).resize(base.size, Image.Resampling.BICUBIC)
    pixels = np.array(base)
    shade = np.array([0.37, 0.50, 0.57], dtype=np.float32)
    factor = 1 - np.asarray(opacity, dtype=np.float32)[..., None] / 255 * (1 - shade)
    pixels[..., :3] = (pixels[..., :3] * factor).round()
    return Image.fromarray(pixels)


def patch_atlas(original, coats):
    if original[:4] != b'DDS ' or original[84:88] != b'DXT1':
        raise ValueError('Expected the donor DXT1 atlas')
    height, width = struct.unpack_from('<II', original, 12)
    mip_count, = struct.unpack_from('<I', original, 28)
    result = bytearray(original)
    offset = 128
    for _ in range(mip_count):
        stride = ((width + 3) // 4) * 8
        w, h = width // 2, height // 4
        if w >= 4 and h >= 4:
            row = Image.new('RGBA', (width, h))
            for col, image in enumerate(coats):
                row.paste(image.resize((w, h), Image.Resampling.LANCZOS), (col * w, 0))
            encoded = BytesIO()
            row.save(encoded, format='DDS', pixel_format='DXT1')
            payload = encoded.getvalue()[128:]
            end = offset + stride * (h // 4)
            if len(payload) != end - offset:
                raise ValueError('Unexpected DXT1 mip row size')
            # The unoccupied top row is the only region that changes in each mip.
            result[offset:end] = payload
        offset += stride * ((height + 3) // 4)
        width, height = max(1, width // 2), max(1, height // 2)
    if offset != len(original):
        raise ValueError('Unexpected donor mip count or DDS payload size')
    return bytes(result)


def check_uvs(source, target):
    distances, _ = cKDTree(source['uv']).query(target['uv'])
    hits = int((distances < 1e-6).sum())
    if hits < len(distances) - 1:
        raise ValueError(f'Only {hits} of {len(distances)} UV vertices match the reference texture')
    print(f'{hits:,} of {len(distances):,} UV vertices match', flush=True)


def generate(donor, reference, destination, blender):
    baby = read_mesh(reference, 'piglet.i3d.shapes', 1)
    sow = read_mesh(reference, 'pigFattening.i3d.shapes', 1)
    for sex in ('F', 'M'):
        for age in (1, 2):
            check_uvs(baby, read_mesh(donor, f'Pigs_{sex}_GS0{age}_type01.i3d.shapes', 3))
    check_uvs(sow, read_mesh(donor, 'Pigs_F_GS03_type01.i3d.shapes', 3))

    with TemporaryDirectory(prefix='pig-coat-projection-') as directory:
        work = Path(directory)
        np.savez(work / 'reference.npz', **read_mesh(reference, 'boar.i3d.shapes', 1))
        np.savez(work / 'model.npz', **read_mesh(donor, 'Pigs_M_GS03_type01.i3d.shapes', 3))
        projection = work / 'projection.npz'
        run([blender, '--background', '--factory-startup', '--python-exit-code', '1', '--python',
             str(Path(__file__).with_name('project_boar.py')), '--', str(work / 'reference.npz'),
             str(work / 'model.npz'), str(projection)], check=True)
        with np.load(projection) as projected:
            uv, valid = projected['uv'], projected['valid']

    for filename, source_name, selections in zip(COAT_ATLASES, SOURCE_TEXTURES, coat_tiles(reference), strict=True):
        member, = (name for name in reference.namelist() if name.endswith('/' + source_name))
        source = Image.open(BytesIO(reference.read(member))).convert('RGBA')
        archive_texture = donor.read(f'{PIG_TEXTURES}/{filename}')
        pig = Image.open(BytesIO(archive_texture)).convert('RGBA')
        base = texture_tile(pig, 0, 0, rows=4)
        light, *patterns = [texture_tile(source, *coords, rows=2) for coords in selections]
        images = []
        for pattern in patterns:
            mask = tint_mask(light, pattern)
            if filename == COAT_ATLASES[-1]:
                mask = transfer_mask(mask, uv, valid)
            images.append(coat_image(base, mask))
        if np.array_equal(np.asarray(images[0]), np.asarray(images[1])):
            raise ValueError(f'{filename}: expected two distinct Black Pied coats')
        patched = patch_atlas(archive_texture, images)
        (destination / filename).write_bytes(patched)
        for index, image in enumerate(images, 1):
            image.save(destination / f'{Path(filename).stem}-{index}.png')
        print(f'{filename}: fitted both Black Pied coats', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('animal_package_zip', type=Path)
    parser.add_argument('enhanced_animal_system_zip', type=Path)
    parser.add_argument('output', type=Path, help='New private directory for the atlases and previews')
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    with open_verified(args.animal_package_zip, DONOR_SHA, '1.0.2.1') as donor, \
         open_verified(args.enhanced_animal_system_zip, COAT_REFERENCE_SHA, '2.2.1.2') as reference:
        args.output.mkdir(parents=True)
        generate(donor, reference, args.output, args.blender)


if __name__ == '__main__':
    main()
