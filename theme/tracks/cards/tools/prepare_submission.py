"""Documented 12225 metadata repair of an official export, NOT another editor export."""
from pathlib import Path
import json
import hashlib
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
original=ROOT/"exports"/"稻穗清历_官方编辑器测试.theme"
target=ROOT/"exports"/"稻穗清历_结构整理待审核.theme"
with zipfile.ZipFile(original) as z:
    files={n:z.read(n) for n in z.namelist() if not n.endswith("/")}
info=ET.fromstring(files["themeInfo.xml"])
info.find("Summary").text="稻穗清历"
info.find("Description").text="大字农历日期测试组件，旧格式候选面向OS12及以上、主题商店9.5及以上。闰月、跨日刷新和长期授权尚待验证"
pi=info.find("packageInfo")
if not any(e.get("name")=="picture" for e in pi):ET.SubElement(pi,"package",name="picture")
ET.indent(info,space="  ")
files["themeInfo.xml"]=ET.tostring(info,encoding="utf-8",xml_declaration=True)
files["theme-widget/description.xml"]=(ROOT/"source"/"theme-widget"/"description.xml").read_bytes()
# Preserve original script/bg payload; use explicit static sample images only for catalogue previews.
for f in (ROOT/"source"/"picture").glob("*.png"):
    files["picture/"+f.name]=f.read_bytes()
with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as z:
    for n,b in sorted(files.items()):z.writestr(n,b)
record={"base_export_sha256":hashlib.sha256(original.read_bytes()).hexdigest(),"prepared_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"method":"manual metadata repair per official 12225; not a new editor export","changes":["remove duplicate-import suffix from Summary","register picture in packageInfo","restore three Card descriptions","replace catalogue pictures with original static layout examples"],"scripts_modified":False,"authorization":"none granted by packaging","release_status":"pending engine/device/designer/review checks"}
(ROOT/"evidence"/"2026-10-13"/"submission-provenance.json").write_text(json.dumps(record,ensure_ascii=False,indent=2))
print(json.dumps(record,ensure_ascii=False,indent=2))
