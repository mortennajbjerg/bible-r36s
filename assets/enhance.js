/* Bible – optional JavaScript enhancements.
 *
 * The site works entirely without JavaScript (plain links). If the browser
 * supports JS (Chrome/Firefox on PC, phone or handheld), you also get:
 *   - arrow keys / d-pad: change chapter
 *   - + / - : larger or smaller text
 *   - t : switch colour theme
 *   - b : book list, v : version list
 *   - remembers where you are and offers "Continue" on the front page
 * Everything is wrapped in try/catch so a simple browser does not crash.
 */
(function () {
  try {
    var doc = document, root = doc.documentElement;
    var body = doc.body;
    if (!body || !body.getAttribute) return;

    var KEY = 'bibel.v1.';

    function save(k, v) { try { localStorage.setItem(KEY + k, v); } catch (e) {} }
    function load(k) { try { return localStorage.getItem(KEY + k); } catch (e) { return null; } }

    function cls(el, name, on) {
      var list = (el.className || '').split(/\s+/);
      var out = [], found = false, i;
      for (i = 0; i < list.length; i++) {
        if (!list[i]) continue;
        if (list[i] === name) { found = true; if (!on) continue; }
        out.push(list[i]);
      }
      if (on && !found) out.push(name);
      el.className = out.join(' ');
    }

    /* ---------- appearance ---------- */

    var sizes = ['fs-s', 'fs-m', 'fs-l', 'fs-xl', 'fs-xxl', 'fs-3xl', 'fs-4xl'];
    var themes = ['th-light', 'th-sepia', 'th-dark', 'th-latte', 'th-frappe', 'th-macchiato', 'th-mocha'];

    function applyChoice(setName, options, key, fallback) {
      var stored = load(key) || fallback;
      if (!root.className) root.className = '';
      // remove all classes in the set, set the chosen one
      for (var i = 0; i < options.length; i++) cls(root, options[i], options[i] === stored);
      return stored;
    }

    var curSize = applyChoice('size', sizes, 'size', 'fs-m');
    var curTheme = applyChoice('theme', themes, 'theme', 'th-light');
    cls(root, 'js-ok', true);

    function cycle(list, current) {
      for (var i = 0; i < list.length; i++) {
        if (list[i] === current) return list[(i + 1) % list.length];
      }
      return list[0];
    }

    function setSize(s) { curSize = s; save('size', s); applyChoice('size', sizes, 'size', s); }
    function setTheme(t) { curTheme = t; save('theme', t); applyChoice('theme', themes, 'theme', t); }

    /* ---------- navigation ---------- */

    function hrefOf(rel) {
      var l = doc.getElementsByTagName('link'), i;
      for (i = 0; i < l.length; i++) {
        if (l[i].getAttribute('rel') === rel && l[i].getAttribute('href')) return l[i].getAttribute('href');
      }
      return null;
    }

    function go(rel) { var h = hrefOf(rel); if (h) location.href = h; }

    var ver = body.getAttribute('data-ver');
    var book = body.getAttribute('data-book');
    var ch = body.getAttribute('data-ch');
    var bookName = body.getAttribute('data-bookname') || '';

    if (ver && book && ch) {
      save('pos', ver + '/' + book + '/' + ch);
      save('posname', bookName + ' ' + parseInt(ch, 10));
      save('ver', ver);
    }

    /* scroll to verse if there is a #vNN in the address */
    try {
      var hash = location.hash;
      if (hash && hash.length > 2) {
        var el = doc.getElementById(hash.substring(1));
        if (el && el.scrollIntoView) el.scrollIntoView();
      }
    } catch (e) {}

    /* "Continue" on the front page */
    var resume = doc.getElementById('resume');
    if (resume) {
      var pos = load('pos'), posname = load('posname');
      if (pos) {
        var parts = pos.split('/');
        resume.setAttribute('href', parts[0] + '/b' + parts[1] + '-c' + parts[2] + '.html');
        if (posname) resume.innerHTML = 'Continue: ' + posname;
      }
    }

    /* ---------- keyboard ---------- */

    doc.onkeydown = function (ev) {
      var e = ev || window.event;
      var k = e.key || e.keyCode;
      var handled = true;

      if (k === 'ArrowRight' || k === 'Right' || k === 39) { go('next'); }
      else if (k === 'ArrowLeft' || k === 'Left' || k === 37) { go('prev'); }
      else if (k === '+' || k === '=' || k === 187 || k === 107) { setSize(cycle(sizes, curSize)); }
      else if (k === '-' || k === '_' || k === 189 || k === 109) { setSize(cycle(sizes.slice().reverse(), curSize)); }
      else if (k === 't' || k === 'T') { setTheme(cycle(themes, curTheme)); }
      else if (k === 'b' || k === 'B') { var bl = doc.getElementById('booklist'); if (bl) location.href = bl.getAttribute('href'); }
      else if (k === 'v' || k === 'V') { var vl = doc.getElementById('verlist'); if (vl) location.href = vl.getAttribute('href'); }
      else if (k === 'f' || k === 'F') {
        try {
          if (doc.webkitFullscreenElement || doc.fullscreenElement) {
            (doc.exitFullscreen || doc.webkitExitFullscreen).call(doc);
          } else {
            var t = doc.body;
            (t.requestFullscreen || t.webkitRequestFullscreen).call(t);
          }
        } catch (e2) {}
      }
      else handled = false;

      if (handled && e.preventDefault) e.preventDefault();
      return !handled;
    };

    /* ---------- gamepad (if the browser supports it) ---------- */

    if (navigator.getGamepads) {
      var prev = {};
      setInterval(function () {
        try {
          var pads = navigator.getGamepads();
          for (var p = 0; p < pads.length; p++) {
            var gp = pads[p];
            if (!gp || !gp.buttons) continue;
            var map = [
              [14, 'prev'], [4, 'prev'],   // d-pad left / L1
              [15, 'next'], [5, 'next'],   // d-pad right / R1
              [2, 'v'],                    // X -> version list
              [3, 'b']                     // Y -> book list
            ];
            for (var i = 0; i < map.length; i++) {
              var idx = map[i][0], act = map[i][1];
              var pressed = gp.buttons[idx] && gp.buttons[idx].pressed;
              var key = p + ':' + idx;
              if (pressed && !prev[key]) {
                if (act === 'prev') go('prev');
                else if (act === 'next') go('next');
                else {
                  var l = doc.getElementById(act === 'b' ? 'booklist' : 'verlist');
                  if (l) location.href = l.getAttribute('href');
                }
              }
              prev[key] = pressed;
            }
          }
        } catch (e) {}
      }, 120);
    }
  } catch (err) { /* no JS – the site still works */ }
})();
