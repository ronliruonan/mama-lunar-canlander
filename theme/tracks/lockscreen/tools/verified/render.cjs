// Render locally. Photos travel to the offline page as data URLs, never as HTML.
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");
const sharp = require("sharp");
const spec = JSON.parse(fs.readFileSync("data.json", "utf8"));
const style = spec.style;
const write = (name, bytes) => fs.writeFileSync(name, Buffer.from(bytes, "base64"));
const url = (file, mime) => "data:image/" + mime + ";base64," + fs.readFileSync(file).toString("base64");

async function render(page) {
  const fonts = { body: 'url("SourceHanSansCN-Bold.otf")' };
  if (style === "E" || style === "H") {
    fonts.heavy = 'url("SourceHanSansCN-Heavy.otf")';
    if (style === "E") fonts.brush = 'url("art/lc_brush.ttf")';
  } else {
    fonts.clock = 'url("art/lc_clock.ttf")';
    fonts.ps = "local('PingFangSC-Semibold')";
  }
  const css = Object.entries(fonts)
    .map(([name, src]) => "@font-face{font-family:" + name + ";src:" + src + "}")
    .join("");
  fs.writeFileSync(
    "render.html",
    '<!doctype html><meta charset="utf-8"><style>' + css + "</style><canvas></canvas>",
  );
  const photos = process.argv.slice(2).map((file) => url(file, /\.png$/i.test(file) ? "png" : "jpeg"));
  const sheet =
    style === "E" ? url(path.join(__dirname, "../../inputs/verified/paper.png"), "png") : null;
  await page.goto(pathToFileURL(path.resolve("render.html")).href);
  await page.evaluate(
    (data) => {
      window.inputs = data.photos;
      window.sheet = data.sheet;
      window.themeStyle = data.style;
    },
    { photos, sheet, style },
  );
  await page.addScriptTag({ path: path.join(__dirname, "art.js") });
  await page.evaluate(async () => {
    await window.loaded;
    if (window.themeStyle === "E") await muse.decode();
    await document.fonts.ready;
  });
  const icons = await page.evaluate(() => window.makeIcons());
  for (const [name, data] of Object.entries(icons)) write("art/" + name, data);
  const preview = async (frame, file, layers) =>
    write(file, await page.evaluate(([s, l]) => window.draw(s, l), [{ ...frame, file }, layers]));
  for (const frame of spec.frames.filter((s) => s.height === 2400)) {
    await preview(frame, "photo-" + (frame.index + 1) + ".jpg", spec.normal);
    if (!frame.index) await preview(frame, "stress.jpg", spec.stress);
  }
  if (spec.previewOnly) return;
  // Never pass the preview text layers when rendering the wallpaper.
  for (const frame of spec.frames)
    write("art/" + frame.file, await page.evaluate((s) => window.draw(s), frame));
  for (const size of spec.scales) {
    const [, mode, w, h] = size.match(/^(\d)-(\d+)x(\d+)$/);
    const src = mode === "1" ? "photo-1.jpg" : "art/default_lock_wallpaper.png";
    await sharp(src)
      .resize(+w, +h, { fit: "cover" })
      .jpeg({ quality: 94 })
      .toFile(size + ".jpg");
  }
}
async function main() {
  const browser = await chromium.launch({ headless: true, channel: "chrome" });
  try {
    await render(await browser.newPage({ offline: true }));
  } finally {
    await browser.close();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
