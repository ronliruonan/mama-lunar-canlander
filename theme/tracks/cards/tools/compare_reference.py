"""Compare archive metadata with a vendor learning reference; never transplant it."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile


def inspect(path):
    raw = path.read_bytes()
    archive = zipfile.ZipFile(io.BytesIO(raw))
    nested = None
    if 'themeInfo.xml' not in archive.namelist():
        themes = [n for n in archive.namelist() if n.endswith('.theme')]
        if len(themes) != 1:
            raise ValueError('Expected a theme archive or one nested .theme')
        nested = themes[0]
        archive = zipfile.ZipFile(io.BytesIO(archive.read(nested)))
    if archive.testzip() is not None:
        raise ValueError('ZIP CRC failure')
    names = set(archive.namelist())
    info = ET.fromstring(archive.read('themeInfo.xml'))
    desc = ET.fromstring(archive.read('theme-widget/description.xml')) if 'theme-widget/description.xml' in names else None
    cards = desc.findall('Cards/Card') if desc is not None else []
    scripts = []
    for name in sorted(names):
        if name.endswith('/manifest.xml'):
            root = ET.fromstring(archive.read(name))
            scripts.append({'path': name, 'root': root.tag, 'attributes': root.attrib,
                            'tags': sorted({e.tag for e in root.iter()}),
                            'sha256': hashlib.sha256(archive.read(name)).hexdigest()})
    return {
        'archive': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'nested_theme': nested,
        'zip_crc': 'pass', 'packages': [e.get('name') for e in info.findall('packageInfo/package')],
        'engine_info': [e.attrib for e in info.findall('EngineInfo/item')],
        'has_description': desc is not None, 'card_count': len(cards),
        'cards': [{'script': c.get('script'), 'preview': c.get('preview'), 'uuid': c.get('uuid'),
                   'title_empty': not bool(c.get('title')), 'description_empty': not bool(c.get('description')),
                   'targets_exist': 'theme-widget/'+c.get('script','')+'/manifest.xml' in names and 'theme-widget/'+c.get('preview','') in names}
                  for c in cards],
        'scripts': scripts,
        'runtime_compatibility': 'Not established by archive comparison',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('reference', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = {'reference': inspect(args.reference), 'candidate': inspect(args.candidate),
              'boundary': 'Learning reference only; no reference identity, imagery or code transplanted into candidate. No claim that absent reference fields should be removed from official exports.'}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print('Compared', len(result['reference']['scripts']), 'reference scripts and', len(result['candidate']['scripts']), 'candidate scripts')
