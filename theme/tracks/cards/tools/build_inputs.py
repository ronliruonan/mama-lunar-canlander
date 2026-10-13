"""Build original editor inputs; this does NOT export an official release package."""
from pathlib import Path
import json
import zipfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "BCB21E98EA7A4D23B8416A105C72CA31"
MONTHS = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "腊月"]
DAYS = ["初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十", "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十", "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"]
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def write_xml(path, root):
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def manifest(wide, large):
    root = ET.Element("Widget", alias="清历横卡" if wide else "清历大卡" if large else "清历小卡", screenWidth="1080", version="1")
    # Old widget engine: 12222 / 12226. No DateTime, Wallpaper, frame loop or network.
    ET.SubElement(root, "Image", src="bg.png", isBackground="true", x="0", y="0", w="#view_width", h="#view_height", scaleType="fitxy")
    for name, index, values in [("lunar_month_text", "#month_lunar-1", MONTHS), ("lunar_day_text", "#date_lunar-1", DAYS)]:
        array = ET.SubElement(root, "VarArray", type="string")
        ET.SubElement(ET.SubElement(array, "Vars"), "Var", name=name, index=index)
        items = ET.SubElement(array, "Items")
        for value in values:
            ET.SubElement(items, "Item", value=value)
    # 13604 lists this flag; legacy 12222 does not. Legacy leap support is a release gate.
    ET.SubElement(root, "Text", text="农历", x="#view_width*0.1", y="#view_height*0.12", w="#view_width*0.8", h="#view_height*0.15", size="52" if wide else "64" if large else "30", textalign="center", color="#F4EBDD", bold="true")
    if wide:
        for leap in (0,1):
            ET.SubElement(root, "Text", textExp=("'闰'+" if leap else "")+"@lunar_month_text+@lunar_day_text", visibility=f"eq(#month_lunar_leap,{leap})", x="#view_width*0.08", y="#view_height*0.40", w="#view_width*0.84", h="#view_height*0.40", size="100", textalign="center", color="#F4EBDD", bold="true")
    else:
        for expr, y, visibility in [("@lunar_month_text", "0.35", "eq(#month_lunar_leap,0)"), ("'闰'+@lunar_month_text", "0.35", "eq(#month_lunar_leap,1)"), ("@lunar_day_text", "0.62", "1")]:
            ET.SubElement(root, "Text", textExp=expr, visibility=visibility, x="#view_width*0.1", y=f"#view_height*{y}", w="#view_width*0.8", h="#view_height*0.28", size="144" if large else "64", textalign="center", color="#F4EBDD", bold="true")
    button = ET.SubElement(root, "Button", x="0", y="0", w="#view_width", h="#view_height")
    trigger = ET.SubElement(ET.SubElement(button, "Triggers"), "Trigger", action="click")
    ET.SubElement(trigger, "IntentCommand", action="android.intent.action.MAIN", package="com.coloros.calendar", category="android.intent.category.LAUNCHER")
    return root


def preview(width, height, wide, month="九月", day="初四"):
    im = Image.new("RGB", (width, height), "#173D33")
    d = ImageDraw.Draw(im)
    def text(s, y, size):
        f = ImageFont.truetype(FONT, int(size))
        d.text((width/2, y), s, font=f, fill="#F4EBDD", anchor="mt")
    text("农历", height*.12, 52 if wide else 64 if width>500 else 30)
    if wide:
        text(month+day, height*.40, 100)
    else:
        text(month, height*.35, 144 if width>500 else 64)
        text(day, height*.62, 144 if width>500 else 64)
    return im


def main():
    src = ROOT/"source"
    info = ET.Element("OppoSmartPhoneThemeInfo")
    for tag, value in [("Author", "LunarCal"), ("Summary", "稻穗清历"), ("Description", "大字农历日期测试组件。旧格式候选面向OS12及以上、主题商店9.5及以上，闰月和刷新尚待真机验证。此包为编辑器输入，不是正式上架或永久授权资源"), ("UUID", PACKAGE), ("PackageName", PACKAGE), ("VersionName", "0.1.0"), ("VersionCode", "1")]:
        ET.SubElement(info, tag).text = value
    pi = ET.SubElement(info, "packageInfo")
    for name in ["theme-widget", "picture"]:
        ET.SubElement(pi, "package", name=name)
    write_xml(src/"themeInfo.xml", info)
    desc = ET.Element("OppoSmartPhoneThemeInfo")
    cards = ET.SubElement(desc, "Cards")
    for size, w, h, title in [("w2_h2",474,474,"清历小卡"), ("w4_h2",984,474,"清历横卡"), ("w4_h4",984,984,"清历大卡")]:
        wide = size == "w4_h2"
        folder = src/"theme-widget"/size/"widget1"
        write_xml(folder/"manifest.xml", manifest(wide, size=="w4_h4"))
        Image.new("RGB", (w,h), "#173D33").save(folder/"bg.png", optimize=True)
        pv = src/"theme-widget"/size/"preview"/"preview_widget1.png"
        pv.parent.mkdir(parents=True,exist_ok=True)
        preview(w,h,wide).save(pv,optimize=True)
        pic = src/"picture"
        pic.mkdir(parents=True,exist_ok=True)
        preview(w,h,wide).save(pic/f"preview_widget_{size[1]}X{size[4]}_1.png", optimize=True)
        ET.SubElement(cards,"Card",title=title,description="动态农历月日大字显示",script=f"{size}/widget1",preview=f"{size}/preview/preview_widget1.png",uuid=f"{size[1]}-{size[4]}-1")
    write_xml(src/"theme-widget"/"description.xml",desc)
    preview(474,474,False).save(src/"picture"/"thumbnail.png",optimize=True)
    cover = Image.new("RGB",(1440,3216),"#F4EBDD")
    cover.paste(preview(984,474,True),(228,1000))
    ImageDraw.Draw(cover).text((720,660),"稻穗清历",font=ImageFont.truetype(FONT,100),fill="#173D33",anchor="mt")
    cover.save(src/"picture"/"thumbnail_16x9.png", optimize=True)
    inputs=ROOT/"inputs"
    inputs.mkdir(exist_ok=True)
    with zipfile.ZipFile(inputs/"original-editor-input.theme","w",zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file():z.write(f,f.relative_to(src))
    (ROOT/"review").mkdir(exist_ok=True)
    sheet=Image.new("RGB",(1530,1100),"#F4EBDD")
    sheet.paste(preview(474,474,False),(30,40))
    sheet.paste(preview(984,474,True),(534,40))
    sheet.paste(preview(474,474,False,"闰十一月","三十"),(30,570))
    sheet.paste(preview(984,474,True,"闰十一月","廿九"),(534,570))
    sheet.save(ROOT/"review"/"layout-samples.png", optimize=True)
    print(json.dumps({"input":str(inputs/"original-editor-input.theme"),"identity":PACKAGE,"kind":"editor input only","background_contains_date":False},ensure_ascii=False))


if __name__ == "__main__":main()
