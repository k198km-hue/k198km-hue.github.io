// D4 — 빌드된 사이트 스크립트(dist/static/app.js) 로직 검사 (Node DOM 스텁, 브라우저 없음)
// 110박자·4:00·480걸음·탭 걸음·4분 경과·목표 도착·상태 화면 7종·장소 검색을 실제로 실행해 확인한다.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const code = fs.readFileSync(path.join(here, '..', 'site', 'dist', 'static', 'app.js'), 'utf8');

function el(id, attrs = {}) {
  const cls = new Set();
  const listeners = {};
  const a = { ...attrs };
  let text = '';
  const e = {
    id, className: '', style: {}, children: [], value: '',
    get textContent() { return text; },
    set textContent(v) { text = String(v); },
    get firstChild() { return this.children[0] || null; },
    classList: { add: (c) => cls.add(c), remove: (c) => cls.delete(c), contains: (c) => cls.has(c) },
    appendChild(c) { this.children.push(c); return c; },
    removeChild(c) { this.children = this.children.filter((x) => x !== c); return c; },
    insertBefore(n) { this.children.unshift(n); return n; },
    addEventListener(t, fn) { (listeners[t] ||= []).push(fn); },
    dispatch(t) { (listeners[t] || []).forEach((f) => f()); },
    click() { (listeners.click || []).forEach((f) => f()); },
    getAttribute(k) { return a[k] ?? null; },
    setAttribute(k, v) { a[k] = v; },
    focus() {}, scrollIntoView() {}, _cls: cls,
  };
  return e;
}

function makeEnv(search = '', attrs = {}) {
  const ids = ['answer', 'stage', 'runbox', 'pulse', 'clock', 'mode', 'steps', 'beats', 'gauge', 'tap', 'stop',
    'done', 'start', 'arrival', 'state-slot', 'search-input', 'search-results', 'copy-link', 'save-place'];
  const els = Object.fromEntries(ids.map((i) => [i, el(i)]));
  els.start.setAttribute('data-target-steps', attrs.targetSteps ?? '418');
  els.start.setAttribute('data-target-name', attrs.targetName ?? '국립중앙박물관');
  const bodyAttrs = { 'data-root': '', 'data-last-success': '2027-01-01', 'data-near-km': '1.2', 'data-place': 'test' };
  const body = el('body');
  body.getAttribute = (k) => bodyAttrs[k] ?? null;
  let t = 0;
  const vib = [];
  const win = { addEventListener() {}, removeEventListener() {}, AudioContext: undefined, webkitAudioContext: undefined,
    __PLACES__: [['북한산', '북한산', 277, 1], ['국립중앙박물관', '국립중앙박물관', 418, 1], ['지리산', '지리산', 1906, 0]] };
  const sandbox = {
    document: { getElementById: (i) => els[i], createElement: () => el('new'), createTextNode: (s) => ({ textContent: s, children: [] }),
      body },
    window: win,
    navigator: { vibrate: (p) => vib.push(p), wakeLock: undefined },
    location: { search, href: 'https://example.test/', reload() {} },
    URLSearchParams,
    performance: { now: () => t },
    setInterval, clearInterval, setTimeout, clearTimeout,
    console,
  };
  sandbox.window.window = sandbox.window;
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  return { els, win, vib, setT: (v) => { t = v; } };
}

function allText(n) {
  let s = n.textContent || '';
  for (const c of n.children || []) s += ' ' + allText(c);
  return s;
}

const fails = [];
const check = (cond, msg) => { if (!cond) fails.push(msg); };

// ---------- 1) 110박자 실행 흐름
{
  const { els, vib, setT } = makeEnv('');
  check(els.clock.textContent === '4:00', `initial clock ${els.clock.textContent}`);
  check(els.steps.textContent === '480', `initial steps ${els.steps.textContent}`);
  check(els.gauge.children.length === 24, `gauge bars ${els.gauge.children.length}`);
  els.start.click();
  check(els.stage.classList.contains('on'), 'stage not on after start');
  await new Promise((r) => setTimeout(r, 1250));
  check(els.beats.textContent !== '박자 0', `beats did not advance: ${els.beats.textContent}`);
  check(vib.length >= 1, `no vibration calls: ${vib.length}`);
  setT(60000); await new Promise((r) => setTimeout(r, 150));
  check(els.clock.textContent === '3:00', `clock at 60s ${els.clock.textContent}`);
  for (let i = 0; i < 5; i++) { setT(60000 + (i + 1) * 200); els.tap.click(); }
  check(els.steps.textContent === '475', `steps after 5 taps ${els.steps.textContent}`);
  setT(241000); await new Promise((r) => setTimeout(r, 150));
  check(els.clock.textContent === '0:00', `clock at 241s ${els.clock.textContent}`);
  check(els.done.classList.contains('on'), 'done panel not shown at 4 min');
  check(els.runbox.classList.contains('over'), 'runbox not marked over');
}

// ---------- 2) 목표 걸음 도착 안내 (이 장소 AED까지 N걸음)
{
  const { els, setT } = makeEnv('', { targetSteps: '3', targetName: '테스트 AED' });
  els.start.click();
  for (let i = 0; i < 3; i++) { setT((i + 1) * 200); els.tap.click(); }
  check(els.steps.textContent === '477', `target test steps ${els.steps.textContent}`);
  check(els.arrival.classList.contains('on'), 'arrival notice not shown');
  check(allText(els.arrival).includes('걸음 도착'), `arrival text: ${allText(els.arrival)}`);
  check(allText(els.arrival).includes('테스트 AED'), `arrival name: ${allText(els.arrival)}`);
}

// ---------- 3) 상태 화면 7종
const stateExpect = {
  error: ['AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다.', '마지막 성공 자료: 2027-01-01', '다시 받기'],
  slow4: ['기기 목록을 불러오는 중입니다.'],
  slow8: ['연결이 느립니다. 저장한 목록으로 보여 드립니다.'],
  empty: ['이번 주 AI가 추천한 이 지역의 장소가 없습니다.', '질문 목록으로'],
  noaded: ['4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는', '119 전화 걸기'],
  done: ['4분이 지났습니다. 이제는 119가 먼저입니다.', '119 전화 걸기'],
  denied: ['위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다.', '장소 검색'],
};
for (const [key, expects] of Object.entries(stateExpect)) {
  const { els } = makeEnv(`?state=${key}`);
  const slot = els['state-slot'];
  check(slot.children.length === 1, `state ${key}: notice not inserted`);
  const txt = allText(slot);
  for (const e of expects) check(txt.includes(e), `state ${key}: missing "${e}" in "${txt.slice(0, 120)}"`);
  if (key === 'done') {
    check(els.done.classList.contains('on'), 'state done: done panel not on');
    check(els.clock.textContent === '0:00', `state done: clock ${els.clock.textContent}`);
  }
  if (key === 'noaded') check(txt.includes('119'), 'state noaded: 119 missing');
}

// ---------- 4) 가까운 곳 검색
{
  const { els } = makeEnv('');
  els['search-input'].value = '국립';
  els['search-input'].dispatch('input');
  const res = els['search-results'];
  check(res.children.length === 1, `search results ${res.children.length}`);
  const a = res.children[0]?.children?.[0];
  check(a && a.href && a.href.includes('p/'), `search link href ${a && a.href}`);
  check(a && a.href.includes(encodeURIComponent('국립중앙박물관')), `search link slug ${a && a.href}`);
  els['search-input'].value = '';
  els['search-input'].dispatch('input');
  check(els['search-results'].children.length === 0, 'search not cleared on empty input');
}

if (fails.length) {
  console.log(`FAIL (${fails.length})`);
  for (const f of fails) console.log(' -', f);
  process.exit(1);
}
console.log('OK — build logic test passed (110bpm run, 4:00, 480 steps, 7 states, search)');
process.exit(0);
