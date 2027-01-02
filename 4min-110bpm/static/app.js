/* 4분 110박자 — 첫 화면·장소 페이지 공용 스크립트
   - 110bpm(545.45ms) 진동·소리·펄스, 4:00 카운트다운, 480걸음 게이지
   - 걸음: DeviceMotion 가속도 피크 → 안 되면 화면 탭(1탭=1걸음)
   - ?state=error|slow4|slow8|empty|noaded|done|denied 상태 화면
   - 장소 검색(정적 색인 window.__PLACES__)
*/
(function () {
  'use strict';
  var PERIOD = 60000 / 110;   // 545.45ms
  var TOTAL_MS = 240000;      // 4:00
  var TOTAL_STEPS = 480;      // 4분 × 120걸음/분
  var $ = function (id) { return document.getElementById(id); };
  var body = document.body;
  var rootPrefix = body ? (body.getAttribute('data-root') || '') : '';
  var gauge = $('gauge');
  if (gauge) { for (var i = 0; i < 24; i++) gauge.appendChild(document.createElement('i')); }

  var running = false, beatTimer = null, rafTimer = null, audioCtx = null;
  var startAt = 0, beats = 0, steps = TOTAL_STEPS, lastStepAt = 0, motionOn = false, arrived = false;
  var startBtn = $('start');
  var targetSteps = startBtn ? parseInt(startBtn.getAttribute('data-target-steps') || '0', 10) : 0;
  var targetName = startBtn ? (startBtn.getAttribute('data-target-name') || '') : '';

  render();

  function fmt(ms) {
    var s = Math.max(0, Math.ceil(ms / 1000));
    var m = Math.floor(s / 60); s = s % 60;
    return m + ':' + (s < 10 ? '0' : '') + s;
  }
  function render() {
    var left = running ? Math.max(0, TOTAL_MS - (performance.now() - startAt)) : TOTAL_MS;
    if ($('clock')) $('clock').textContent = fmt(left);
    if ($('steps')) $('steps').textContent = String(steps);
    if ($('beats')) $('beats').textContent = '박자 ' + beats;
    if (gauge) {
      var onN = Math.ceil(24 * steps / TOTAL_STEPS);
      var bars = gauge.children;
      for (var j = 0; j < bars.length; j++) bars[j].className = j < onN ? '' : 'off';
    }
    if (running && !arrived && targetSteps > 0 && targetSteps <= TOTAL_STEPS && (TOTAL_STEPS - steps) >= targetSteps) {
      arrived = true;
      var arr = $('arrival');
      if (arr) {
        arr.textContent = '이 장소의 AED까지 ' + targetSteps + '걸음 도착 — ' + targetName + '. 이제 주변에서 AED를 찾으세요.';
        arr.classList.add('on');
      }
      try { if (navigator.vibrate) navigator.vibrate([120, 60, 120]); } catch (e) {}
    }
    if (running && (left <= 0 || steps <= 0)) finish();
  }
  function click() {
    try {
      if (!audioCtx) { var AC = window.AudioContext || window.webkitAudioContext; if (AC) audioCtx = new AC(); }
      if (!audioCtx) return;
      var o = audioCtx.createOscillator(), g = audioCtx.createGain();
      o.type = 'sine'; o.frequency.value = 880;
      g.gain.setValueAtTime(0.0001, audioCtx.currentTime);
      g.gain.exponentialRampToValueAtTime(0.22, audioCtx.currentTime + 0.004);
      g.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.03);
      o.connect(g); g.connect(audioCtx.destination);
      o.start(); o.stop(audioCtx.currentTime + 0.035);
    } catch (e) {}
  }
  function beat() {
    beats++;
    try { if (navigator.vibrate) navigator.vibrate(40); } catch (e) {}
    click();
    var p = $('pulse');
    if (p) {
      p.classList.add('beat');
      setTimeout(function () { p.classList.remove('beat'); }, 90);
    }
  }
  function addStep() {
    if (!running) return;
    var t = performance.now();
    if (t - lastStepAt < 180) return;
    lastStepAt = t;
    if (steps > 0) steps--;
    render();
  }
  function onMotion(ev) {
    var a = ev.accelerationIncludingGravity || ev.acceleration;
    if (!a) return;
    var mag = Math.sqrt((a.x || 0) * (a.x || 0) + (a.y || 0) * (a.y || 0) + (a.z || 0) * (a.z || 0));
    if (mag > 12.2) addStep();
  }
  function noMotionMessage() {
    if ($('mode')) $('mode').textContent = '이 기기에서는 걸음을 세지 못합니다. 화면을 두 번씩 탭하세요.';
  }
  function startMotion() {
    function listen() {
      window.addEventListener('devicemotion', onMotion, false);
      motionOn = true;
      if ($('mode')) $('mode').textContent = '걸음은 기기 움직임으로 셉니다 · 탭도 됩니다 · 110회/분';
    }
    if (typeof DeviceMotionEvent !== 'undefined' && typeof DeviceMotionEvent.requestPermission === 'function') {
      DeviceMotionEvent.requestPermission().then(function (res) {
        if (res === 'granted') listen(); else noMotionMessage();
      }).catch(function () { noMotionMessage(); });
    } else if (typeof window.DeviceMotionEvent !== 'undefined') {
      listen();
    } else {
      noMotionMessage();
    }
  }
  function start() {
    if (running) return;
    running = true; beats = 0; steps = TOTAL_STEPS; startAt = performance.now(); lastStepAt = 0; arrived = false;
    if ($('arrival')) $('arrival').classList.remove('on');
    if ($('answer')) $('answer').style.display = 'none';
    if ($('stage')) $('stage').classList.add('on');
    if ($('done')) $('done').classList.remove('on');
    if ($('runbox')) $('runbox').classList.remove('over');
    if ($('clock')) $('clock').classList.remove('over');
    render(); beat(); startMotion();
    beatTimer = setInterval(beat, PERIOD);
    rafTimer = setInterval(render, 100);
    if (navigator.wakeLock && navigator.wakeLock.request) { navigator.wakeLock.request('screen').catch(function () {}); }
  }
  function finish() {
    if (!running) return;
    running = false; clearInterval(beatTimer); clearInterval(rafTimer);
    window.removeEventListener('devicemotion', onMotion, false);
    try { if (navigator.vibrate) navigator.vibrate([200, 80, 200]); } catch (e) {}
    if ($('clock')) { $('clock').textContent = '0:00'; $('clock').classList.add('over'); }
    if ($('runbox')) $('runbox').classList.add('over');
    if ($('done')) $('done').classList.add('on');
    if ($('done') && $('done').scrollIntoView) $('done').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
  function stop() {
    running = false; clearInterval(beatTimer); clearInterval(rafTimer);
    window.removeEventListener('devicemotion', onMotion, false);
    if ($('stage')) $('stage').classList.remove('on');
    if ($('answer')) $('answer').style.display = '';
    if ($('done')) $('done').classList.remove('on');
  }
  if (startBtn) startBtn.addEventListener('click', start);
  if ($('tap')) $('tap').addEventListener('click', addStep);
  if ($('stop')) $('stop').addEventListener('click', stop);

  // ---- 상태 화면 (?state=...) — 모든 키가 실제로 동작한다
  var stateCopy = {
    error: 'AED 목록을 받지 못했습니다. 지금은 119에 신고가 먼저입니다.',
    slow4: '기기 목록을 불러오는 중입니다.',
    slow8: '연결이 느립니다. 저장한 목록으로 보여 드립니다.',
    empty: '이번 주 AI가 추천한 이 지역의 장소가 없습니다.',
    noaded: '4분(480걸음) 안에 AED가 없습니다. 가장 가까운 기기는 {km}km — 그때는 119가 먼저입니다.',
    done: '4분이 지났습니다. 이제는 119가 먼저입니다.',
    denied: '위치를 켜지 않아도 장소 이름으로 찾을 수 있습니다.'
  };

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function applyState(key) {
    var box = el('div', 'notice');
    box.id = 'state-notice';
    var km = body ? (body.getAttribute('data-near-km') || '1.2') : '1.2';
    var last = body ? (body.getAttribute('data-last-success') || '') : '';
    var msg = stateCopy[key];
    if (!msg) { box.textContent = '알 수 없는 state: ' + key; }
    box.appendChild(el('div', 'q', msg.replace('{km}', km)));
    var act = el('div', 'act');
    if (key === 'error') {
      box.appendChild(el('div', 'small', '마지막 성공 자료: ' + last));
      var retry = el('button', '', '다시 받기');
      retry.type = 'button';
      retry.addEventListener('click', function () { if (location.reload) location.reload(); });
      act.appendChild(retry);
    } else if (key === 'empty') {
      var toQ = el('a', '', '질문 목록으로');
      toQ.href = rootPrefix + 'q/';
      act.appendChild(toQ);
    } else if (key === 'noaded') {
      var call = el('a', 'call', '119 전화 걸기');
      call.href = 'tel:119';
      act.appendChild(call);
      var toNone = el('a', '', '4분 밖 장소 목록');
      toNone.href = rootPrefix + 'aed/none/';
      act.appendChild(toNone);
    } else if (key === 'done') {
      var call2 = el('a', 'call', '119 전화 걸기');
      call2.href = 'tel:119';
      act.appendChild(call2);
      if ($('answer')) $('answer').style.display = 'none';
      if ($('stage')) $('stage').classList.add('on');
      if ($('runbox')) $('runbox').classList.add('over');
      if ($('clock')) { $('clock').textContent = '0:00'; $('clock').classList.add('over'); }
      if ($('done')) $('done').classList.add('on');
    } else if (key === 'denied') {
      var toSearch = el('a', '', '장소 검색');
      toSearch.href = '#search';
      toSearch.addEventListener('click', function () { if ($('search-input')) $('search-input').focus(); });
      act.appendChild(toSearch);
    }
    if (act.children.length) box.appendChild(act);
    var slot = $('state-slot');
    if (slot) slot.insertBefore(box, slot.firstChild);
    else if (body) body.insertBefore(box, body.firstChild);
  }
  var stateKey = null;
  try { stateKey = new URLSearchParams(location.search).get('state'); } catch (e) {}
  if (stateKey) applyState(stateKey);

  // ---- 가까운 곳 검색
  var input = $('search-input'), results = $('search-results');
  if (input && results && window.__PLACES__) {
    input.addEventListener('input', function () {
      var v = input.value.trim().toLowerCase();
      while (results.firstChild) results.removeChild(results.firstChild);
      if (!v) return;
      var hits = window.__PLACES__.filter(function (p) {
        return p[0].toLowerCase().indexOf(v) !== -1 || p[1].toLowerCase().indexOf(v) !== -1;
      }).slice(0, 8);
      if (!hits.length) {
        results.appendChild(el('li', 'muted', '찾는 장소가 없습니다. 다른 이름으로 찾아보세요.'));
        return;
      }
      hits.forEach(function (p) {
        var li = el('li');
        var a = el('a', '', p[0]);
        a.href = rootPrefix + 'p/' + encodeURIComponent(p[1]) + '/';
        li.appendChild(a);
        li.appendChild(document.createTextNode(' — ' + (p[3] ? p[2] + '걸음' : '가장 가까운 AED ' + p[2] + '걸음(4분 초과)')));
        results.appendChild(li);
      });
    });
  }

  // ---- 저장한 장소 (localStorage, 이 기기에만)
  var savedUl = $('saved-list'), savedSec = $('saved');
  function renderSaved() {
    if (!savedUl || !window.__PLACES__) return;
    while (savedUl.firstChild) savedUl.removeChild(savedUl.firstChild);
    var saved = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('4min110:') === 0 && k.length > 8 && localStorage.getItem(k)) {
          var sl = k.slice(8);
          for (var j = 0; j < window.__PLACES__.length; j++) {
            if (window.__PLACES__[j][1] === sl) { saved.push(window.__PLACES__[j]); break; }
          }
        }
      }
    } catch (e) {}
    if (!saved.length) { if (savedSec) savedSec.hidden = true; return; }
    saved.sort(function (a, b) { return (a[3] === b[3]) ? 0 : (a[3] ? -1 : 1); });
    saved.forEach(function (p) {
      var li = el('li');
      var a = el('a', '', p[0]);
      a.href = rootPrefix + 'p/' + encodeURIComponent(p[1]) + '/';
      li.appendChild(a);
      li.appendChild(document.createTextNode(' — ' + (p[3] ? p[2] + '걸음' : '가장 가까운 AED ' + p[2] + '걸음(4분 초과)')));
      savedUl.appendChild(li);
    });
    if (savedSec) savedSec.hidden = false;
  }
  renderSaved();

  // ---- 링크 복사·저장
  var copyBtn = $('copy-link');
  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      try {
        navigator.clipboard.writeText(location.href).then(function () { copyBtn.textContent = '복사됨'; });
      } catch (e) {}
    });
  }
  var saveBtn = $('save-place');
  if (saveBtn) {
    var key = '4min110:' + (body ? body.getAttribute('data-place') || '' : '');
    try { if (window.localStorage && localStorage.getItem(key)) saveBtn.textContent = '저장됨'; } catch (e) {}
    saveBtn.addEventListener('click', function () {
      try { localStorage.setItem(key, '1'); saveBtn.textContent = '저장됨'; renderSaved(); } catch (e) {}
    });
  }
})();
