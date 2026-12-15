// FestiGuide, outils : Explorer (filtres, carte), Artistes, Comparer, Ma liste.
// Tout est calculé dans le navigateur à partir de index-festivals.js. Rien n'est envoyé.
(function () {
  'use strict';
  var I = window.FG_INDEX;
  if (!I) return;
  var F = I.f, par = {};
  F.forEach(function (f, i) { f.k0 = i; par[f.s] = f; });
  var $ = function (id) { return document.getElementById(id); };
  function norm(s) { return (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); }
  function el(t, cls, txt) { var e = document.createElement(t); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function pl(n, mot) { return n + ' ' + mot + (n > 1 ? 's' : ''); }
  function km(a, b) {
    var r = Math.PI / 180, x = Math.sin((b[0] - a[0]) * r / 2), y = Math.sin((b[1] - a[1]) * r / 2);
    return 12742 * Math.asin(Math.sqrt(x * x + Math.cos(a[0] * r) * Math.cos(b[0] * r) * y * y));
  }
  function prixTxt(f) { return f.xl ? f.xl + (f.xd ? ' ' + f.xd : '') : 'Prix non relevé'; }
  function params() { return new URLSearchParams(location.search); }
  function poseUrl(p) { var s = p.toString(); history.replaceState(history.state, '', location.pathname + (s ? '?' + s : '') + location.hash); }

  // ---------- Explorer ----------
  (function () {
    var form = $('x-form');
    if (!form) return;
    var E = form.elements, grid = $('grid'), cartes = {}, PAS = 24, max = PAS, ici = null, vue = 'liste', res = [], trie = false;
    grid.querySelectorAll('.card').forEach(function (c) { cartes[c.dataset.s] = c; });
    var NOMS = ['q', 'style', 'mois', 'du', 'au', 'pays', 'region', 'zone', 'budget', 'type', 'rayon', 'camping', 'dates', 'lineup', 'tri'];
    var LAB = { camping: 'Avec camping', dates: 'Dates confirmées', lineup: 'Programmation annoncée' };
    var val = function (n) { var x = E[n]; return x.type === 'checkbox' ? (x.checked ? '1' : '') : x.value.trim(); };
    function mettre(n, v) { var x = E[n]; if (x.type === 'checkbox') x.checked = v === '1'; else x.value = v; if (x.value !== v && x.type !== 'checkbox') x.value = ''; }
    var corr = '';
    function filtre() {
      var t = val('q'), v = {}, r = window.FG_RECH(t), ok = {}; // artistes annoncés seulement : une ancienne programmation ne fait jamais ressortir un festival
      corr = r.corr; r.l.forEach(function (f) { ok[f.k0] = 1; });
      NOMS.forEach(function (n) { v[n] = val(n); });
      res = F.filter(function (f) {
        f.art = t ? r.art[f.k0] : null;
        if (!ok[f.k0]) return false;
        if (v.style && f.g.indexOf(v.style) < 0) return false;
        if (v.mois && f.m.indexOf(v.mois) < 0) return false;
        if (v.pays && f.p !== v.pays) return false;
        if (v.region && f.r !== v.region) return false;
        if (v.zone && f.z !== v.zone) return false;
        if (v.type && f.t !== v.type) return false;
        if (v.budget && (f.x == null || f.x > +v.budget)) return false;
        if (v.camping && f.k !== 'oui') return false;
        if (v.dates && !f.i) return false;
        if (v.lineup && f.st !== 'annoncee') return false;
        if (v.du && v.au && v.du > v.au) { var x = v.du; v.du = v.au; v.au = x; } // dates inversées : on les remet dans l'ordre
        if ((v.du || v.au) && (!f.i || (v.du && f.i[1] < v.du) || (v.au && f.i[0] > v.au))) return false;
        if (v.rayon && ici && (!f.o || f.km > +v.rayon)) return false;
        return true;
      });
      var k = v.tri, inf = 1e9, cmp = {
        prix: function (a, b) { // d'abord ce qui se compare à la journée, puis les places de concert et séjours, puis les prix inconnus
          function r(f) { return f.xj != null ? 0 : f.x != null ? 1 : 2; } return r(a) - r(b) || (r(a) === 2 ? 0 : r(a) ? a.x - b.x : a.xj - b.xj);
        },
        nom: function (a, b) { return a.n.localeCompare(b.n, 'fr'); },
        affluence: function (a, b) { return (b.v || 0) - (a.v || 0); },
        distance: function (a, b) { return (a.km == null ? inf : a.km) - (b.km == null ? inf : b.km); }
      }[k];
      $('x-prix').hidden = k !== 'prix';
      if (cmp && (k !== 'distance' || ici)) res.sort(function (a, b) { return cmp(a, b) || a.k0 - b.k0; });
    }
    function liste() {
      var vus = {};
      trie = trie || !!val('tri'); // sans tri, les cartes sont déjà dans l'ordre : ne pas les déplacer garde l'affichage rapide
      res.slice(0, max).forEach(function (f) {
        var c = cartes[f.s], o = c.querySelector('.x-art');
        vus[f.s] = 1; c.hidden = false; if (trie) grid.appendChild(c);
        if (f.art && !o) { o = el('p', 'x-art'); c.querySelector('.what').appendChild(o); }
        if (o) { o.hidden = !f.art; o.textContent = f.art ? 'À l’affiche : ' + f.art : ''; }
        var s = c.querySelector('.km');
        if (s) { s.hidden = f.km == null; if (f.km != null) s.textContent = 'à ' + (f.km < 10 ? Math.max(1, Math.round(f.km)) : Math.round(f.km / 5) * 5) + ' km'; }
      });
      for (var s in cartes) if (!vus[s]) cartes[s].hidden = true;
      var reste = res.length - max, p = $('plus');
      p.parentNode.hidden = vue !== 'liste' || reste <= 0;
      p.textContent = 'Afficher plus de festivals (' + reste + ' restants)';
    }
    function actifs() {
      var box = $('x-actifs'), n = 0; box.textContent = '';
      NOMS.forEach(function (nom) {
        var v = val(nom); if (!v || nom === 'tri') return;
        if (nom !== 'q') n++;
        var x = E[nom], t = LAB[nom] || (x.tagName === 'SELECT' ? x.options[x.selectedIndex].text.replace(/ \(\d+\)$/, '') : nom === 'du' ? 'Dès le ' + v.split('-').reverse().join('/') : nom === 'au' ? 'Jusqu’au ' + v.split('-').reverse().join('/') : '« ' + v + ' »');
        var b = el('button', 'x-puce', t); b.type = 'button'; b.setAttribute('aria-label', 'Retirer le filtre ' + t);
        b.addEventListener('click', function () { mettre(nom, ''); if (nom === 'rayon') msg(''); tout(); E.q.focus({ preventScroll: true }); });
        box.appendChild(b);
      });
      if (box.children.length) { var r = el('button', 'linkbtn', 'Tout effacer'); r.type = 'button'; r.addEventListener('click', vider); box.appendChild(r); }
      box.hidden = !box.children.length;
      var nb = form.querySelector('.x-nb'); nb.textContent = n; nb.hidden = !n;
    }
    function url() {
      var p = new URLSearchParams();
      NOMS.forEach(function (n) { var v = val(n); if (v) p.set(n, v); });
      if (vue === 'carte') p.set('vue', 'carte');
      poseUrl(p);
    }
    function msg(t) { $('x-msg').textContent = t; }
    function tout(garde) {
      if (!garde) max = PAS;
      filtre(); liste(); actifs(); url();
      $('count').textContent = res.length ? pl(res.length, 'résultat') : 'Aucun résultat';
      form.querySelector('.x-ok').textContent = res.length ? 'Voir ' + pl(res.length, 'résultat') : 'Aucun résultat';
      $('x-corr').textContent = corr ? 'Rien pour « ' + val('q') + ' ». Voici les résultats pour « ' + corr + ' ».' : '';
      $('x-dates').textContent = val('du') && val('au') && val('du') > val('au') ? 'La fin est avant le début : la recherche va du ' + val('au').split('-').reverse().join('/') + ' au ' + val('du').split('-').reverse().join('/') + '.' : '';
      $('empty').hidden = res.length > 0;
      if (vue === 'carte') C.maj(res, res.length < F.length);
    }
    function vider() { NOMS.forEach(function (n) { if (n !== 'tri') mettre(n, ''); }); msg(''); tout(); E.q.focus({ preventScroll: true }); }
    function changeVue(v) {
      vue = v;
      form.querySelectorAll('[data-vue]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.vue === v ? 'true' : 'false'); });
      $('x-vue-carte').hidden = v !== 'carte'; grid.hidden = v === 'carte';
      tout(true);
    }
    function localise(suite) {
      if (ici) { suite(); return; }
      function rate() { mettre('rayon', ''); if (val('tri') === 'distance') mettre('tri', ''); msg('Position indisponible ou refusée. Choisis plutôt une région ou un département.'); tout(); }
      if (!navigator.geolocation) { rate(); return; }
      msg('Localisation en cours…');
      navigator.geolocation.getCurrentPosition(function (p) {
        ici = [p.coords.latitude, p.coords.longitude];
        F.forEach(function (f) { if (f.o) f.km = km(ici, f.o); });
        msg('Distances à vol d’oiseau. Ta position reste sur ton appareil.'); suite();
      }, rate, { timeout: 10000, maximumAge: 600000 });
    }
    var C = carte(function (z) { mettre('zone', val('zone') === z ? '' : z); tout(); });

    form.addEventListener('submit', function (e) { e.preventDefault(); ouvre(false); if (document.activeElement) document.activeElement.blur(); });
    form.addEventListener('input', function (e) { if (e.target.type === 'search' || e.target.type === 'date') tout(); });
    form.addEventListener('change', function (e) {
      var n = e.target.name;
      if (n === 'pays' && val('region')) { var o = E.region.selectedOptions[0].parentNode.label; if (val('pays') && o !== (val('pays') === 'FR' ? 'France' : 'Belgique')) mettre('region', ''); }
      if (n === 'pays' || n === 'region') mettre('zone', '');
      if ((n === 'rayon' || n === 'tri') && (val('rayon') || val('tri') === 'distance')) { localise(tout); return; }
      tout();
    });
    $('reset').addEventListener('click', vider);
    $('plus').addEventListener('click', function () {
      var n = max; max += PAS; liste();
      var c = res[n] && cartes[res[n].s]; if (c) c.querySelector('.nom a').focus({ preventScroll: true });
    });
    form.querySelectorAll('[data-vue]').forEach(function (b) { b.addEventListener('click', function () { changeVue(b.dataset.vue); }); });
    var ob = $('x-ouvre'); ob.hidden = false; form.querySelector('.x-ok').hidden = false; form.classList.add('js');
    function ouvre(o) { form.classList.toggle('ouvert', o); ob.setAttribute('aria-expanded', o ? 'true' : 'false'); }
    ob.addEventListener('click', function () { ouvre(!form.classList.contains('ouvert')); });
    form.addEventListener('keydown', function (e) { if (e.key === 'Escape' && form.classList.contains('ouvert') && e.target.type !== 'search') { ouvre(false); ob.focus(); } });

    function lire() { var p = params(); NOMS.forEach(function (n) { mettre(n, p.get(n) || ''); }); return p; }
    var p0 = lire();
    if (p0.get('proche')) mettre('tri', 'distance');
    var besoin = val('tri') === 'distance' || val('rayon');
    changeVue(p0.get('vue') === 'carte' ? 'carte' : 'liste');
    if (besoin) localise(tout);
    if (location.hash === '#q') E.q.focus();
  })();

  // ---------- Carte zoomable ----------
  function carte(choixZone) {
    var svg = $('x-carte'), cfg = JSON.parse($('x-cadre').textContent), T = [40, 14, 948, 970], v = T.slice(), gP = svg.querySelector('.x-pts'), gV = svg.querySelector('.x-villes');
    var ap = $('x-apercu'), pts = [], NS = 'http://www.w3.org/2000/svg', fin = matchMedia('(hover: hover) and (pointer: fine)').matches, choisi = null;
    function S(t, a, txt) { var e = document.createElementNS(NS, t); for (var k in a) e.setAttribute(k, a[k]); if (txt != null) e.textContent = txt; return e; }
    function xy(g) { var c = cfg.c; return [(g[1] - c[0]) / (c[1] - c[0]) * cfg.w, (c[3] - g[0]) / (c[3] - c[2]) * cfg.h]; }
    F.forEach(function (f) { if (f.o) { var p = xy(f.o); f.px = p[0]; f.py = p[1]; } });
    function u() { var r = svg.getBoundingClientRect(); return r.width ? Math.max(v[2] / r.width, v[3] / r.height) : 1; } // unités de carte par pixel
    function borne() {
      v[2] = Math.min(T[2], Math.max(60, v[2])); v[3] = v[2] * T[3] / T[2];
      v[0] = Math.max(T[0], Math.min(T[0] + T[2] - v[2], v[0])); v[1] = Math.max(T[1], Math.min(T[1] + T[3] - v[3], v[1]));
    }
    function cadre() { svg.setAttribute('viewBox', v.map(function (n) { return n.toFixed(1); }).join(' ')); svg.classList.toggle('zoome', v[2] < T[2] - 1); }
    function groupes() {
      var r = (fin ? 24 : 34) * u(), gs = [];
      pts.forEach(function (f) {
        var g = null, d = r;
        gs.forEach(function (o) { var h = Math.hypot(o.x - f.px, o.y - f.py); if (h < d) { d = h; g = o; } });
        if (g) { var n = g.f.length; g.x = (g.x * n + f.px) / (n + 1); g.y = (g.y * n + f.py) / (n + 1); g.f.push(f); } else gs.push({ x: f.px, y: f.py, f: [f] });
      });
      return gs;
    }
    function dessine() {
      cadre();
      var k = u(), gs = groupes(), pris = [];
      svg.style.setProperty('--k', k);
      gP.textContent = ''; gV.textContent = '';
      gs.sort(function (a, b) { return a.y - b.y; }).forEach(function (g) {
        var n = g.f.length, r = (n > 1 ? (n > 9 ? 17 : 14) : 8) * k;
        var a = S('a', { href: n > 1 ? '#' : g.f[0].s + '.html', class: 'x-pt' + (n > 1 ? ' x-n' : '') + (g.f.indexOf(choisi) > -1 ? ' on' : ''), 'aria-label': n > 1 ? n + ' festivals, ' + g.f.slice(0, 3).map(function (f) { return f.n; }).join(', ') : g.f[0].n + ', ' + (g.f[0].c || '') + ', ' + (g.f[0].d || 'dates à confirmer') });
        if (!fin) a.appendChild(S('circle', { cx: g.x, cy: g.y, r: 22 * k, class: 'x-doigt' }));
        a.appendChild(S('circle', { cx: g.x, cy: g.y, r: r }));
        if (n > 1) a.appendChild(S('text', { x: g.x, y: g.y + 4.6 * k, 'font-size': 13 * k }, n));
        a.addEventListener('click', function (e) {
          if (bouge) { e.preventDefault(); return; }
          if (n === 1 && fin && e.detail) return; // souris : le lien ouvre la fiche
          e.preventDefault(); e.stopPropagation();
          if (n > 1 && !serre(g.f, k)) zoomSur(g.f); else apercu(g.f);
        });
        if (fin) a.addEventListener('pointerenter', function () { if (!glisse) apercu(g.f); });
        a.addEventListener('focus', function () { if (a.matches(':focus-visible')) apercu(g.f); });
        gP.appendChild(a); pris.push([g.x - r, g.y - r, g.x + r, g.y + r]);
      });
      var fs = 12.5 * k;
      cfg.v.forEach(function (c) {
        if (v[2] > T[2] * .7 && cfg.g.indexOf(c.n) < 0) return;
        var cx = c.x != null ? c.x : xy([c.lat, c.lon])[0], cy = c.y != null ? c.y : xy([c.lat, c.lon])[1], w = c.n.length * fs * .56;
        var b = [cx - w / 2, cy - fs, cx + w / 2, cy + fs * .3];
        for (var d = 0; d < 3; d++) { // sur place, au-dessus, en dessous
          var dy = [0, -14 * k, 22 * k][d], q = [b[0], b[1] + dy, b[2], b[3] + dy];
          if (!pris.some(function (p) { return p[0] < q[2] && p[2] > q[0] && p[1] < q[3] && p[3] > q[1]; })) {
            pris.push(q); gV.appendChild(S('text', { x: cx, y: cy + dy, 'font-size': fs, 'text-anchor': 'middle' }, c.n)); return;
          }
        }
      });
    }
    function serre(l, k) { var b = bords(l); return Math.max(b[2], b[3]) < .6 || v[2] <= 61; }
    function bords(l) {
      var x = l.map(function (f) { return f.px; }), y = l.map(function (f) { return f.py; }), a = Math.min.apply(0, x), b = Math.min.apply(0, y);
      return [a, b, Math.max.apply(0, x) - a, Math.max.apply(0, y) - b];
    }
    function zoomSur(l) {
      l = l.filter(function (f) { return f.px != null; });
      if (!l.length) { v = T.slice(); dessine(); return; }
      var b = bords(l), w = Math.max(60, b[2] * 1.5, b[3] * 1.5 * T[2] / T[3]);
      v[2] = w; borne(); v[0] = b[0] + b[2] / 2 - v[2] / 2; v[1] = b[1] + b[3] / 2 - v[3] / 2; borne(); dessine();
    }
    function zoom(fac, cx, cy) {
      var w = Math.min(T[2], Math.max(60, v[2] * fac)), f = w / v[2];
      if (cx == null) { cx = v[0] + v[2] / 2; cy = v[1] + v[3] / 2; }
      v[0] = cx - (cx - v[0]) * f; v[1] = cy - (cy - v[1]) * f; v[2] = w; borne(); dessine();
    }
    function apercu(l) {
      if (l.length === 1 && choisi === l[0] && ap.firstChild) return;
      choisi = l.length === 1 ? l[0] : null; ap.textContent = '';
      if (l.length > 1) ap.appendChild(el('p', 'x-ap-n', l.length + ' festivals ici'));
      var ul = el('ul');
      l.slice().sort(function (a, b) { return a.k0 - b.k0; }).forEach(function (f) {
        var li = el('li'), a = el('a', '', f.n); a.href = f.s + '.html';
        if (f.af && l.length < 4) { var im = el('img'); im.src = 'affiches/' + f.s + '.webp'; im.alt = ''; im.loading = 'lazy'; li.appendChild(im); }
        var d = el('div'); d.appendChild(a);
        d.appendChild(el('span', 'x-ap-d', f.d || 'Dates à confirmer'));
        d.appendChild(el('span', '', [f.c, f.g.slice(0, 3).join(', ')].filter(Boolean).join(' · ')));
        d.appendChild(el('strong', '', prixTxt(f)));
        li.appendChild(d); ul.appendChild(li);
      });
      ap.appendChild(ul);
    }
    function vide() { choisi = null; ap.textContent = ''; ap.appendChild(el('p', 'small', fin ? 'Passe la souris sur un point pour voir le festival, clique pour ouvrir sa fiche. Un clic sur un département le filtre.' : 'Touche un point pour voir le festival, ou un département pour le filtrer.')); }

    // Déplacement, pincement, Ctrl + molette (la molette seule continue de faire défiler la page)
    var doigts = {}, glisse = false, bouge = false, d0 = 0;
    function pos(e) { var r = svg.getBoundingClientRect(), k = u(); return [v[0] + v[2] / 2 + (e.clientX - r.left - r.width / 2) * k, v[1] + v[3] / 2 + (e.clientY - r.top - r.height / 2) * k]; }
    svg.addEventListener('pointerdown', function (e) { doigts[e.pointerId] = [e.clientX, e.clientY]; bouge = false; d0 = 0; });
    addEventListener('pointermove', function (e) {
      var d = doigts[e.pointerId]; if (!d) return;
      var ids = Object.keys(doigts), k = u();
      if (ids.length === 2) {
        d[0] = e.clientX; d[1] = e.clientY; bouge = true;
        var a = doigts[ids[0]], b = doigts[ids[1]], h = Math.hypot(a[0] - b[0], a[1] - b[1]), m = pos({ clientX: (a[0] + b[0]) / 2, clientY: (a[1] + b[1]) / 2 });
        if (d0 && Math.abs(h - d0) > 6) { zoom(d0 / h, m[0], m[1]); d0 = h; } else if (!d0) d0 = h;
        return;
      }
      var dx = e.clientX - d[0], dy = e.clientY - d[1];
      if (!glisse && Math.hypot(dx, dy) < 5) return;
      if (v[2] >= T[2] - 1) return; // carte entière : rien à déplacer
      glisse = bouge = true; v[0] -= dx * k; v[1] -= dy * k; d[0] = e.clientX; d[1] = e.clientY; borne(); cadre();
    });
    function lache(e) { if (!doigts[e.pointerId]) return; delete doigts[e.pointerId]; d0 = 0; if (glisse) { glisse = false; dessine(); } setTimeout(function () { bouge = false; }, 0); }
    addEventListener('pointerup', lache); addEventListener('pointercancel', lache);
    svg.addEventListener('dragstart', function (e) { e.preventDefault(); });
    svg.addEventListener('wheel', function (e) { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); var p = pos(e); zoom(e.deltaY > 0 ? 1.25 : .8, p[0], p[1]); }, { passive: false });
    svg.addEventListener('dblclick', function (e) { e.preventDefault(); var p = pos(e); zoom(.5, p[0], p[1]); });
    svg.querySelectorAll('.c-deps path').forEach(function (p) {
      p.addEventListener('click', function () { if (!bouge && +p.dataset.k) choixZone(p.dataset.z); });
      if (fin) p.addEventListener('pointerenter', function () { if (glisse) return; vide(); ap.insertBefore(el('p', 'x-ap-n', p.dataset.n + ' : ' + (+p.dataset.k ? pl(+p.dataset.k, 'festival') : 'aucun festival')), ap.firstChild); });
    });
    document.querySelectorAll('.x-zoom button').forEach(function (b) { b.addEventListener('click', function () { var z = +b.dataset.z; if (z) zoom(z > 0 ? .6 : 1 / .6); else { v = T.slice(); dessine(); } }); });
    var t = 0; addEventListener('resize', function () { clearTimeout(t); t = setTimeout(function () { if (!$('x-vue-carte').hidden) dessine(); }, 150); });
    return {
      maj: function (l, serrer) {
        pts = l.filter(function (f) { return f.px != null; }); vide();
        var z = $('x-form').elements.zone.value;
        svg.querySelectorAll('.c-deps path').forEach(function (p) { p.classList.toggle('on', !!z && p.dataset.z === z); });
        if (serrer && pts.length) zoomSur(pts); else { v = T.slice(); dessine(); }
      }
    };
  }

  // ---------- Artistes ----------
  (function () {
    var form = $('ar-form');
    if (!form) return;
    var E = form.elements, box = $('ar-liste'), fixe = box.innerHTML, PAS = 30, max = PAS, NOMS = ['q', 'edition', 'mois', 'pays', 'region', 'style'];
    function carteArtiste(a, l) {
      var d = el('article', 'ar'), ul = el('ul'), n = l.filter(function (p) { return p[1]; }).length;
      d.appendChild(el('h2', '', a));
      d.appendChild(el('p', 'ar-n', n ? pl(n, 'date') + (n > 1 ? ' annoncées' : ' annoncée') : 'Aucune date annoncée dans le guide'));
      l.forEach(function (p) {
        var f = F[p[0]], li = el('li', p[1] ? '' : 'passe'), x = el('a', '', f.n); x.href = f.s + '.html';
        li.appendChild(x); li.appendChild(el('span', '', (p[1] ? (p[3] || f.d || '') : 'Édition ' + (p[2] || 'passée') + ', pas une annonce') + (f.c ? ' · ' + f.c : '')));
        ul.appendChild(li);
      });
      d.appendChild(ul); return d;
    }
    function rendu() {
      var v = {}, p = new URLSearchParams();
      NOMS.forEach(function (n) { v[n] = E[n].value.trim(); if (v[n]) p.set(n, v[n]); });
      poseUrl(p);
      var plus = $('ar-plus').parentNode;
      if (!p.toString()) { box.innerHTML = fixe; $('ar-count').textContent = 'Les plus programmés'; plus.hidden = true; return; }
      var t = norm(v.q), out = [], passes = 0;
      I.a.forEach(function (a) {
        var nm = norm(a[0]), vus = {};
        if (t && nm.indexOf(t) < 0) return;
        var l = a[1].filter(function (x) {
          var f = F[x[0]], c = x[0] + x[3];
          if (vus[c] || (v.mois && f.m.indexOf(v.mois) < 0) || (v.pays && f.p !== v.pays) || (v.region && f.r !== v.region) || (v.style && f.g.indexOf(v.style) < 0)) return false;
          if (!x[1] && v.edition !== 'toutes') { passes++; return false; }
          vus[c] = 1; return true;
        }).sort(function (x, y) { return y[1] - x[1] || x[0] - y[0]; });
        if (l.length) out.push([t && nm === t ? 0 : t && nm.indexOf(t) === 0 ? 1 : 2, a[0], l]);
      });
      out.sort(function (a, b) { return (t ? a[0] - b[0] : 0) || b[2].length - a[2].length || a[1].localeCompare(b[1], 'fr'); });
      box.textContent = '';
      out.slice(0, max).forEach(function (o) { box.appendChild(carteArtiste(o[1], o[2])); });
      $('ar-count').textContent = out.length ? pl(out.length, 'artiste') : 'Aucun artiste trouvé';
      if (!out.length) {
        var d = el('div', 'x-vide');
        d.appendChild(el('p', '', passes ? 'Aucune date annoncée. Ce nom apparaît seulement dans une édition passée.' : 'Aucun festival du guide n’annonce ce nom. La programmation n’est peut-être pas encore publiée.'));
        if (passes) { var b = el('button', 'btn ghost', 'Voir les éditions passées'); b.type = 'button'; b.addEventListener('click', function () { E.edition.value = 'toutes'; rendu(); }); d.appendChild(b); }
        box.appendChild(d);
      }
      plus.hidden = out.length <= max; $('ar-plus').textContent = 'Afficher plus d’artistes (' + (out.length - max) + ' restants)';
    }
    function tout() { max = PAS; rendu(); }
    form.addEventListener('submit', function (e) { e.preventDefault(); if (document.activeElement) document.activeElement.blur(); });
    form.addEventListener('input', tout);
    $('ar-plus').addEventListener('click', function () { var n = max; max += PAS; rendu(); var x = box.children[n]; if (x) x.querySelector('a').focus({ preventScroll: true }); });
    var p = params(); NOMS.forEach(function (n) { if (p.get(n)) E[n].value = p.get(n); });
    tout();
  })();

  // ---------- Ma liste (lecture partagée avec le comparateur) ----------
  var KEY = 'festiguide-liste';
  function mesFavoris() { try { var l = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(l) ? l.filter(function (s) { return par[s]; }) : []; } catch (e) { return []; } }

  // ---------- Assistant de choix ----------
  (function () {
    var form = $('as-form');
    if (!form) return;
    var E = form.elements, V = JSON.parse($('as-villes').textContent), ici = null, max = 6, res = [], auj = new Date().toLocaleDateString('sv'), B = [].slice.call(form.querySelectorAll('[name=style]'));
    var NOMS = ['mois', 'budget', 'ville', 'rayon', 'type', 'camping'];
    function lire() {
      var v = { style: B.filter(function (x) { return x.checked; }).map(function (x) { return x.value; }) };
      NOMS.forEach(function (n) { var x = E[n]; v[n] = x.type === 'checkbox' ? (x.checked ? '1' : '') : x.value; });
      v.o = v.ville === 'ici' ? ici : V[v.ville] || null;
      return v;
    }
    function eur(f) { return f.xj === 0 ? 'Entrée libre' : (f.xc ? '≈ ' : 'Dès ') + Math.round(f.xj) + ' € par jour'; }
    function vieux(f) { return f.xj && (!f.xa || (f.i && f.xa !== f.i[0].slice(0, 4))); }
    function dist(f, v) { return v.o && f.o ? Math.round(km(v.o, f.o)) : null; }
    function criteres(v) { // [champ, nom lisible, test]
      var c = [];
      if (v.style.length) c.push(['style', v.style.join(', '), function (f) { return f.g.some(function (g) { return v.style.indexOf(g) > -1; }); }]);
      if (v.mois) c.push(['mois', v.mois, function (f) { return f.m.indexOf(v.mois) > -1; }]);
      if (v.budget) c.push(['budget', v.budget === '0' ? 'gratuit' : v.budget + ' € par jour', function (f) { return f.xj != null && f.xj <= +v.budget; }]);
      if (v.o && v.rayon) c.push(['rayon', 'moins de ' + v.rayon + ' km', function (f) { var d = dist(f, v); return d != null && d <= +v.rayon; }]);
      if (v.type) c.push(['type', E.type.selectedOptions[0].text, function (f) { return f.t === v.type; }]);
      if (v.camping) c.push(['camping', 'camping', function (f) { return f.k === 'oui'; }]);
      return c;
    }
    var base = F.filter(function (f) { return f.t !== 'concert' && f.ep !== 2 && !(f.i && f.i[1] < auj); }); // ni concert seul, ni complet, ni passé
    function garde(c, sauf) { return base.filter(function (f) { return c.every(function (x) { return x[0] === sauf || x[2](f); }); }); }
    function note(f, v) {
      var d = dist(f, v), n = f.i ? 3 : 0;
      if (f.st === 'annoncee') n++;
      if (f.xj != null && !vieux(f)) n++;
      f.g.forEach(function (g, i) { if (v.style.indexOf(g) > -1) n += i ? 1.5 : 2.5; });
      if (d != null) n += 3 * (1 - Math.min(d, 600) / 600);
      return n;
    }
    function raisons(f, v) {
      var r = [], a = [], d = dist(f, v), s = f.g.filter(function (g) { return v.style.indexOf(g) > -1; });
      if (s.length) r.push('Style : ' + s.join(', '));
      if (v.mois) r.push('En ' + v.mois);
      if (v.budget) r.push(eur(f));
      if (d != null) r.push(d > 5 ? 'À ' + d + ' km de ' + (v.ville === 'ici' ? 'toi' : v.ville) : v.ville === 'ici' ? 'Tout près de toi' : 'À ' + v.ville);
      if (v.type) r.push(E.type.selectedOptions[0].text);
      if (v.camping) r.push('Camping');
      if (!f.i) a.push('dates pas encore confirmées');
      if (f.ep === 1) a.push('une partie des billets est épuisée');
      if (vieux(f)) a.push(f.xa ? 'prix de ' + f.xa : 'année du prix non précisée');
      return [r, a];
    }
    function carte(f, v) {
      var li = el('li'), im, t = el('div', 'as-txt'), h = el('h3'), a = el('a', '', f.n), r = raisons(f, v), ul = el('ul', 'pourquoi'), c = el('button', 'fav fav-btn btn ghost');
      if (f.af) { im = el('img'); im.src = 'affiches/' + f.s + '.webp'; im.alt = ''; im.loading = 'lazy'; } else { im = el('span', 'as-nom', f.n); im.setAttribute('aria-hidden', 'true'); }
      li.appendChild(im); a.href = f.s + '.html'; h.appendChild(a); t.appendChild(h);
      t.appendChild(el('p', 'as-quand', [f.d || 'Dates à confirmer', (f.c || '').replace(/ \(.*/, '')].filter(Boolean).join(' · ')));
      if (!v.budget) t.appendChild(el('p', 'as-prix', f.xj != null ? eur(f) : prixTxt(f)));
      r[0].forEach(function (x) { ul.appendChild(el('li', '', x)); }); if (r[0].length) t.appendChild(ul);
      if (r[1].length) t.appendChild(el('p', 'as-att', 'À vérifier : ' + r[1].join(', ') + '.'));
      c.type = 'button'; c.dataset.slug = f.s; c.setAttribute('aria-pressed', 'false'); c.appendChild(el('span', 'fav-lbl', 'Ajouter à ma liste')); c.appendChild(el('span', 'vh', ' : ' + f.n));
      li.appendChild(t); li.appendChild(c);
      return li;
    }
    function rendu(v) {
      var ol = $('as-liste'); ol.textContent = '';
      res.slice(0, max).forEach(function (f) { ol.appendChild(carte(f, v)); });
      $('as-suite').hidden = res.length < 2; $('as-plus').hidden = res.length <= max;
      $('as-comparer').href = 'comparer.html?f=' + res.slice(0, 4).map(function (f) { return f.s; }).join(',');
      dispatchEvent(new Event('fg-liste'));
    }
    function retire(n) { if (n === 'style') B.forEach(function (x) { x.checked = false; }); else if (E[n].type === 'checkbox') E[n].checked = false; else E[n].value = ''; tout(); $('as-res').focus({ preventScroll: true }); }
    function tout() {
      E.rayon.disabled = !E.ville.value; if (!E.ville.value) E.rayon.value = '';
      var v = lire(), c = criteres(v), p = new URLSearchParams(), choix = c.length > 0 || !!v.o, as = $('as-assouplir'); max = 6;
      v.style.forEach(function (s) { p.append('style', s); }); NOMS.forEach(function (n) { if (v[n] && !(v.ville === 'ici' && (n === 'ville' || n === 'rayon'))) p.set(n, v[n]); }); poseUrl(p);
      res = choix ? garde(c) : [];
      res.forEach(function (f) { f.nt = note(f, v); }); res.sort(function (a, b) { return b.nt - a.nt || a.k0 - b.k0; });
      $('as-titre').textContent = !choix ? 'Choisis au moins un critère' : res.length ? pl(res.length, 'festival') + (res.length > 1 ? ' te correspondent' : ' te correspond') : 'Aucun festival ne réunit tout ça';
      var sans = v.budget ? garde(c, 'budget').filter(function (f) { return f.xj == null; }).length : 0;
      $('as-note').textContent = sans ? (sans > 1 ? sans + ' autres festivals ne sont pas proposés : leur prix par jour n’est pas connu.' : '1 autre festival n’est pas proposé : son prix par jour n’est pas connu.') : '';
      as.textContent = '';
      if (choix && res.length < 3 && c.length > 1) {
        c.map(function (x) { return [x, garde(c, x[0]).length]; }).filter(function (x) { return x[1] > res.length; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 3).forEach(function (x) {
          var b = el('button', 'btn ghost', 'Sans « ' + x[0][1] + ' » : ' + pl(x[1], 'festival')); b.type = 'button'; b.addEventListener('click', function () { retire(x[0][0]); }); as.appendChild(b);
        });
        if (as.children.length) as.insertBefore(el('p', '', 'En retirant un critère :'), as.firstChild);
      }
      as.hidden = !as.children.length; $('as-vider').hidden = !choix;
      rendu(v);
    }
    function dire(t) { $('as-msg').textContent = t; }
    function localise() {
      function rate() { E.ville.value = ''; dire('Position indisponible ou refusée. Choisis plutôt une ville.'); tout(); }
      if (!navigator.geolocation) return rate();
      dire('Localisation en cours…');
      navigator.geolocation.getCurrentPosition(function (p) { ici = [p.coords.latitude, p.coords.longitude]; dire(''); tout(); }, rate, { timeout: 10000, maximumAge: 600000 });
    }
    form.addEventListener('change', function (e) { if (e.target.name === 'ville') { dire(''); if (e.target.value === 'ici' && !ici) return localise(); } tout(); });
    form.addEventListener('submit', function (e) { e.preventDefault(); tout(); $('as-res').focus({ preventScroll: true }); $('as-res').scrollIntoView({ block: 'start' }); });
    $('as-vider').addEventListener('click', function () { form.reset(); dire(''); tout(); B[0].focus({ preventScroll: true }); });
    $('as-plus').addEventListener('click', function () { var n = max; max += 6; rendu(lire()); var l = $('as-liste').children[n]; if (l) l.querySelector('a').focus({ preventScroll: true }); });
    var p = params(), st = p.getAll('style'); form.reset(); B.forEach(function (x) { x.checked = st.indexOf(x.value) > -1; });
    NOMS.forEach(function (n) { var x = E[n], w = p.get(n); if (!w || w === 'ici') return; if (x.type === 'checkbox') x.checked = w === '1'; else { x.value = w; if (x.value !== w) x.value = ''; } });
    tout();
  })();

  // ---------- Comparer ----------
  (function () {
    var form = $('co-form');
    if (!form) return;
    var sel = (params().get('f') || '').split(',').filter(function (s, i, l) { return par[s] && l.indexOf(s) === i; }).slice(0, 4), NR = 'Non relevé';
    function camp(f) { return f.sp && f.sp.camping ? f.sp.camping : f.k === 'oui' ? 'Oui' : NR; }
    function nights(f) { if (!f.i) return 'À confirmer'; var n = Math.round((Date.parse(f.i[1]) - Date.parse(f.i[0])) / 864e5) + 1; return n > 60 ? 'Saison de ' + Math.round(n / 30.4) + ' mois' : pl(n, 'jour'); }
    function annonces(f) { return I.a.filter(function (a) { return a[1].some(function (p) { return p[1] && p[0] === f.k0; }); }).map(function (a) { return a[0]; }); }
    function epuise(f) { return /épuisé|complet/i.test((f.xl || '') + ' ' + (f.xd || '')); }
    function rendu() {
      var p = new URLSearchParams(), box = $('co-table'); if (sel.length) p.set('f', sel.join(',')); poseUrl(p);
      box.textContent = ''; $('co-vide').hidden = sel.length > 0; $('co-pers').hidden = !sel.length;
      if (!sel.length) return;
      var fs = sel.map(function (s) { return par[s]; }), arts = fs.map(annonces);
      var communs = fs.length > 1 ? arts[0].filter(function (a) { return arts.every(function (l) { return l.indexOf(a) > -1; }); }) : [];
      var t = el('table'), th = el('thead'), tr = el('tr'), coin = el('th'); coin.appendChild(el('span', 'vh', 'Critère')); tr.appendChild(coin);
      fs.forEach(function (f) {
        var h = el('th'), a = el('a', '', f.n), b = el('button', 'linkbtn', 'Retirer'); h.scope = 'col'; a.href = f.s + '.html'; b.type = 'button'; b.setAttribute('aria-label', 'Retirer ' + f.n);
        if (f.af) { var im = el('img'); im.src = 'affiches/' + f.s + '.webp'; im.alt = ''; h.appendChild(im); }
        b.addEventListener('click', function () { sel = sel.filter(function (s) { return s !== f.s; }); rendu(); });
        h.appendChild(a); h.appendChild(b); tr.appendChild(h);
      });
      th.appendChild(tr); t.appendChild(th);
      var tb = el('tbody'), min = Math.min.apply(0, fs.map(function (f) { return f.xj == null || epuise(f) ? Infinity : f.xj; })), np = personnes();
      function eur(x) { return x.toLocaleString('fr-FR', { minimumFractionDigits: x % 1 ? 2 : 0, maximumFractionDigits: 2 }) + ' €'; }
      function total(f) {
        if (f.x === 0) return 'Entrée libre';
        if (f.t === 'concert' && f.x != null && !epuise(f)) return 'Dès ' + eur(f.x * np);
        if (!f.fo && epuise(f)) return 'Épuisé au dernier relevé';
        return (f.fo || []).map(function (o) { return (o[0] === 1 ? '1 jour' : 'Pass ' + o[0] + ' jours') + ' : ' + (o[2] ? 'dès ' : '') + eur(o[1] * np); }).join('\n') || NR;
      }
      [['Dates', function (f) { return f.d || 'À confirmer'; }], ['Statut des dates', function (f) { return f.i ? 'Confirmées' : 'À confirmer'; }], ['Durée', nights],
        ['Lieu', function (f) { var v = (f.c || '').replace(/ \(.*/, ''); return f.l && norm(f.l).indexOf(norm(v)) > -1 ? f.l : [f.l, f.c].filter(Boolean).join(', '); }], ['Région', function (f) { return f.r || NR; }],
        ['Billet le moins cher', function (f) { return prixTxt(f) + (f.xa && f.i && f.xa !== f.i[0].slice(0, 4) && prixTxt(f).indexOf(f.xa) < 0 ? ' (tarif ' + f.xa + ')' : ''); }],
        ['Prix par jour', function (f) { return f.xj == null ? (f.x == null ? NR : 'Non comparable : billet pour un seul concert, séjour, ou durée non précisée') : f.xj === 0 ? 'Entrée libre' : f.xc ? '≈ ' + Math.round(f.xj) + ' € (pass divisé par ses jours)' : eur(f.xj); }, 'prix'],
        ['Billets pour ' + pl(np, 'personne'), total],
        ['Styles', function (f) { return f.g.join(', '); }],
        ['Programmation', function (f, i) { return f.st === 'annoncee' ? pl(arts[i].length, 'artiste') + (arts[i].length > 1 ? ' annoncés' : ' annoncé') : f.st === 'passee' ? 'Pas encore annoncée (dernière connue : ' + f.la + ')' : 'Pas encore annoncée'; }],
        ['Camping', camp], ['Parking', function (f) { return f.sp && f.sp.parking || NR; }], ['Accès PMR', function (f) { return f.sp && f.sp.pmr || NR; }],
        ['Affluence', function (f) { return f.v ? '≈ ' + f.v.toLocaleString('fr-FR') + ' visiteurs' : NR; }]].forEach(function (l) {
        var r = el('tr'), h = el('th', '', l[0]); h.scope = 'row'; r.appendChild(h);
        fs.forEach(function (f, i) { var x = l[1](f, i), d = el('td', x === NR ? 'nr' : l[2] === 'prix' && !epuise(f) && f.xj === min && fs.length > 1 ? 'mieux' : '', x); r.appendChild(d); });
        tb.appendChild(r);
      });
      t.appendChild(tb); t.style.setProperty('--n', fs.length); box.appendChild(t);
      box.appendChild(el('p', 'small', 'Billets : calculé sur le plein tarif le moins cher relevé pour chaque durée, hors frais, transport, camping et hébergement. Vérifie sur la billetterie officielle.'));
      if (fs.length > 1) box.appendChild(el('p', 'co-commun', communs.length ? 'Artistes annoncés dans tous ces festivals : ' + communs.join(', ') + '.' : 'Aucun artiste annoncé en commun.'));
    }
    function personnes() { var n = +$('co-n').value; return n >= 1 && n <= 20 && n % 1 === 0 ? n : 1; }
    $('co-n').addEventListener('input', function () {
      var ok = this.value === '' || String(personnes()) === String(+this.value); this.setAttribute('aria-invalid', ok ? 'false' : 'true');
      dire(ok ? '' : 'Indique un nombre entier de personnes, de 1 à 20.'); rendu();
    });
    function dire(t) { $('co-msg').textContent = t; }
    function ajoute(s) { if (sel.indexOf(s) > -1) return dire('Déjà dans la comparaison.'); if (sel.length > 3) return dire('Quatre festivals au maximum : retires-en un.'); sel.push(s); dire(''); rendu(); }
    form.addEventListener('submit', function (e) {
      e.preventDefault(); var q = norm($('co-q').value).trim(); if (!q) return;
      var f = F.filter(function (x) { return norm(x.n) === q; })[0] || F.filter(function (x) { return norm(x.n).indexOf(q) > -1; })[0];
      if (!f) { var r = window.FG_RECH(q); if (r.l.length === 1) f = r.l[0]; else if (r.l.length) return dire('Plusieurs festivals possibles : ' + r.l.slice(0, 4).map(function (x) { return x.n; }).join(', ') + '.'); }
      if (!f) return dire('Aucun festival à ce nom.'); ajoute(f.s); $('co-q').value = '';
    });
    $('co-liste').addEventListener('click', function () { var l = mesFavoris(); if (!l.length) return dire('Ta liste est vide.'); sel = l.slice(0, 4); dire(l.length > 4 ? 'Les quatre premiers de ta liste.' : ''); rendu(); });
    rendu();
  })();

  // ---------- Page Ma liste ----------
  (function () {
    var box = document.querySelector('.fav-list');
    if (!box) return;
    var recu = (params().get('l') || '').split(',').filter(function (s) { return par[s]; }), out = document.querySelector('.ml-outils'), bil = document.querySelector('.ml-bilan');
    var ecrire = function (l) { try { localStorage.setItem(KEY, JSON.stringify(l)); } catch (e) {} dispatchEvent(new Event('fg-liste')); };
    function dire(t) { $('ml-msg').textContent = t; }
    function nbj(f) { return Math.round((Date.parse(f.i[1]) - Date.parse(f.i[0])) / 864e5) + 1; }
    function jours(a, z) { // « le 5 juillet », « du 3 au 5 juillet », « du 30 juin au 2 juillet »
      function t(s, o) { return new Date(s + 'T12:00').toLocaleDateString('fr-FR', o).replace(/^1(?= |$)/, '1er'); }
      var o = { day: 'numeric', month: 'long' };
      return a === z ? 'le ' + t(a, o) : 'du ' + t(a, a.slice(0, 7) === z.slice(0, 7) ? { day: 'numeric' } : o) + ' au ' + t(z, o);
    }
    function conflit(f, g) { // jours en commun ; un festival de plusieurs semaines laisse d'autres soirs libres
      if (!f.i || !g.i || g.i[0] > f.i[1] || g.i[1] < f.i[0]) return '';
      var a = f.i[0] > g.i[0] ? f.i[0] : g.i[0], z = f.i[1] < g.i[1] ? f.i[1] : g.i[1];
      if (nbj(g) > 14) return ''; // signalé une seule fois, sur le festival long
      if (nbj(f) > 14) return 'Déjà pris ' + jours(a, z) + ' : ' + g.n;
      return 'En même temps que ' + g.n + ' : ' + jours(a, z);
    }
    function rendu() {
      var l = mesFavoris().map(function (s) { return par[s]; }).sort(function (a, b) { return a.k0 - b.k0; }), mois = null, ul;
      box.textContent = '';
      document.querySelector('.fav-vide').hidden = l.length > 0; out.hidden = !l.length; bil.hidden = !l.length;
      l.forEach(function (f) {
        var m = f.i ? new Date(f.i[0] + 'T12:00').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' }) : 'Dates à confirmer';
        if (m !== mois) { mois = m; box.appendChild(el('h2', '', m.charAt(0).toUpperCase() + m.slice(1))); ul = el('ul'); box.appendChild(ul); }
        var li = el('li'), a = el('a', '', f.n), d = el('div'), b = el('button', 'fav-suppr', 'Retirer'); a.href = f.s + '.html';
        d.appendChild(a); d.appendChild(el('span', '', (f.d || '') + (f.c ? ' · ' + f.c : ''))); d.appendChild(el('strong', '', prixTxt(f)));
        l.forEach(function (g) { var t = g !== f && conflit(f, g); if (t) d.appendChild(el('em', '', t)); });
        b.type = 'button'; b.setAttribute('aria-label', 'Retirer ' + f.n + ' de ma liste');
        b.addEventListener('click', function () { ecrire(mesFavoris().filter(function (s) { return s !== f.s; })); rendu(); });
        li.appendChild(d); li.appendChild(b); ul.appendChild(li);
      });
      var px = l.filter(function (f) { return f.x != null; }), s = px.reduce(function (t, f) { return t + f.x; }, 0);
      // Tarif plus ancien que l'édition à venir (sans date : l'année la plus fréquente du guide)
      var ans = F.filter(function (f) { return f.i; }).map(function (f) { return f.i[0].slice(0, 4); }).sort(), ref = ans[ans.length >> 1];
      var vieux = px.filter(function (f) { return f.x && f.xa && f.xa < (f.i ? f.i[0].slice(0, 4) : ref); }).length, flou = px.filter(function (f) { return f.x && !f.xa; }).length;
      bil.textContent = pl(l.length, 'festival') + (px.length ? '. Billets les moins chers relevés, additionnés : ' + Math.round(s).toLocaleString('fr-FR') + ' €' + (px.length < l.length ? ' (' + (l.length - px.length) + ' sans prix relevé)' : '') + '.' + (vieux ? ' ' + (vieux > 1 ? vieux + ' tarifs datent' : '1 tarif date') + ' d’une édition passée.' : '') + (flou ? ' ' + (flou > 1 ? flou + ' tarifs sont' : '1 tarif est') + ' sans année précisée.' : '') : '.');
      $('ml-comparer').href = 'comparer.html?f=' + l.slice(0, 4).map(function (f) { return f.s; }).join(',');
      var dates = l.some(function (f) { return f.i; }); $('ml-ics').hidden = !dates;
    }
    $('ml-ics').addEventListener('click', function () {
      function e(s) { return String(s || '').replace(/([\\;,])/g, '\\$1'); }
      function j(s, n) { var d = new Date(s + 'T12:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10).replace(/-/g, ''); }
      var t = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//FestiGuide//FR', 'CALSCALE:GREGORIAN'];
      mesFavoris().map(function (s) { return par[s]; }).filter(function (f) { return f.i; }).forEach(function (f) {
        t.push('BEGIN:VEVENT', 'UID:' + f.s + '-' + j(f.i[0], 0) + '@lanfus.github.io', 'DTSTAMP:' + new Date().toISOString().replace(/[-:]|\.\d+/g, ''), 'DTSTART;VALUE=DATE:' + j(f.i[0], 0), 'DTEND;VALUE=DATE:' + j(f.i[1], 1),
          'SUMMARY:' + e(f.n), 'LOCATION:' + e([f.l, f.c].filter(Boolean).join(', ')), 'URL:https://lefestiguide.fr/' + f.s + '.html', 'END:VEVENT');
      });
      t.push('END:VCALENDAR', '');
      var a = el('a'); a.href = URL.createObjectURL(new Blob([t.join('\r\n')], { type: 'text/calendar' })); a.download = 'mes-festivals.ics'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
      dire('Fichier « mes-festivals.ics » créé, sans les festivals aux dates à confirmer.');
    });
    $('ml-lien').addEventListener('click', function () {
      var u = location.origin + location.pathname + '?l=' + mesFavoris().join(',');
      if (navigator.clipboard) navigator.clipboard.writeText(u).then(function () { dire('Lien copié. Ouvre-le sur un autre appareil pour y retrouver ta liste.'); }, function () { dire(u); }); else dire(u);
    });
    if (recu.length) { // liste reçue par lien : ajoutée seulement si on le demande
      var m = $('ml-msg'), n = recu.filter(function (s) { return mesFavoris().indexOf(s) < 0; });
      poseUrl(new URLSearchParams());
      if (n.length) {
        m.textContent = 'Ce lien contient ' + pl(n.length, 'festival') + ' : ' + n.map(function (s) { return par[s].n; }).join(', ') + '. ';
        var b = el('button', 'btn', 'Ajouter à ma liste'); b.type = 'button'; b.addEventListener('click', function () { ecrire(mesFavoris().concat(n)); rendu(); dire('Ajouté à ta liste.'); }); m.appendChild(b);
      }
    }
    addEventListener('storage', function (e) { if (e.key === KEY) rendu(); });
    addEventListener('pageshow', rendu);
    rendu();
  })();
})();
