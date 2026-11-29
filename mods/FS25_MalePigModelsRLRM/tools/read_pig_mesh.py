"""Read positions, UV1 and triangles from the selected named mod meshes."""

from io import BytesIO
import struct

import numpy as np
from core.i3d_cipher import I3DCipher
from core.key import KEY_CONST


def align4(offset):
    return (offset + 3) & ~3


def read_mesh(archive, filename, shape_id):
    member, = (name for name in archive.namelist() if name.endswith('/' + filename))
    stream = BytesIO(archive.read(member))
    version, _, seed, _ = stream.read(4)
    if version not in (7, 8, 9, 10):
        raise ValueError(f'{member}: unsupported I3D shape format {version}')
    decoder = I3DCipher(seed, KEY_CONST)

    def read_uint():
        return struct.unpack('<I', decoder.decrypt_stream(stream.read(4)))[0]

    for _ in range(read_uint()):
        kind, length = read_uint(), read_uint()
        data = decoder.decrypt_stream(stream.read(length))
        if kind != 1:
            continue
        name_size, = struct.unpack_from('<I', data)
        start = align4(4 + name_size)
        index, = struct.unpack_from('<I', data, start)
        if index != shape_id:
            continue
        corners, subsets, vertices, options = struct.unpack_from('<4I', data, start + 20)
        offset = start + 36
        if version == 10:
            compression, = struct.unpack_from('<f', data, offset)
            if compression != 0:
                raise ValueError(f'{member}: unsupported compressed vertex positions')
            offset += 4
        uv_sets = (options & 0b11110).bit_count()
        offset += subsets * (16 + 4 * uv_sets)
        if version == 10:
            for _ in range(subsets):
                size, = struct.unpack_from('<H', data, offset)
                offset += 2 + size
            offset = align4(offset)
        dtype = '<u2' if vertices <= 0xFFFF else '<u4'
        triangles = np.frombuffer(data, dtype, corners, offset).reshape(-1, 3).astype(np.int32)
        offset = align4(offset + corners * np.dtype(dtype).itemsize)
        positions = np.frombuffer(data, '<f4', vertices * 3, offset).reshape(-1, 3)
        offset += vertices * 12 * (1 + bool(options & 1))
        if options & 128:
            offset += vertices * 16
        if not options & 2 or triangles.max() >= vertices:
            raise ValueError(f'{member}: mesh {shape_id} has invalid indices or UVs')
        uv = np.frombuffer(data, '<f4', vertices * 2, offset).reshape(-1, 2)
        if not (np.isfinite(positions).all() and np.isfinite(uv).all()):
            raise ValueError(f'{member}: mesh {shape_id} contains nonfinite values')
        return dict(positions=positions, uv=uv, triangles=triangles)
    raise ValueError(f'{member}: missing body shape {shape_id}')
