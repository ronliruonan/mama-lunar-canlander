"""Audit editor input or official export; no claim of engine/device validation."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile


def audit(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        names=set(z.namelist())
        assert "themeInfo.xml" in names
        info=ET.fromstring(z.read("themeInfo.xml"))
        assert info.findtext("Author")=="LunarCal"
        assert info.findtext("UUID")==info.findtext("PackageName")
        assert not any(n.startswith(("icons/","lockscreen/","wallpaper/")) for n in names)
        manifests=[]
        for name in sorted(names):
            if not name.endswith("/manifest.xml"):continue
            root=ET.fromstring(z.read(name))
            assert root.tag=="Widget"
            assert not any(e.tag in {"DateTime","TextClock","Wallpaper","WidgetView","VariableBinders"} for e in root.iter())
            arrays=root.findall("VarArray")
            assert len(arrays)==2
            assert [len(a.find("Items")) for a in arrays]==[12,30]
            assert arrays[0].find("Vars/Var").get("index")=="#month_lunar-1"
            assert arrays[1].find("Vars/Var").get("index")=="#date_lunar-1"
            assert root.find("Image").get("isBackground")=="true"
            texts=root.findall("Text")
            assert all(float(t.get("size"))>0 for t in texts)
            assert {t.get("visibility") for t in texts}>={"eq(#month_lunar_leap,0)","eq(#month_lunar_leap,1)"}
            assert any("'闰'" in t.get("textExp","") for t in texts)
            for e in root.iter():
                for value in e.attrib.values():assert "https://" not in value and "NNNN" not in value
            manifests.append({"path":name,"alias":root.get("alias"),"date_sizes":[t.get("size") for t in texts if t.get("textExp")]})
        assert len(manifests)==3
        desc_path="theme-widget/description.xml"
        desc=ET.fromstring(z.read(desc_path)) if desc_path in names else None
        cards=list(desc.find("Cards")) if desc is not None and desc.find("Cards") is not None else []
        for c in cards:
            assert len(c.get("title",""))<=8
            assert "theme-widget/"+c.get("preview") in names
            assert "theme-widget/"+c.get("script")+"/manifest.xml" in names
        return {"file":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"zip_crc":"pass","xml_structure":"pass","identity":info.findtext("UUID"),"engine_info":ET.tostring(info.find("EngineInfo"),encoding="unicode") if info.find("EngineInfo") is not None else None,"manifests":manifests,"card_descriptions":len(cards),"has_cover":"picture/thumbnail_16x9.png" in names,"package_info":[e.get("name") for e in info.findall("packageInfo/package")],"device_validation":"pending","long_term_authorization":"pending"}


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),ensure_ascii=False,indent=2))
