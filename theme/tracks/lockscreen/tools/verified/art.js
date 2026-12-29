// Static wallpaper artwork. Only preview JPEGs include the sample controls.
const style = window.themeStyle;
const ink = { "01": "#FFFFFF", "05": "#1E2326", E: "#27221B", H: "#FFFFFF" }[style];
const isMuse = style === "E" || style === "H";
const can = document.querySelector("canvas"),
  ctx = can.getContext("2d", { alpha: false }),
  W = 1080,
  H = 2400,
  pi = Math.PI;
const raw = window.inputs.map((src) => {
  const i = new Image();
  i.src = src;
  return i;
});
window.loaded = Promise.all([
  ...raw.map((i) => i.decode()),
  ...[...document.fonts].map((f) => f.load()),
]);
const save = () => ctx.save(),
  restore = () => ctx.restore();
function box(x, y, w, h, c, r = 0) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.fillStyle = c;
  ctx.fill();
}
function circle(x, y, r, c, w = 0) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, 2 * pi);
  finish(c, w);
}
function finish(c, w) {
  if (w) {
    ctx.strokeStyle = c;
    ctx.lineWidth = w;
    ctx.stroke();
  } else {
    ctx.fillStyle = c;
    ctx.fill();
  }
}
function line(x, y, u, v, c, w, cap = "butt") {
  ctx.lineCap = cap;
  ctx.beginPath();
  ctx.moveTo(x, y);
  ctx.lineTo(u, v);
  finish(c, w);
}
function grad(y1, y2, colors, x1 = 0, x2 = 0) {
  let g = ctx.createLinearGradient(x1, y1, x2, y2);
  for (let [f, c] of colors) g.addColorStop(f, c);
  return g;
}
function path(p, c, w = 0) {
  let s = new Path2D(p);
  if (!w) {
    ctx.fillStyle = c;
    ctx.fill(s);
  } else {
    ctx.strokeStyle = c;
    ctx.lineWidth = w;
    ctx.stroke(s);
  }
}
function type(t, f, z, x, y, c, anchor = 0.5, ls = 0, fac = 1, stroke = 0) {
  save();
  ctx.font = z + "px " + f;
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  ctx.letterSpacing = ls + "px";
  ctx.fontKerning = "normal";
  const m = ctx.measureText(t),
    w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight;
  ctx.translate(x, y);
  ctx.scale(fac, 1);
  let xx = m.actualBoundingBoxLeft - w * anchor,
    yy = (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) * 0.5;
  ctx.fillStyle = c;
  ctx.fillText(t, xx, yy);
  if (stroke) {
    ctx.lineWidth = stroke;
    ctx.strokeStyle = c;
    ctx.lineJoin = "round";
    ctx.strokeText(t, xx, yy);
  }
  restore();
  return w * fac;
}
function photo(id, x, y, w, h, at = 0.5, ax = 0.5, zoom = 1) {
  const im = raw[id],
    k = zoom * Math.max(w / im.width, h / im.height),
    dw = im.width * k,
    dh = im.height * k;
  save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(im, x + (w - dw) * ax, y + (h - dh) * at, dw, dh);
  restore();
}
function grain(x, y, s, c, flip = 1) {
  save();
  ctx.translate(x, y);
  ctx.scale(s * flip, s);
  ctx.lineCap = "round";
  path("M0 0 Q-60 3 -145 -39", c, 3.6);
  for (let i = 0; i < 5; i++) {
    save();
    let f = 0.2 + i * 0.15;
    ctx.translate(-120 * f - 25 * f * f, 6 * f - 45 * f * f);
    ctx.rotate(0.03 + i * 0.085);
    ctx.scale(1 - i * 0.066, 1 - i * 0.066);
    path("M0 0 Q-27 -3 -33 -28 Q-10 -23 0 0Z", c);
    path("M-3 0 Q-27 -2 -40 17 Q-18 24 -3 0Z", c);
    restore();
  }
  path("M-117 -26 Q-153 -28 -171 -55 Q-137 -54 -117 -26", c);
  restore();
}
function noise(strength, s = 42) {
  let tile = document.createElement("canvas");
  tile.width = tile.height = 384;
  let g = tile.getContext("2d"),
    d = g.createImageData(384, 384);
  const rand = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
  for (let i = 0; i < d.data.length; i += 4) {
    let v = rand();
    d.data[i] = d.data[i + 1] = d.data[i + 2] = v > 0.5 ? 255 : 0;
    d.data[i + 3] = Math.round(Math.abs(v - 0.5) * strength);
  }
  g.putImageData(d, 0, 0);
  box(0, 0, W, H, ctx.createPattern(tile, "repeat"));
}
function sky(i) {
  const white = "#ffffff";
  // The photograph starts under a matching sky-coloured header.
  const air = [
    ["#213748", "#526c80", "#9bb6ce"],
    ["#122d4b", "#426b92", "#70a0cf"],
    ["#3d2922", "#85503a", "#b88467"],
  ][i];
  box(0, 0, W, H, air[1]);
  photo(i, 0, 462, 1080, 1938, 0.5);
  box(
    0,
    0,
    1080,
    846,
    grad(0, 846, [
      [0, air[0]],
      [0.51, air[1]],
      [0.66, air[1] + "e0"],
      [0.8, air[1] + "aa"],
      [1, air[2] + "00"],
    ]),
  );
  box(
    0,
    1260,
    W,
    1140,
    grad(1260, 2400, [
      [0, "#04101c00"],
      [0.27, "#060f1e20"],
      [0.68, "#090f19ab"],
      [1, "#091522c4"],
    ]),
  );
  const c = white;
  circle(383, 320 + shift, 5, c);
  grain(411, 1765, 0.88, c);
  grain(669, 1765, 0.85, c, -1);
  type("农历", "ps", 72, 540, 1754, c, 0.5, 10);
}
function mist(i) {
  photo(i, 0, 0, W, H, 0.5);
  ctx.translate(0, shift);
  const x = 56,
    y = 1274,
    b = 2100,
    r = 100;
  const ink = "#1e2326";
  save();
  ctx.shadowColor = "#00000025";
  ctx.shadowBlur = 55;
  ctx.shadowOffsetY = 22;
  box(x, y, W - 2 * x, b - y, "#fafafa0e", r);
  restore();
  save();
  ctx.beginPath();
  ctx.roundRect(x, y, W - 2 * x, b - y, r);
  ctx.clip();
  ctx.filter = "blur(45px)";
  photo(i, 0, -shift, W, H, 0.5);
  ctx.filter = "none";
  box(
    x,
    y,
    W - 2 * x,
    b - y,
    grad(
      y,
      b,
      [
        [0, "#ffffffe0"],
        [1, "#fffef78f"],
      ],
      x,
      W - x,
    ),
  );
  noise(10);
  restore();
  ctx.beginPath();
  ctx.roundRect(x, y, W - 2 * x, b - y, r);
  finish(
    grad(
      y,
      b,
      [
        [0, "#ffffffed"],
        [0.5, "#ffffff46"],
        [1, "#ffffffa3"],
      ],
      x,
      W - x,
    ),
    3.5,
  );
  circle(383, 1412, 6, ink);
  line(132, 1813, 948, 1813, "#17151363", 2.5);
  type("农", "ps", 65, 166, 1921, ink);
  type("历", "ps", 65, 166, 1998, ink);
}

function frame(x, y, w, h, r, fn) {
  save();
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.clip();
  fn();
  restore();
}
function paper(i) {
  // The opening shows the eave, the label on the wheel or the peppers.
  photo(i, 0, 1740, W, 660, [0.058, 0.42, 0.495][i]);
  box(
    0,
    1740,
    W,
    360,
    grad(1740, 2100, [
      [0, "#160b00ce"],
      [1, "#1e140900"],
    ]),
  );
  save();
  ctx.shadowColor = "#21150dba";
  ctx.shadowOffsetY = 14;
  ctx.shadowBlur = 26;
  ctx.beginPath();
  ctx.moveTo(0, 0);
  ctx.lineTo(0, 1885);
  // Preserve the deckled edge.
  let seed = 43;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let x = 0, n = 0; x < 1110; n++, x += 18 + rand() * 8)
    ctx.lineTo(x, 1884 + rand() * 12 + Math.cos(x / 73) * 3 + (n % 2 ? 10 : -11));
  ctx.lineTo(1080, 0);
  ctx.closePath();
  ctx.fillStyle = "#f3e1ce";
  ctx.fill();
  restore();
  save();
  ctx.clip();

  // paper.png keeps the paper margins and ornaments at their original coordinates.
  ctx.drawImage(muse, 57, 295, 149, 556, 0, 0, W, 1918);
  // Mirror blank strips of the textured margin, keeping the outer paper edges.
  for (let j = 0; j < 2; j++)
    for (let i = 0; i < 4; i++) {
      save();
      ctx.translate(i * 270 + (i % 2 ? 270 : 0), 223 + j * 847 + (j % 2 ? 847 : 0));
      ctx.scale(i % 2 ? -1 : 1, j % 2 ? -1 : 1);
      ctx.drawImage(muse, 60, 303, 154, 528, -1, -1, 272, 849);
      restore();
    }
  ctx.drawImage(muse, 52, 300, 31, 564, 0, 200, 55, 1052);
  ctx.drawImage(muse, 566, 290, 54, 556, 978, 201, 102, 1048);
  // Header, frayed edge and ornaments are purely decorative.
  ctx.drawImage(muse, 204, 109, 85, 110, 0, 0, W, 237);
  frame(0, 0, W, 242, [95, 95, 0, 0], () => ctx.drawImage(muse, 52, 107, 569, 131, 0, 0, W, 242));
  ctx.drawImage(muse, 62, 239, 186, 51, 20, 245, 350, 95);
  ctx.drawImage(muse, 462, 235, 151, 62, 778, 236, 286, 117);
  ctx.drawImage(muse, 52, 846, 39, 373, 0, 1252, 70, 648);
  ctx.drawImage(muse, 555, 1113, 66, 105, 967, 1700, 113, 204);
  ctx.drawImage(muse, 65, 1121, 179, 102, 23, 1736, 316, 167);
  noise(6, 361);
  // A red seal frames two independent day characters.
  box(812, 1024, 134, 206, "#AD2B15", 25);
  ctx.beginPath();
  ctx.roundRect(820, 1032, 118, 190, 19);
  finish("#FFF0D9", 3);
  for (let j = 0; j < 370; j++) {
    const x = 815 + rand() * 128,
      y = 1028 + rand() * 197;
    if (x < 830 || x > 928 || y < 1045 || y > 1208) circle(x, y, 0.4 + rand() * 2.1, "#FFF2DC89");
  }
  box(70, 1578, 940, 134, "#28221D");
  line(472, 1601, 472, 1689, "#fff7e1aa", 2);
  save();
  ctx.shadowColor = "#543a1738";
  ctx.shadowBlur = 19;
  ctx.shadowOffsetY = 5;
  box(384, 1745, 312, 104, "#fff7eae8", 52);
  restore();
  ctx.beginPath();
  ctx.roundRect(384, 1745, 312, 104, 52);
  finish("#fffbee", 2);
  restore();
}

function glass(i) {
  photo(i, 0, 0, W, H, 0.5);
  // Shallow depth of field, clear center.
  save();
  const tmp = document.createElement("canvas");
  tmp.width = W;
  tmp.height = H;
  const g = tmp.getContext("2d");
  g.filter = "blur(12px)";
  g.drawImage(can, 0, 0, W, H);
  g.filter = "none";
  g.globalCompositeOperation = "destination-in";
  g.fillStyle = grad(0, H, [
    [0, "white"],
    [0.24, "#ffffff00"],
    [0.4, "#ffffff00"],
    [0.66, "white"],
    [1, "white"],
  ]);
  g.fillRect(0, 0, W, H);
  ctx.drawImage(tmp, 0, 0);
  restore();
  box(
    0,
    0,
    W,
    H,
    grad(0, H, [
      [0, "#2d140d22"],
      [0.28, "#20303504"],
      [0.57, "#36242355"],
      [1, "#16080a72"],
    ]),
  );
  ctx.translate(0, shift);
  const x = 45,
    y = 1366,
    w = 990,
    h = 953,
    r = 107;
  save();
  ctx.shadowColor = "#1f09053f";
  ctx.shadowBlur = 64;
  ctx.shadowOffsetY = 22;
  box(x, y, w, h, "#ffffff16", r);
  restore();
  frame(x, y, w, h, r, () => {
    save();
    ctx.filter = "blur(44px)";
    photo(i, -10, -22 - shift, W + 20, H + 44, 0.5);
    restore();
    box(
      x,
      y,
      w,
      h,
      grad(y, y + h, [
        [0, "#2f130e50"],
        [0.4, "#241a187f"],
        [1, "#1b151650"],
      ]),
    );
    box(
      x,
      y,
      w,
      h,
      grad(
        y,
        y + h,
        [
          [0, "#ffffff60"],
          [0.17, "#ffffff19"],
          [0.58, "#ffffff30"],
          [0.95, "#ffe3ca22"],
          [1, "#ffffff70"],
        ],
        x,
        x + w,
      ),
    );
    noise(9);
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    save();
    ctx.filter = "blur(23px)";
    finish("#ffffff94", 20);
    restore();
  });
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  finish(
    grad(
      y,
      y + h,
      [
        [0, "#fffffff7"],
        [0.48, "#ffffff95"],
        [0.75, "#ffffff50"],
        [1, "#ffffffd8"],
      ],
      x,
      x + w,
    ),
    3,
  );
  line(353, 2037, 727, 2037, "#ffffffe3", 4, "round");
  for (const [x, w] of [
    [78, 302],
    [394, 374],
    [782, 220],
  ]) {
    box(x, 2089, w, 112, "#140d0b42", 56);
    box(
      x,
      2089,
      w,
      112,
      grad(2089, 2201, [
        [0, "#ffffff6d"],
        [0.42, "#ffffff27"],
        [1, "#ffffff4a"],
      ]),
      56,
    );
    ctx.beginPath();
    ctx.roundRect(x, 2089, w, 112, 56);
    finish("#ffffffbc", 2.2);
  }
}

let shift = 0;
const icons = {};
function icon(file, w, h, paint) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  g.strokeStyle = g.fillStyle = ink;
  paint(g);
  icons[file] = c;
  return c.toDataURL().split(",")[1];
}
window.makeIcons = () => ({
  "lc_cell.png": icon("lc_cell.png", 85, 42, (g) => {
    g.lineWidth = 4;
    g.beginPath();
    g.roundRect(2, 2, 73, 38, 9);
    g.stroke();
    g.beginPath();
    g.roundRect(79, 13, 6, 16, 3);
    g.fill();
  }),
  "lc_fill.png": icon("lc_fill.png", 60, 26, (g) => {
    g.beginPath();
    g.roundRect(0, 0, 60, 26, 3);
    g.fill();
  }),
  "lc_charging.png": icon("lc_charging.png", 24, 38, (g) => {
    const bolt = new Path2D("M14 0 L1 22 H10 L7 38 L24 14 H14 L19 0Z");
    if (!isMuse) {
      g.fill(bolt);
      return;
    }
    g.lineJoin = "round";
    g.lineWidth = 2;
    g.strokeStyle = "#3c2918";
    g.stroke(bolt);
    g.fillStyle = "#ffcc29";
    g.fill(bolt);
  }),
});

const muse = new Image();
if (style === "E") muse.src = window.sheet;
window.draw = (s, layers) => {
  can.width = W;
  can.height = s.height;
  shift = s.shift;
  if (isMuse) {
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
  }
  save();
  ctx.scale(1, s.height / H);
  const paint = { "01": sky, "05": mist, E: paper, H: glass }[style];
  paint(s.index);
  restore();
  for (let v of layers || []) {
    if (v.src) ctx.drawImage(icons[v.src], v.x, v.y, v.width, v.height);
    else type(v.text, v.font, v.size, v.x, v.y, v.color);
  }
  return can.toDataURL(s.file.endsWith("png") ? "image/png" : "image/jpeg", 0.92).split(",")[1];
};
