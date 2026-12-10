"""Build original legacy-widget probes, not a release or official-editor export.

Separates rendering, numeric/string lunar values, and the existing date script.
No phone mutation; no copied vendor example identity, imagery, or authorization.
"""
from pathlib import Path
import hashlib
import json
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'probes' / '2026-10-16'
IDENTITY = 'C947019BB1864D13B5D7E6D36E3498F2'


def xml(root):
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def text(root, content, y, *, expression=False, size='56'):
    return ET.SubElement(root, 'Text', {
        'textExp' if expression else 'text': content,
        'x': '#view_width*0.07', 'y': f'#view_height*{y}',
        'w': '#view_width*0.86', 'h': '#view_height*0.18',
        'size': size, 'color': '#F4EBDD', 'textalign': 'center', 'bold': 'true',
    })


def main():
    source = OUT / 'source'
    source.mkdir(parents=True, exist_ok=True)
    payload = {}
    info = ET.Element('OppoSmartPhoneThemeInfo')
    for name, value in [
        ('Author', 'LunarCal'), ('Summary', '清历变量检查'),
        ('Description', '原创基础组件诊断，分别检查文字绘制与农历变量；不是正式日期卡，不代表永久授权'),
        ('UUID', IDENTITY), ('PackageName', IDENTITY),
        ('VersionName', '1'), ('VersionCode', '1'),
    ]:
        ET.SubElement(info, name).text = value
    pi = ET.SubElement(info, 'packageInfo')
    for name in ['theme-widget', 'picture']:
        ET.SubElement(pi, 'package', name=name)
    payload['themeInfo.xml'] = xml(info)
    desc = ET.Element('OppoSmartPhoneThemeInfo')
    cards = ET.SubElement(desc, 'Cards')
    specs = [
        ('绘制检查', ['基础文字检查', '引擎已绘制'], '基础文字和容器变量'),
        ('数值检查', ['农历数值检查', '#month_lunar', '#date_lunar', '#month_lunar_leap'], '农历月日闰月数值'),
        ('文本检查', ['农历文本检查', "@month_lunar+' '+@date_lunar"], '农历字符串对照'),
        ('日期检查', None, '既有日期脚本对照'),
    ]
    preview = (ROOT / 'source/theme-widget/w4_h2/preview/preview_widget1.png').read_bytes()
    for index, (alias, values, description) in enumerate(specs, 1):
        folder = f'theme-widget/w4_h2/widget{index}'
        if values is None:
            root = ET.parse(ROOT / 'source/theme-widget/w4_h2/widget1/manifest.xml').getroot()
            root.set('alias', alias)
        else:
            root = ET.Element('Widget', screenWidth='1080', alias=alias)
            ET.SubElement(root, 'Image', src='bg.png', isBackground='true')
            text(root, values[0], '0.08', size='42')
            if index == 1:
                text(root, values[1], '0.35', size='90')
                t = text(root, '', '0.73', size='32')
                del t.attrib['text']
                t.set('format', '容器 %d × %d')
                t.set('paras', '#view_width,#view_height')
            elif index == 2:
                for label, variable, y in zip(['月', '日', '闰'], values[1:], ['0.29', '0.49', '0.69']):
                    t = text(root, '', y)
                    del t.attrib['text']
                    t.set('format', label+' %d')
                    t.set('paras', variable)
            else:
                text(root, values[1], '0.38', expression=True, size='90')
                text(root, '字符串探针不作为正式日期', '0.73', size='32')
        payload[f'{folder}/manifest.xml'] = xml(root)
        payload[f'{folder}/bg.png'] = (ROOT / 'source/theme-widget/w4_h2/widget1/bg.png').read_bytes()
        payload[f'theme-widget/w4_h2/preview/preview_widget{index}.png'] = preview
        payload[f'picture/preview_widget_4X2_{index}.png'] = preview
        ET.SubElement(cards, 'Card', title=alias, description=description,
                      script=f'w4_h2/widget{index}', preview=f'w4_h2/preview/preview_widget{index}.png',
                      uuid=f'4-2-{index}')
    payload['theme-widget/description.xml'] = xml(desc)
    for name in ['thumbnail.png', 'thumbnail_16x9.png']:
        payload['picture/'+name] = (ROOT/'source/picture'/name).read_bytes()
    for name, data in payload.items():
        p = source / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    target = OUT / '清历变量检查_编辑器输入.theme'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(payload.items()):
            item = zipfile.ZipInfo(name, (2026, 10, 16, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, data)
    result = {
        'identity': IDENTITY, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'kind': 'original editor input; not official export', 'card_count': len(specs),
        'legacy_numeric_docs': 12222, 'string_probe': 'hypothesis from static system-engine path; not documented numeric equivalent',
        'catalogue_preview': 'Existing original date sample reused as placeholder; not a probe render or live date',
        'device_test': 'not run', 'authorization': 'not granted by package construction',
    }
    (OUT/'build-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
