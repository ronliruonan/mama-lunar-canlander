'use strict';

const $ = selector => document.querySelector(selector);
const all = selector => Array.from(document.querySelectorAll(selector));
const cards = all('.card, .muse-card');
const scenes = all('.switches button').map(b => b.textContent.trim());
const choices = all('.choice button');
const modal = $('#style-viewer');
const big = $('#big');
const source = $('#source');
const tabs = $('.switches').cloneNode(true);
tabs.setAttribute('aria-label', '在 Muse 展区切换照片');
$('#muse-switches').append(tabs);

const styles = cards.map(card => ({
  id: card.dataset.style,
  muse: Boolean(card.dataset.design),
  name: card.querySelector('strong').textContent,
  cover: Number(card.getAttribute('href').match(/-(\d+)\.jpg$/)[1]),
  featured: Boolean(card.querySelector('em')),
}));
const descriptions = {
  1: '时间居上，农历居下。两束稻穗衬着月份，照片在中间铺开。',
  2: '照片落在一扇圆窗里。米色纸面上，宋体农历旁盖了一枚朱印。',
  3: '时间和农历像两道黑色画框。钟面上的橙色双点呼应下方的照片位置标记。',
  4: '农历沿照片右侧竖排，底色取自照片里的天空和木纹。',
  5: '时间、日期与电量集中在下方的磨砂面板，空出上半屏给照片。',
  6: '格纹胶带和手绘太阳夹着相片，下方的小圆点标记当前是第几张。',
  E: '朱红大字印在旧日历上，沿着撕开的纸边，露出照片里的一角。',
  F: '一轮满月托起时钟，照片融入下方的夜色，金色农历沿右侧竖排。',
  G: '黑色时钟斜穿画面，三原色几何色块之间留出照片的细节。',
  H: '照片从清晰过渡到柔焦。白色时钟和暖黄农历落在一块透光的玻璃上。',
};
const photo = (style, scene, size = 'thumb') => size + '/' + style.id + '-' + scene + '.jpg';
let scene = 0;
let paired = false;
let activeStyle = 0;
let activePhoto = 1;
let timer;

for (const screen of all('.screen')) {
  screen.insertAdjacentHTML('beforeend', '<svg class="sim" viewBox="0 0 1080 2400" aria-hidden="true"><use href="#system"/></svg>');
}
function setAction(button, pressed, symbol, label) {
  button.setAttribute('aria-pressed', pressed);
  button.querySelector('use').setAttribute('href', '#' + symbol);
  button.querySelector('span').textContent = label;
}

function select(index, syncUrl = true, inMuse = false) {
  scene = index;
  if (syncUrl) {
    let hash = scene ? '#scene/' + scene : '';
    if (paired) hash = '#pair' + (scene === 1 ? '' : '/' + scene);
    if (inMuse) hash = scene ? '#muse/' + scene : '#muse';
    if (location.hash !== hash) history.replaceState(null, '', location.pathname + location.search + hash);
  }
  for (const group of all('.switches')) {
    group.querySelectorAll('button').forEach((tab, i) => tab.setAttribute('aria-pressed', i === scene));
  }
  cards.forEach((card, i) => {
    const style = styles[i];
    card.hidden = paired && !style.muse && !style.featured;
    if (card.hidden) return;
    const n = scene || style.cover;
    const img = card.querySelector('img');
    img.src = photo(style, n);
    img.alt = style.name + ' · ' + scenes[n];
    card.href = photo(style, n, 'img');
    card.setAttribute('aria-label', style.name + ' · ' + scenes[n] + '，打开三张照片预览');
    card.setAttribute('aria-haspopup', 'dialog');
  });
  $('#muse-link').href = scene ? '#muse/' + scene : '#muse';
}

function stop() {
  clearInterval(timer);
  timer = null;
  setAction($('#play'), false, 'play-mark', '轮换照片');
}
function compare(enabled) {
  paired = enabled;
  $('#collection').classList.toggle('compare', paired);
  setAction($('#pair'), paired, paired ? 'tiles' : 'compare', paired ? '返回六款' : '对比精选');
}
$('#pair').onclick = () => {
  stop();
  compare(!paired);
  select(paired ? scene || 1 : 0);
};
$('#icons').onclick = () => {
  $('#icons').setAttribute('aria-pressed', document.body.classList.toggle('show'));
};
$('#play').onclick = () => {
  if (timer) return stop();
  setAction($('#play'), true, 'pause-mark', '暂停轮换');
  if (!scene) select(1);
  timer = setInterval(() => select(scene % 3 + 1), 4000);
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden) stop();
});
for (const group of all('.switches')) {
  const inMuse = Boolean(group.closest('#muse'));
  group.querySelectorAll('button').forEach((tab, i) => {
    tab.onclick = () => {
      stop();
      if (!i || inMuse) compare(false);
      select(i, true, inMuse);
    };
  });
}

function detail(index, n, original = false) {
  stop();
  activeStyle = index;
  activePhoto = n;
  const style = styles[index];
  const label = style.muse ? 'Muse ' + style.id : '0' + style.id;
  const name = original ? '原稿' : scenes[n];
  const src = original ? $('#muse-original').getAttribute('href') : photo(style, n, 'img');
  $('#no').textContent = label + '　/　' + name;
  $('#name').textContent = style.name;
  $('#desc').textContent = original ? 'Muse 四款设计原稿中的单款。点选下方照片，查看对应的适配效果。' : descriptions[style.id];
  source.hidden = !style.muse;
  source.setAttribute('aria-pressed', original);
  source.textContent = original ? '返回照片' : '对照原稿';
  big.dataset.style = style.id;
  big.dataset.design = style.id;
  const frame = big.querySelector('.muse-frame');
  const screen = big.querySelector('.screen');
  frame.hidden = !original;
  screen.hidden = original;
  const img = (original ? frame : screen).querySelector('img');
  img.alt = style.name + ' · ' + name;
  img.src = src;
  big.href = $('#full').href = src;
  big.title = $('#full').textContent = original ? '完整原稿' : '查看大图';
  choices.forEach((button, i) => {
    button.setAttribute('aria-pressed', !original && n === i + 1);
    button.querySelector('img').src = photo(style, i + 1);
  });
  if (!modal.open) modal.showModal();
}
function changeStyle(direction) {
  let i = activeStyle;
  do {
    i = (i + direction + cards.length) % cards.length;
  } while (cards[i].hidden || (paired && styles[i].muse !== styles[activeStyle].muse));
  detail(i, activePhoto);
}
function changePhoto(direction) {
  detail(activeStyle, (activePhoto + direction + 2) % 3 + 1);
}
cards.forEach((card, i) => {
  card.onclick = event => {
    if (!modal.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    detail(i, scene || styles[i].cover);
  };
});
choices.forEach((button, i) => {
  button.onclick = () => detail(activeStyle, i + 1);
});
source.onclick = () => detail(activeStyle, activePhoto, source.getAttribute('aria-pressed') !== 'true');
$('#prev').onclick = () => changeStyle(-1);
$('#next').onclick = () => changeStyle(1);
$('.closer').onclick = () => modal.close();
modal.onclick = event => {
  if (event.target === modal) modal.close();
};

// A swipe changes the photo. A tap still opens the full-resolution preview.
let touch;
let swiped = false;
big.addEventListener('touchstart', e => {
  swiped = false;
  touch = e.touches.length === 1 ? e.touches[0] : null;
}, { passive: true });
big.addEventListener('touchcancel', () => { touch = null; });
big.addEventListener('touchend', e => {
  if (!touch) return;
  const dx = e.changedTouches[0].clientX - touch.clientX;
  const dy = e.changedTouches[0].clientY - touch.clientY;
  touch = null;
  if (Math.abs(dx) < 36 || Math.abs(dx) < 1.4 * Math.abs(dy)) return;
  swiped = true;
  changePhoto(dx < 0 ? 1 : -1);
}, { passive: true });
big.addEventListener('click', e => {
  if (swiped && e.detail) e.preventDefault();
  swiped = false;
});

document.addEventListener('keydown', event => {
  if (!event.key.startsWith('Arrow') || event.altKey || event.metaKey || event.ctrlKey) return;
  const horizontal = ['ArrowLeft', 'ArrowRight'].includes(event.key);
  const direction = ['ArrowLeft', 'ArrowUp'].includes(event.key) ? -1 : 1;
  if (modal.open) {
    if (horizontal) changeStyle(direction);
    else changePhoto(direction);
  } else if (horizontal) {
    stop();
    const inMuse = Boolean(event.target.closest('#muse'));
    if (inMuse) compare(false);
    const total = paired ? 3 : 4;
    const first = paired ? 1 : 0;
    const next = (scene - first + direction + total) % total + first;
    select(next, true, inMuse);
    if (event.target.closest('.switches')) event.target.closest('.switches').children[next].focus();
  } else return;
  event.preventDefault();
});
$('#muse-link').addEventListener('click', () => {
  if (location.hash === $('#muse-link').hash) $('#muse').scrollIntoView();
});
function fromUrl() {
  stop();
  if (modal.open) modal.close();
  const match = location.hash.match(/^#(pair|scene|muse)(?:\/([1-3]))?$/);
  const inMuse = match?.[1] === 'muse';
  compare(match?.[1] === 'pair');
  select(match ? Number(match[2] || (inMuse ? 0 : 1)) : 0, false);
  if (inMuse) $('#muse').scrollIntoView({block:'start'});
}
window.addEventListener('hashchange', fromUrl);
fromUrl();
