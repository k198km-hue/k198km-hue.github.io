// D1 프로토타입 스크립트 로직 검사 (Node, DOM 스텁) — 브라우저 없이 110박자·걸음·4분 경과를 실제 실행
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '..', 'site', 'prototype.html'), 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('no script'); process.exit(1); }
const code = m[1];

function el(id) {
  const cls = new Set();
  const listeners = {};
  let text = '';
  const e = {
    id, className: '', style: {}, children: [],
    get textContent() { return text; },
    set textContent(v) { text = String(v); },
    classList: { add: (c) => cls.add(c), remove: (c) => cls.delete(c), contains: (c) => cls.has(c) },
    appendChild(c) { this.children.push(c); return c; },
    addEventListener(t, fn) { (listeners[t] ||= []).push(fn); },
    click() { (listeners.click || []).forEach((f) => f()); },
    insertBefore(n) { this.children.unshift(n); return n; },
    scrollIntoView() {},
    _cls: cls,
  };
  return e;
}
const ids = ['answer', 'stage', 'runbox', 'pulse', 'clock', 'mode', 'steps', 'beats', 'gauge', 'tap', 'stop', 'done', 'start'];
const els = Object.fromEntries(ids.map((i) => [i, el(i)]));

let t = 0;
let vib = [];
const win = {
  addEventListener() {}, removeEventListener() {},
  AudioContext: undefined, webkitAudioContext: undefined,
};
const sandbox = {
  document: {
    getElementById: (i) => els[i],
    createElement: () => el('new'),
  },
  window: win,
  navigator: { vibrate: (p) => vib.push(p), wakeLock: undefined },
  location: { search: '' },
  URLSearchParams,
  performance: { now: () => t },
  setInterval, clearInterval, setTimeout, clearTimeout,
  console,
};
sandbox.window.window = sandbox.window;

vm.createContext(sandbox);
vm.runInContext(code, sandbox);

const out = {};
// 1) 초기 화면
out.initial = { clock: els.clock.textContent, steps: els.steps.textContent, gaugeBars: els.gauge.children.length };
// 2) 시작
els.start.click();
out.afterStart = { stageOn: els.stage.classList.contains('on'), answerHidden: els.answer.style.display };
await new Promise((r) => setTimeout(r, 1250)); // 실제 1.25초 → 박자 2~3회, 시계는 t=0 그대로(가짜 시계)
out.beatsAfter1250ms = els.beats.textContent;
out.vibrations = vib.length;
// 3) 시간 진행: t를 60초로 → 시계 3:00
t = 60000; await new Promise((r) => setTimeout(r, 150));
out.clockAt60s = els.clock.textContent;
// 4) 탭 5회 (180ms 쿨다운)
for (let i = 0; i < 5; i++) { t += 200; els.tap.click(); }
out.stepsAfter5Taps = els.steps.textContent;
// 5) 4분 경과: t=241000
t = 241000; await new Promise((r) => setTimeout(r, 150));
out.after240s = { clock: els.clock.textContent, doneOn: els.done.classList.contains('on'), runboxOver: els.runbox.classList.contains('over'), stageVisible: els.stage.classList.contains('on') };
console.log(JSON.stringify(out, null, 1));
const ok = out.initial.clock === '4:00' && out.initial.steps === '480' && out.initial.gaugeBars === 24
  && out.afterStart.stageOn && out.beatsAfter1250ms !== '박자 0' && out.vibrations >= 1
  && out.clockAt60s === '3:00' && out.stepsAfter5Taps === '475'
  && out.after240s.clock === '0:00' && out.after240s.doneOn;
console.log(ok ? 'OK' : 'FAIL');
process.exit(ok ? 0 : 1);
