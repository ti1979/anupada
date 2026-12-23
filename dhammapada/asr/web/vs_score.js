/* Scoring of the voice search, for browsers and Node. Same calculation as asr/scripts/score_rec.py.
   emis: output of the model (log probabilities per moment and phoneme), Float32Array of length T*V
   data: vs_data.json from make_web_data.py
   use: VS.search(data, emis, T, {level:2, accents:['ja'], top:5}) → [{i, score, cand}, ...]
*/
(function (root) {
  'use strict';
  var NEG = -1e30;
  function lse(a, b) { if (a < b) { var t = a; a = b; b = t; } return b <= NEG ? a : a + Math.log1p(Math.exp(b - a)); }

  // Join the phonemes V into groups C (logsumexp), then log_softmax over the groups
  function merge(emis, T, V, cls) {
    var C = cls.n, member = cls.member, out = new Float64Array(T * C);
    var cols = []; for (var c = 0; c < C; c++) cols.push([]);
    for (var v = 0; v < V; v++) cols[member[v]].push(v);
    for (var t = 0; t < T; t++) {
      var row = t * V, o = t * C, tot = NEG;
      for (c = 0; c < C; c++) {
        var cc = cols[c], acc = NEG;
        if (!cc.length) { out[o + c] = -1e9; }
        else { for (var k = 0; k < cc.length; k++) acc = lse(acc, emis[row + cc[k]]); out[o + c] = acc; }
        tot = lse(tot, out[o + c]);
      }
      for (c = 0; c < C; c++) out[o + c] -= tot;
    }
    return out;
  }

  // CTC forward calculation: log p(target | sound); blank is 0
  // Works with probabilities scaled at every step, which gives the same value as logarithms but is much faster
  var A = new Float64Array(0), B = new Float64Array(0);
  function ctc(pr, T, C, tg) {
    var L = tg.length, S = 2 * L + 1;
    if (A.length < S) { A = new Float64Array(S * 2); B = new Float64Array(S * 2); }
    var a = A, b = B, s, t, logz = 0, sum;
    for (s = 0; s < S; s++) a[s] = 0;
    a[0] = pr[0]; if (S > 1) a[1] = pr[tg[0]];
    sum = a[0] + (S > 1 ? a[1] : 0); if (!(sum > 0)) return -Infinity;
    a[0] /= sum; if (S > 1) a[1] /= sum; logz += Math.log(sum);
    for (t = 1; t < T; t++) {
      var o = t * C, lo = Math.max(0, S - 2 * (T - t)), hi = Math.min(S, 2 * t + 2);
      if (lo > 0) b[lo - 1] = 0;
      sum = 0;
      for (s = lo; s < hi; s++) {
        var x = a[s];
        if (s > 0) x += a[s - 1];
        var lab = 0;
        if (s & 1) { lab = tg[(s - 1) >> 1]; if (s > 1 && tg[(s - 3) >> 1] !== lab) x += a[s - 2]; }
        x *= pr[o + lab]; b[s] = x; sum += x;
      }
      for (s = hi; s < S; s++) b[s] = 0;
      if (!(sum > 0)) return -Infinity;
      var inv = 1 / sum;
      for (s = lo; s < hi; s++) b[s] *= inv;
      for (s = 0; s < lo; s++) b[s] = 0;
      logz += Math.log(sum);
      var tmp = a; a = b; b = tmp;
    }
    A = a; B = b;
    var r = S > 1 ? a[S - 1] + a[S - 2] : a[S - 1];
    return r > 0 ? Math.log(r) + logz : -Infinity;
  }

  function fold(t) { return t.normalize('NFD').toLowerCase().replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, ''); }

  function decode(str) { var o = new Int32Array(str.length); for (var i = 0; i < str.length; i++) o[i] = str.charCodeAt(i) - 0x30; return o; }

  function prepare(data, level) {   // turn the readings into numbers (first time only)
    data._p = data._p || {};
    if (data._p[level]) return data._p[level];
    var rows = data.targets[level], p = [];
    for (var i = 0; i < rows.length; i++) p.push(rows[i].map(function (r) { return { tg: decode(r[0]), acc: r[1].split(',') }; }));
    return (data._p[level] = p);
  }

  function search(data, emis, T, opt) {
    opt = opt || {};
    var level = opt.level == null ? 2 : opt.level, top = opt.top || 5, bonus = opt.bonus == null ? data.bonus : opt.bonus;
    var accents = opt.accents || ['ja'], cls = data.classes[level], V = data.vocab_size;
    var lp = merge(emis, T, V, cls), C = cls.n, rows = prepare(data, level);
    var pr = new Float64Array(lp.length); for (var q = 0; q < lp.length; q++) pr[q] = Math.exp(lp[q]);
    var sc = new Float64Array(rows.length);
    for (var i = 0; i < rows.length; i++) {
      var best = -1e9, vs = rows[i];
      for (var k = 0; k < vs.length; k++) {
        var v = vs[k];
        if (v.acc[0] !== '*' && !v.acc.some(function (x) { return accents.indexOf(x) >= 0; })) continue;
        var tg = v.tg.length ? v.tg : Int32Array.of(1);
        var ll = ctc(pr, T, C, tg);
        var s = !isFinite(ll) ? -1e9 : ll + bonus * Math.max(v.tg.length, 1);
        if (s > best) best = s;
      }
      sc[i] = best;
    }
    var order = Array.from(sc.keys()).sort(function (x, y) { return sc[y] - sc[x]; });
    var res = [];
    if (opt.merge === false) res = order.slice(0, top).map(function (i) { return { i: i, score: sc[i], cand: data.cands[i], also: [] }; });
    else {   // candidates with the same spelling become one (e.g. the term citta and the chapter title Citta); their places go into "also"
      var seen = {};
      for (var k = 0; k < order.length && res.length < top; k++) {
        var c = data.cands[order[k]], key = fold(c.pali);
        if (seen[key]) { seen[key].also.push(c); continue; }
        seen[key] = { i: order[k], score: sc[order[k]], cand: c, also: [] }; res.push(seen[key]);
      }
      for (; k < order.length && k < top * 20; k++) { var c2 = data.cands[order[k]], r2 = seen[fold(c2.pali)]; if (r2) r2.also.push(c2); }
    }
    res.heard = heard(lp, T, C, cls.names);
    return res;
  }

  // ---- languages of the site (data/lang/<lang>.json, made by asr/lang/lang_search.py) ----
  // The table of a language turns the 392 symbols of the model into the sounds of that language.
  function sounds(data, table, emis, T) {
    var V = table.length, P = data.sounds.length, pr = new Float64Array(T * P);
    for (var t = 0; t < T; t++) for (var v = 0; v < V; v++) {
      var e = Math.exp(emis[t * V + v]); if (e < 1e-6) continue;
      for (var k = 0, row = table[v]; k < row.length; k++) pr[t * P + row[k][0]] += e * row[k][1];
    }
    for (var i = 0; i < pr.length; i++) pr[i] += 1e-7;
    return pr;
  }
  function squash(tg) { return tg.filter(function (x, i) { return !i || x !== tg[i - 1]; }); }

  var EDGE = 3;     // speech usually begins and ends with a clause: a stretch that cuts into one loses this much at each end
  // Best stretch of a whole text, from any word to any later word (Viterbi). Finds speech that runs over several clauses.
  function stretch(lp, T, P, x, bonus) {
    var tg = x.tg, L = tg.length, S = 2 * L + 1, a = new Float64Array(S).fill(-1e9), b = new Float64Array(S), ia = new Int32Array(S), ib = new Int32Array(S), pre = 0, s, t;
    for (t = 0; t < T; t++) {
      var o = t * P, z = lp[o];
      for (s = 0; s < S; s++) {
        var v = a[s], i = ia[s];
        if (s & 1) {
          var n = s >> 1, l = tg[n], u;
          if (a[s - 1] + bonus > v) { v = a[s - 1] + bonus; i = ia[s - 1]; }
          if (n && tg[n - 1] !== l && a[s - 2] + bonus > v) { v = a[s - 2] + bonus; i = ia[s - 2]; }
          if (x.start[n] >= 0 && pre + bonus > v) { v = pre + bonus; i = x.start[n]; }
          b[s] = v + lp[o + l];
        } else { if (s && a[s - 1] > v) { v = a[s - 1]; i = ia[s - 1]; } b[s] = v + z; }
        ib[s] = i;
      }
      pre += z; var q = a; a = b; b = q; q = ia; ia = ib; ib = q;
    }
    var best = -1e9, from = 0, to = 0;
    for (var n2 = 0; n2 < L; n2++) if (x.end[n2] >= 0) for (s = 2 * n2 + 1; s < 2 * n2 + 3; s++) if (a[s] > best) { best = a[s]; from = ia[s]; to = x.end[n2]; }
    return { score: best, from: from, to: to };
  }

  function searchLang(data, emis, T, opt) {
    opt = opt || {};
    var top = opt.top || 5, P = data.sounds.length, cands = data.cands, res = [], i;
    // one table for native speech, and for some languages a second one for learners: the better score counts
    var prs = [data.table].concat(data.learner ? [data.learner] : []).map(function (t) { return sounds(data, t, emis, T); });
    if (!data._t) {
      data._t = cands.map(function (c) { return c[2].split(' ').map(decode); });
      data._x = [];
      (data.texts || []).forEach(function (x, k) { x.slice(2).forEach(function (codes) {
        var w = codes.split(' ').map(decode), tg = [], start = [], end = [];
        w.forEach(function (q, n) { for (var j = 0; j < q.length; j++) { tg.push(q[j]); start.push(j ? -1 : n); end.push(j === q.length - 1 ? n : -1); } });
        var cut = x[1].map(function (t) { return /[.,;:!?。、！？…៕។၊။’”]\s*$/.test(t); });      // where a clause ends
        data._x.push({ k: k, cut: cut, w: w, tg: Int32Array.from(tg), start: Int32Array.from(start), end: Int32Array.from(end) }); }); });
    }
    if (typeof location !== 'undefined' && /[?&]heard\b/.test(location.search)) {      // for testing: add ?heard to the address and open the console
      var h = [], last = 0;
      for (i = 0; i < T; i++) { var b = 0; for (var k = 1; k < P; k++) if (prs[0][i * P + k] > prs[0][i * P + b]) b = k; if (b && b !== last) h.push(data.sounds[b]); last = b; }
      console.info('sounds heard: ' + h.join(' '));
    }
    function score(tg) { var ll = -Infinity; prs.forEach(function (pr) { ll = Math.max(ll, ctc(pr, T, P, tg)); }); return isFinite(ll) ? ll + data.bonus * tg.length : -1e9; }
    for (i = 0; i < cands.length; i++) {
      var c = cands[i], m = -1e9; data._t[i].forEach(function (tg, j) { m = Math.max(m, score(tg) - (j ? data.other || 0 : 0)); });
      res.push({ score: m + (c[5] || 0), text: c[0], refs: c[1].split(' '), places: c[3], pali: c[4], tg: data._t[i] });
    }
    // longer speech: stretches of the texts
    if (data._x.length && T > 60) {
      var lps = prs.map(function (pr) { return pr.map(Math.log); }), odd = function (r) { return EDGE * ((r.from && !r.x.cut[r.from - 1]) + (r.to < r.x.w.length - 1 && !r.x.cut[r.to])); };
      [].concat.apply([], lps.map(function (lp) { return data._x.map(function (x) { var r = stretch(lp, T, P, x, data.bonus); r.x = x; r.score -= odd(r); return r; }); })).sort(function (p, q) { return q.score - p.score; }).slice(0, 12 * lps.length).forEach(function (r) {
        if (r.to - r.from < 1) return;
        var tg = squash(Array.from([].concat.apply([], r.x.w.slice(r.from, r.to + 1).map(function (q) { return Array.from(q); })))), x = data.texts[r.x.k];
        res.push({ score: score(tg) + 0.5 - odd(r), text: x[1].slice(r.from, r.to + 1).join('').trim().replace(/[、,;:၊]$/, ''), refs: [x[0]], places: 1, pali: '', tg: [Int32Array.from(tg)], span: true });
      });
    }
    res.sort(function (x, y) { return y.score - x.score; });
    // leave out results that only repeat a better one (渇愛 and いう渇愛 at the same place)
    var out = [], bare = function (t) { return t.toLowerCase().replace(/[\s、。,.;:!?၊။។]/g, ''); };
    for (i = 0; i < res.length && out.length < top; i++) {
      var r = res[i], t = bare(r.text); if (r.score < -1e8) break;
      if (out.some(function (o) { var u = bare(o.text); return u === t || ((u.indexOf(t) >= 0 || t.indexOf(u) >= 0) && r.refs.every(function (f) { return o.refs.indexOf(f) >= 0; })); })) continue;
      r.sounds = r.tg.map(function (q) { return Array.from(q).map(function (k) { return data.sounds[k]; }).join(''); }); out.push(r);
    }
    return out;
  }

  function heard(lp, T, C, names) {   // sounds heard: the strongest group at each moment, without repeats and blanks
    var out = [], prev = -1;
    for (var t = 0; t < T; t++) {
      var bi = 0, bv = -Infinity;
      for (var c = 0; c < C; c++) if (lp[t * C + c] > bv) { bv = lp[t * C + c]; bi = c; }
      if (bi !== prev && bi !== 0) out.push(names[bi]);
      prev = bi;
    }
    return out.join(' ');
  }

  var VS = { search: search, searchLang: searchLang, merge: merge, ctc: ctc, prepare: prepare };
  if (typeof module !== 'undefined' && module.exports) module.exports = VS; else root.VS = VS;
})(this);
