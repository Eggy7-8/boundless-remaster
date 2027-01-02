"""Give existing HD props the names used by the Lentimas scene data.

Run with Python after the source models have been built. The Mistralton plane
uses the same airframe and paint; the old shadow texture differs.
"""
import json
import struct
from pathlib import Path

MESHES = Path(__file__).resolve().parents[2] / 'extracted' / 'hd' / 'meshes'
ALIASES = {
    'i65_2': 'i0_2',
    'i65_8': 'i3_8',
    'i65_14': 'i0_14',
    'i65_15': 'i0_15',
    'i65_16': 'i0_16',
    'i65_17': 'i0_17',
    'i65_18': 'i0_18',
    'i65_19': 'i0_19',
    'i65_20': 'i0_20',
    'i65_25': 'i0_25',
    'i65_30': 'i3_30',
    'i65_74': 'i0_74',
    'o17_0': 'o52_0',
    'o17_1': 'o52_1',
    'o17_21': 'o9_21',
    'o17_54': 'o53_54',
    'o17_55': 'o53_55',
    'o17_93': 'o52_93',
    'o17_152': 'o52_152',
    'o17_153': 'o52_153',
    'o17_154': 'o9_154',
    'o17_258': 'o9_258',
    'o17_260': 'o52_260',
    'o56_0': 'o52_0',
    'o56_21': 'o9_21',
    'o56_55': 'o53_55',
    'o56_93': 'o52_93',
    'o56_152': 'o52_152',
    'o56_153': 'o52_153',
    'o56_258': 'o9_258',
    'o56_259': 'o9_259',
    'o56_331': 'o9_331',
}


def alias_glb(data, source, target):
    magic, version, _, size, kind = struct.unpack_from('<4sIII4s', data)
    if (magic, version, kind) != (b'glTF', 2, b'JSON'):
        raise ValueError(f'{source} is not a glTF 2.0 binary file')
    doc = json.loads(data[20:20 + size])
    for group in ('nodes', 'meshes'):
        for entry in doc.get(group, []):
            if entry.get('name') == source:
                entry['name'] = target
    metadata = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    metadata += b' ' * (-len(metadata) % 4)
    binary = data[20 + size:]
    header = struct.pack('<4sIII4s', magic, version, 20 + len(metadata) + len(binary),
                         len(metadata), kind)
    return header + metadata + binary


def main():
    pending = {target: source for target, source in ALIASES.items()
               if not (MESHES / f'{target}.glb').exists()}
    for source in set(pending.values()):
        if not (MESHES / f'{source}.glb').is_file():
            raise FileNotFoundError(f'Build the HD source model {source} first')
    for target, source in pending.items():
        data = alias_glb((MESHES / f'{source}.glb').read_bytes(), source, target)
        with (MESHES / f'{target}.glb').open('xb') as output:
            output.write(data)
        print(f'{target} <- {source}')
    print(f'Created {len(pending)} HD aliases')


if __name__ == '__main__':
    main()
