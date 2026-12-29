'use strict';

const $ = selector => document.querySelector(selector);
const all = selector => Array.from(document.querySelectorAll(selector));
const cards = all('.card');
const tabs = all('.switches button');
const choices = all('.choice button');
const modal = $('#style-viewer');
const scenes = tabs.map(button => button.textContent.trim());
const styles = cards.map(card => ({
  id: Number(card.dataset.style),
  name: card.querySelector('strong').textContent,
  cover: Number(card.getAttribute('href').match(/-(\d+)\.jpg$/)[1]),
  featured: Boolean(card.querySelector('em')),
}));
const descriptions = [
  '时间居上，农历居下。两束稻穗衬着月份，照片在中间铺开。',
  '照片落在一扇圆窗里。米色纸面上，宋体农历旁盖了一枚朱印。',
  '时间和农历像两道黑色画框。钟面上的橙色双点呼应下方的照片位置标记。',
  '农历沿照片右侧竖排，底色取自照片里的天空和木纹。',
  '时间、日期与电量集中在下方的磨砂面板，空出上半屏给照片。',
  '格纹胶带和手绘太阳夹着相片，下方的小圆点标记当前是第几张。',
];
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

function select(index, syncUrl = true) {
  scene = index;
  if (syncUrl) {
    const hash = paired ? '#pair' + (scene === 1 ? '' : '/' + scene) : (scene ? '#scene/' + scene : '');
    if (location.hash !== hash) history.replaceState(null, '', location.pathname + location.search + hash);
  }
  tabs.forEach((tab, i) => tab.setAttribute('aria-pressed', i === scene));
  cards.forEach((card, i) => {
    const style = styles[i];
    card.hidden = paired && !style.featured;
    if (card.hidden) return;
    const n = scene || style.cover;
    const img = card.querySelector('img');
    img.src = photo(style, n);
    img.alt = style.name + ' · ' + scenes[n];
    card.href = photo(style, n, 'img');
  });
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
tabs.forEach((tab, i) => {
  tab.onclick = () => {
    stop();
    if (!i) compare(false);
    select(i);
  };
});

function detail(index, n) {
  stop();
  activeStyle = index;
  activePhoto = n;
  const style = styles[index];
  const src = photo(style, n, 'img');
  $('#no').textContent = '0' + style.id + '　/　' + scenes[n];
  $('#name').textContent = style.name;
  $('#desc').textContent = descriptions[index];
  $('#big').dataset.style = style.id;
  $('#big img').src = src;
  $('#big img').alt = style.name + ' · ' + scenes[n];
  $('#big').href = $('#full').href = src;
  choices.forEach((button, i) => {
    button.setAttribute('aria-pressed', n === i + 1);
    button.querySelector('img').src = photo(style, i + 1);
  });
  if (!modal.open) modal.showModal();
}

function changeStyle(direction) {
  let i = activeStyle;
  do {
    i = (i + direction + cards.length) % cards.length;
  } while (cards[i].hidden);
  detail(i, activePhoto);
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
$('#prev').onclick = () => changeStyle(-1);
$('#next').onclick = () => changeStyle(1);
$('.closer').onclick = () => modal.close();
modal.onclick = event => {
  if (event.target === modal) modal.close();
};

// The four Muse concepts are frames of a single sheet, independent of photo selection.
const museModal = $('#muse-viewer');
const museCards = all('.muse-card');
let activeMuse = 0;

function showMuse(index) {
  stop();
  activeMuse = (index + museCards.length) % museCards.length;
  const card = museCards[activeMuse];
  const img = museModal.querySelector('img');
  const design = card.dataset.design;
  museModal.dataset.design = design;
  img.src = card.href;
  img.alt = card.querySelector('img').alt;
  const title = card.querySelector('.muse-label').textContent.slice(1);
  $('#muse-name').textContent = 'Muse　' + design + ' · ' + title;
  if (!museModal.open) museModal.showModal();
}

museCards.forEach((card, i) => {
  card.onclick = event => {
    if (!museModal.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showMuse(i);
  };
});
$('#muse-prev').onclick = () => showMuse(activeMuse - 1);
$('#muse-next').onclick = () => showMuse(activeMuse + 1);
$('#muse-close').onclick = () => museModal.close();
museModal.onclick = event => {
  if (event.target === museModal) museModal.close();
};

document.addEventListener('keydown', event => {
  if (!event.key.startsWith('Arrow') || event.altKey || event.metaKey || event.ctrlKey) return;
  const horizontal = ['ArrowLeft', 'ArrowRight'].includes(event.key);
  const direction = ['ArrowLeft', 'ArrowUp'].includes(event.key) ? -1 : 1;
  if (museModal.open) {
    if (!horizontal) return;
    showMuse(activeMuse + direction);
  } else if (modal.open) {
    if (horizontal) changeStyle(direction);
    else detail(activeStyle, (activePhoto + direction + 2) % 3 + 1);
  } else if (event.target.closest('#muse')) {
    if (!horizontal) return;
    const i = museCards.indexOf(event.target.closest('.muse-card'));
    museCards[i === -1 ? 0 : (i + direction + museCards.length) % museCards.length].focus();
  } else if (horizontal) {
    stop();
    const total = paired ? 3 : 4;
    const first = paired ? 1 : 0;
    select((scene - first + direction + total) % total + first);
  } else return;
  event.preventDefault();
});

function fromUrl() {
  stop();
  if (modal.open) modal.close();
  if (museModal.open) museModal.close();
  if (location.hash === '#muse') return;
  const match = location.hash.match(/^#(pair|scene)(?:\/([1-3]))?$/);
  compare(match?.[1] === 'pair');
  select(match ? Number(match[2] || 1) : 0, false);
}
window.addEventListener('hashchange', fromUrl);
fromUrl();
