"""Offline comparison page, using relative paths and no network assets."""

from html import escape


def gallery(folder, titles, count):
    options = "".join(
        f'<option value="photo-{i}">照片 {i} / {count}</option>' for i in range(1, count + 1)
    )
    cards = []
    for style, title in titles.items():
        path = style + "/" if len(titles) > 1 else ""
        cards.append(f"""<figure>
        <figcaption><b>{style}</b> {escape(title)}</figcaption>
        <a href="{path}photo-1.jpg"><img alt="{escape(title)}" data-base="{path}" src="{path}photo-1.jpg"></a>
        </figure>""")
    page = folder / "index.html"
    page.write_text(
        """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>农历锁屏 · 款式对照</title>
<style>
*{box-sizing:border-box}
body{margin:0 auto;padding:24px 4vw;background:#f8f6ef;color:#213d33;font:16px system-ui;max-width:1520px}
header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}
h1{font-size:clamp(24px,3vw,34px);margin:0}
select{font:inherit;color:inherit;padding:9px;background:white;border:1px solid #bcc9bc;border-radius:10px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:22px}
figure{margin:0 auto;width:100%;max-width:390px}
figcaption{margin:18px 0 12px;font-weight:600}
b{display:inline-block;text-align:center;background:#244b41;color:#fff6d8;border-radius:6px;width:28px;line-height:28px;margin-right:6px}
img{display:block;width:100%;border-radius:22px;box-shadow:0 6px 16px #22352d18}
p{font-size:14px;color:#53665f;line-height:1.7}
</style>
<header><h1>农历锁屏 · 款式对照</h1><select aria-label="切换样张">"""
        + options
        + """
<option value="stress">英文星期 · 闰月 · 满电</option></select></header>
<p>切换照片可同步比较各款，点图查看大图。样张仅用于检查排版，日期和电量为模拟值，未叠加系统图标及通知。</p>
<main>"""
        + "".join(cards)
        + """</main>
<script>
const picker = document.querySelector("select");
function change() {
  for (const img of document.images) {
    img.src = img.parentNode.href = img.dataset.base + picker.value + ".jpg";
  }
}
picker.addEventListener("change",change);
change();
</script></html>""",
        encoding="utf-8",
    )
    return page
