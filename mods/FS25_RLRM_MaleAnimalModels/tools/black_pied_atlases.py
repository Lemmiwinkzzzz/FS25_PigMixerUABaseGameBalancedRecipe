#!/usr/bin/env python3
"""Generate private Black Pied diffuse atlases and local previews."""

import argparse
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates

from stage_visuals import PIG_TEXTURE_PACK, VANILLA_PACK, open_sources


ATLAS_PAIRS = (
    ('piglet_diffuse.dds', 'pigs_FM_GS0102_diffuse.dds'),
    ('pigFattening_diffuse.dds', 'pigs_F_GS0304_diffuse.dds'),
    ('boar_diffuse.dds', 'pigs_M_GS0304_diffuse.dds'),
)
BLACK_PIED_TILES = ((1, 1), (0, 0))


def archive_texture(archive, filename):
    member, = (path for path in archive.namelist() if path.endswith('/' + filename))
    return archive.read(member)


def tile(atlas, u, v, rows):
    width, height = atlas.width // 2, atlas.height // rows
    top = (rows - 1 - v) * height
    return atlas.crop((u * width, top, (u + 1) * width, top + height))


def pigment(reference, variant):
    pale = np.asarray(reference, dtype=np.float32)[:, :, 0]
    patterned = np.asarray(variant, dtype=np.float32)[:, :, 0]
    darkening = (pale - patterned) / (pale + 1)
    return np.clip((darkening - 0.09) / 0.48, 0, 1)


def project_pigment(mask, projection):
    uv = projection['projected'][::-1]
    valid = np.isfinite(projection['separation'][::-1])
    if not valid.any() or not np.isfinite(uv[valid]).all():
        raise ValueError('Invalid male boar projection')
    height, width = mask.shape
    x = uv[valid, 0] * width - 0.5
    y = (1 - uv[valid, 1]) * height - 0.5
    projected = np.zeros(valid.shape, dtype=np.float32)
    projected[valid] = map_coordinates(mask, [y, x], order=1, mode='nearest')
    distances, indexes = distance_transform_edt(~valid, return_indices=True)
    padding = distances <= 8
    projected[padding] = projected[tuple(indexes)][padding]
    return projected


def apply_pigment(base, mask):
    spots = Image.fromarray((mask * 255).round().astype(np.uint8))
    opacity = np.asarray(spots.resize(base.size, Image.Resampling.BICUBIC), dtype=np.float32) / 255
    rgba = np.array(base, dtype=np.uint8)
    dark_coat = np.array([0.38, 0.51, 0.58], dtype=np.float32)
    rgba[:, :, :3] = (rgba[:, :, :3] * (1 - opacity[:, :, None] * (1 - dark_coat))).round()
    return Image.fromarray(rgba)


def bc1_mips(data):
    if data[:4] != b'DDS ' or data[84:88] != b'DXT1':
        raise ValueError('Expected a legacy DXT1 DDS header')
    height, width = struct.unpack_from('<II', data, 12)
    count, = struct.unpack_from('<I', data, 28)
    offset = 128
    for _ in range(max(1, count)):
        stride = ((width + 3) // 4) * 8
        end = offset + stride * ((height + 3) // 4)
        yield offset, end, stride, width, height
        offset = end
        width, height = max(1, width // 2), max(1, height // 2)
    if offset != len(data):
        raise ValueError('Unexpected DDS mip payload length')


def compress_bc1(image):
    stream = BytesIO()
    image.save(stream, format='DDS', pixel_format='DXT1')
    data = stream.getvalue()
    mips = list(bc1_mips(data))
    if len(mips) != 1:
        raise ValueError('Expected one mip from the DDS encoder')
    return data[mips[0][0]:]


def replace_unused_tiles(original, coats):
    result = bytearray(original)
    for start, end, stride, width, height in bc1_mips(original):
        tile_width, tile_height = width // 2, height // 4
        if tile_width < 4 or tile_height < 4:
            # At these sizes, the shared BC1 blocks also encode occupied tiles.
            continue
        row = Image.new('RGBA', (width, tile_height))
        for column, coat in enumerate(coats):
            row.paste(coat.resize((tile_width, tile_height), Image.Resampling.LANCZOS), (column * tile_width, 0))
        compressed = compress_bc1(row)
        stop = start + stride * tile_height // 4
        if stop > end or len(compressed) != stop - start:
            raise ValueError('Invalid replacement row for DDS mip')
        result[start:stop] = compressed
        if result[stop:end] != original[stop:end]:
            raise ValueError('An occupied tile was modified')
    return bytes(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('male_projection', type=Path)
    parser.add_argument('output', type=Path, help='New private output directory')
    args = parser.parse_args()
    with ExitStack() as stack:
        archives = open_sources(args.archives, stack)
        projection = stack.enter_context(np.load(args.male_projection))
        args.output.mkdir()
        for source, target in ATLAS_PAIRS:
            source_data = archive_texture(archives[PIG_TEXTURE_PACK], source)
            original = archive_texture(archives[VANILLA_PACK], target)
            source_atlas = Image.open(BytesIO(source_data)).convert('RGBA')
            target_atlas = Image.open(BytesIO(original)).convert('RGBA')
            reference = tile(source_atlas, 0, 1, 2)
            pale = tile(target_atlas, 0, 0, 4)
            coats = []
            for u, v in BLACK_PIED_TILES:
                mask = pigment(reference, tile(source_atlas, u, v, 2))
                if source == 'boar_diffuse.dds':
                    mask = project_pigment(mask, projection)
                coats.append(apply_pigment(pale, mask))
            (args.output / target).write_bytes(replace_unused_tiles(original, coats))
            for index, coat in enumerate(coats, 1):
                coat.save(args.output / f'{Path(target).stem}-coat-{index}.png')
            print(f'Generated both {target} coat previews and DXT1 atlas')


if __name__ == '__main__':
    main()
