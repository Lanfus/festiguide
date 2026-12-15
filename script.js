// Outils d'animation communs : l'élément grandit au lieu d'être remplacé, le texte s'enchaîne avec un léger flou, pulsation de confirmation.
var FG = (function () {
  var calme = matchMedia('(prefers-reduced-motion: reduce)');
  function morph(el, change, lbl) {
    if (calme.matches) { change(); return; }
    var w0 = el.getBoundingClientRect().width;
    if (lbl) { lbl.style.transition = 'none'; lbl.style.filter = 'blur(4px)'; lbl.style.opacity = '.25'; }
    change();
    var w1 = el.getBoundingClientRect().width;
    if (Math.abs(w1 - w0) > 1) {
      el.classList.add('morph'); el.style.width = w0 + 'px'; void el.offsetWidth;
      el.style.transition = 'width .3s cubic-bezier(.34,1.3,.64,1), transform .12s'; el.style.width = w1 + 'px';
      clearTimeout(el._m);
      el._m = setTimeout(function () { el.style.width = ''; el.style.transition = ''; el.classList.remove('morph'); }, 320);
    }
    if (lbl) { void lbl.offsetWidth; lbl.style.transition = ''; lbl.style.filter = ''; lbl.style.opacity = ''; }
  }
  function pulse(el) {
    if (calme.matches) return;
    el.classList.remove('pulse'); void el.offsetWidth; el.classList.add('pulse');
    el.addEventListener('animationend', function f(e) { if (e.animationName === 'pulse') { el.classList.remove('pulse'); el.removeEventListener('animationend', f); } });
  }
  // Fin de défilement : la liste dépasse un peu, freinée, puis revient comme un élastique.
  function elastique(el, axe) {
    if (!el || calme.matches) return;
    var off = 0, t = null, v = axe === 'x' ? '--el-x' : '--el-y';
    el.classList.add('elastique');
    el.addEventListener('wheel', function (e) {
      var d = axe === 'x' ? e.deltaX : e.deltaY;
      if (!d) return;
      var max = axe === 'x' ? el.scrollWidth - el.clientWidth : el.scrollHeight - el.clientHeight;
      var pos = axe === 'x' ? el.scrollLeft : el.scrollTop;
      if (max <= 0 || !((pos <= 0 && d < 0) || (pos >= max - 1 && d > 0))) return;
      e.preventDefault();
      el.classList.remove('retour');
      off -= d * 0.35 * (1 - Math.min(Math.abs(off), 40) / 40);
      off = Math.max(-40, Math.min(40, off));
      el.style.setProperty(v, off + 'px');
      clearTimeout(t);
      t = setTimeout(function () { off = 0; el.classList.add('retour'); el.style.setProperty(v, '0px'); }, 90);
    }, { passive: false });
  }
  return { morph: morph, pulse: pulse, elastique: elastique };
})();
FG.elastique(document.querySelector('.months'), 'x');
FG.elastique(document.querySelector('.fav-list'), 'y');

// Inscription à l'alerte : réponse immédiate (moins de 400 ms) pendant que la page de Brevo charge.
document.querySelectorAll('form[action*="sibforms"]').forEach(function (f) {
  f.addEventListener('submit', function () {
    var b = f.querySelector('button[type=submit], .btn');
    if (!b || b.disabled) return;
    var lbl = b.querySelector('.lbl');
    if (!lbl) { lbl = document.createElement('span'); lbl.className = 'lbl'; lbl.textContent = b.textContent; b.textContent = ''; b.appendChild(lbl); }
    FG.morph(b, function () { lbl.textContent = 'Inscription en cours…'; }, lbl);
    FG.pulse(b);
  });
});

// Affiches de la liste : elles apparaissent en douceur quand on les fait défiler (sans script, elles restent visibles).
(function () {
  var imgs = document.querySelectorAll('.thumb img');
  if (!imgs.length || !('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.documentElement.classList.add('rv');
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -40px 0px' });
  imgs.forEach(function (i) { io.observe(i); });
})();
// Cartes : rien n'est demandé à Google tant que le visiteur n'a pas cliqué.
(function () {
  var wrap = document.querySelector('.map-wrap');
  if (!wrap) return;
  var btn = wrap.querySelector('.map-btn');
  if (!btn) return;
  btn.addEventListener('click', function () {
    var src = wrap.getAttribute('data-map-src');
    if (!src) return;
    var frame = document.createElement('iframe');
    frame.className = 'map';
    frame.setAttribute('title', wrap.getAttribute('data-map-title') || 'Carte');
    frame.setAttribute('loading', 'lazy');
    frame.setAttribute('referrerpolicy', 'no-referrer');
    frame.setAttribute('src', src);
    wrap.innerHTML = '';
    wrap.appendChild(frame);
  });
})();

(function () {
  var q = document.getElementById('q');
  if (!q) return;
  var mois = document.getElementById('mois');
  var region = document.getElementById('region');
  var genre = { value: '' }, type = { value: '' }; // choisis avec les boutons sous le bandeau
  var tri = { value: 'date' }; // « proche » avec le bouton « Près de chez moi »
  var grid = document.getElementById('grid');
  var mts = Array.prototype.slice.call(document.querySelectorAll('.mt'));
  var gcs = Array.prototype.slice.call(document.querySelectorAll('.gc'));
  var tcs = Array.prototype.slice.call(document.querySelectorAll('.tc'));
  var cards = Array.prototype.slice.call(document.querySelectorAll('.card'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var reset = document.getElementById('reset');
  function norm(s) { return (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); }
  var PAS = 24, max = PAS, ordre = cards, plus = document.getElementById('plus'), voir = document.getElementById('voir');
  function apply() { max = PAS; rendu(); }
  function rendu() {
    var text = norm(q.value).trim(), m = mois.value, r = region.value, g = genre.value, t = type.value, n = 0;
    ordre.forEach(function (c) {
      var ok = (!text || c.dataset.name.indexOf(text) !== -1) &&
               (!m || c.dataset.mois.split(' ').indexOf(m) !== -1) &&
               (!r || c.dataset.region === r) &&
               (!g || c.dataset.genres.split('|').indexOf(g) !== -1) &&
               (!t || c.dataset.type === t);
      c.hidden = !ok || n >= max; // les premiers seulement, la suite avec le bouton
      if (ok) n++;
    });
    mts.forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.m === m ? 'true' : 'false'); });
    gcs.forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.g === g ? 'true' : 'false'); });
    tcs.forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.t === t ? 'true' : 'false'); });
    count.textContent = n + (n > 1 ? ' festivals' : ' festival');
    empty.hidden = n !== 0;
    plus.parentNode.hidden = n <= max;
    plus.textContent = 'Afficher plus de festivals (' + Math.max(0, n - max) + ' restants)';
    voir.textContent = n ? 'Voir ' + n + (n > 1 ? ' festivals' : ' festival') : 'Aucun résultat';
  }
  function sortCards() {
    var k = tri.value;
    var list = cards.slice().sort(function (a, b) {
      if (k === 'date') return a.dataset.d - b.dataset.d;
      if (k === 'proche' && here) return (a.dataset.km - b.dataset.km) || (a.dataset.d - b.dataset.d);
      return a.dataset.i - b.dataset.i;
    });
    list.forEach(function (c) { grid.appendChild(c); });
    ordre = list; apply();
  }
  var geoBtn = document.getElementById('geo'), geoMsg = document.getElementById('geo-msg'), here = null;
  function say(t) { geoMsg.textContent = t || geoMsg.dataset.def; }
  function dist(a, b, c, d) {
    var r = Math.PI / 180, x = Math.sin((c - a) * r / 2), y = Math.sin((d - b) * r / 2);
    return 12742 * Math.asin(Math.sqrt(x * x + Math.cos(a * r) * Math.cos(c * r) * y * y));
  }
  function locate() {
    if (here) { tri.value = 'proche'; geoBtn.setAttribute('aria-pressed', 'true'); sortCards(); return; }
    if (!navigator.geolocation) { tri.value = 'date'; sortCards(); say('Ton navigateur ne permet pas la localisation. Tu peux filtrer par région à la place.'); return; }
    geoBtn.disabled = true; say('Localisation en cours…');
    navigator.geolocation.getCurrentPosition(function (p) {
      here = [p.coords.latitude, p.coords.longitude];
      cards.forEach(function (c) {
        var s = c.querySelector('.km');
        if (!c.dataset.lat) { c.dataset.km = 1e9; return; }
        var d = dist(here[0], here[1], +c.dataset.lat, +c.dataset.lon);
        c.dataset.km = d;
        s.textContent = 'à ' + (d < 10 ? Math.max(1, Math.round(d)) : Math.round(d / 5) * 5) + ' km';
        s.hidden = false;
      });
      geoBtn.disabled = false; geoBtn.setAttribute('aria-pressed', 'true');
      tri.value = 'proche'; sortCards();
      say('Classés du plus proche au plus loin de toi, à vol d\'oiseau. Ta position reste sur ton appareil : elle n\'est ni envoyée ni enregistrée.');
    }, function () {
      geoBtn.disabled = false;
      if (tri.value === 'proche') tri.value = 'date';
      sortCards();
      say('Localisation refusée ou indisponible. Tu peux filtrer par région à la place.');
    }, { timeout: 10000, maximumAge: 600000 });
  }
  plus.addEventListener('click', function () {
    var avant = cards.filter(function (c) { return !c.hidden; }).length;
    max += PAS; rendu();
    var suite = ordre.filter(function (c) { return !c.hidden; })[avant];
    if (suite) suite.querySelector('a').focus({ preventScroll: true });
  });
  document.getElementById('recherche').addEventListener('submit', function (e) {
    e.preventDefault(); if (document.activeElement) document.activeElement.blur();
    document.getElementById('liste').scrollIntoView();
  });
  geoBtn.addEventListener('click', function () {
    if (geoBtn.getAttribute('aria-pressed') === 'true') { geoBtn.setAttribute('aria-pressed', 'false'); tri.value = 'date'; sortCards(); say(''); return; }
    locate();
  });
  mts.forEach(function (x) { x.addEventListener('click', function () { mois.value = mois.value === x.dataset.m ? '' : x.dataset.m; apply(); }); });
  gcs.forEach(function (x) { x.addEventListener('click', function () { genre.value = genre.value === x.dataset.g ? '' : x.dataset.g; apply(); }); });
  tcs.forEach(function (x) { x.addEventListener('click', function () { type.value = type.value === x.dataset.t ? '' : x.dataset.t; apply(); }); });
  [q, mois, region].forEach(function (el) {
    el.addEventListener('input', apply);
    el.addEventListener('change', apply);
  });
  if (reset) reset.addEventListener('click', function () {
    q.value = ''; mois.value = ''; region.value = ''; type.value = ''; genre.value = ''; apply();
  });
  apply();
})();

// Fiche sur téléphone : la barre du bas apparaît quand le bloc prix n'est plus à l'écran.
(function () {
  var b = document.querySelector('.barre'), p = document.querySelector('.passe-billet');
  if (!b || !p || !('IntersectionObserver' in window)) return;
  new IntersectionObserver(function (e) { b.hidden = e[0].isIntersecting; }).observe(p);
  document.body.classList.add('a-barre');
})();

// Compte à rebours (calculé dans le navigateur, aucune donnée envoyée).
(function () {
  var day = 86400000, now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  function d(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  Array.prototype.forEach.call(document.querySelectorAll('.cd[data-start]'), function (el) {
    var a = d(el.dataset.start), b = d(el.dataset.end), n = Math.round((a - today) / day);
    el.textContent = today > b ? '' : today >= a ? 'En cours' : n === 1 ? 'Demain' : 'Dans ' + n + ' jours';
  });
})();

// Ma liste : cœurs enregistrés dans ce navigateur seulement (localStorage), rien n'est envoyé.
(function () {
  var KEY = 'festiguide-liste';
  function lire() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } }
  function ecrire(l) { try { localStorage.setItem(KEY, JSON.stringify(l)); } catch (e) {} }
  function maj() {
    var l = lire();
    document.querySelectorAll('.fav').forEach(function (b) {
      var on = l.indexOf(b.dataset.slug) > -1;
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      var t = b.querySelector('.fav-lbl');
      if (t && t.textContent !== (on ? 'Dans ma liste' : 'Ajouter à ma liste')) t.textContent = on ? 'Dans ma liste' : 'Ajouter à ma liste';
      else b.setAttribute('aria-label', (on ? 'Retirer de ma liste : ' : 'Ajouter à ma liste : ') + (b.closest('.card') ? b.closest('.card').querySelector('.nom').textContent : ''));
    });
    document.querySelectorAll('.fav-n').forEach(function (n) {
      var avant = n.textContent;
      n.textContent = l.length; n.hidden = !l.length;
      if (avant !== '' && avant !== String(l.length)) { n.classList.remove('bump'); void n.offsetWidth; n.classList.add('bump'); }
    });
    rendre(l);
  }
  function rendre(l) {
    var ul = document.querySelector('.fav-list'), src = document.getElementById('fav-data');
    if (!ul || !src) return;
    var data = JSON.parse(src.textContent), par = {};
    data.forEach(function (f) { par[f.s] = f; });
    var items = l.map(function (s) { return par[s]; }).filter(Boolean)
      .sort(function (a, b) { return (a.i || '9999') < (b.i || '9999') ? -1 : 1; });
    ul.innerHTML = '';
    items.forEach(function (f) {
      var li = document.createElement('li'), a = document.createElement('a'), m = document.createElement('span'), x = document.createElement('button');
      a.href = f.s + '.html'; a.textContent = f.n;
      m.className = 'small'; m.textContent = f.d + (f.c ? ' · ' + f.c : '');
      x.type = 'button'; x.className = 'fav-suppr'; x.textContent = 'Retirer'; x.setAttribute('aria-label', 'Retirer ' + f.n + ' de ma liste');
      x.addEventListener('click', function () { ecrire(lire().filter(function (s) { return s !== f.s; })); maj(); });
      li.appendChild(a); li.appendChild(m); li.appendChild(x); ul.appendChild(li);
    });
    document.querySelector('.fav-vide').hidden = items.length > 0;
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.fav');
    if (!b) return;
    e.preventDefault();
    var l = lire(), i = l.indexOf(b.dataset.slug);
    if (i > -1) l.splice(i, 1); else l.push(b.dataset.slug);
    var lbl = b.querySelector('.fav-lbl');
    if (lbl) FG.morph(b, function () { ecrire(l); maj(); }, lbl); else { ecrire(l); maj(); }
    b.classList.remove('pop'); void b.offsetWidth; b.classList.add('pop');
    if (i < 0) FG.pulse(b);
  });
  addEventListener('storage', function (e) { if (e.key === KEY) maj(); });
  addEventListener('pageshow', maj);
  maj();
})();

// Chiffres de l'accueil : ils défilent de 0 à leur valeur au chargement (le vrai chiffre est déjà dans la page).
(function () {
  var bs = document.querySelectorAll('.chiffres b');
  if (!bs.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  bs.forEach(function (b) {
    var n = parseInt(b.textContent, 10), t0 = null;
    if (!n) return;
    function pas(t) {
      if (t0 === null) t0 = t;
      var p = Math.min(1, (t - t0) / 900), e = 1 - Math.pow(1 - p, 3);
      b.textContent = Math.round(n * e);
      if (p < 1) requestAnimationFrame(pas);
    }
    b.textContent = '0';
    requestAnimationFrame(pas);
  });
})();

// Bouton Partager : partage natif si disponible, sinon copie du lien.
(function () {
  var b = document.querySelector('.share-btn');
  if (!b) return;
  b.addEventListener('click', function () {
    var msg = document.querySelector('.share-msg'), url = location.href.split('#')[0];
    if (navigator.share) { navigator.share({ title: b.dataset.title, url: url }).catch(function () {}); return; }
    var lbl = b.querySelector('.lbl');
    function fait() {
      msg.textContent = 'Lien copié.'; msg.classList.remove('vis');
      FG.morph(b, function () { b.classList.add('ok'); lbl.textContent = 'Lien copié'; }, lbl); FG.pulse(b);
      clearTimeout(b._t);
      b._t = setTimeout(function () { FG.morph(b, function () { b.classList.remove('ok'); lbl.textContent = 'Partager'; }, lbl); }, 2200);
    }
    function rate() { msg.textContent = url; msg.classList.add('vis'); }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(fait, rate);
    else rate();
  });
})();

// Calculateur de budget : calcul local, aucune donnée enregistrée ni envoyée.
(function () {
  var box = document.querySelector('[data-budget]');
  if (!box) return;
  var out = document.querySelector('.budget-total');
  var ids = ['b-bil', 'b-trans', 'b-loge', 'b-vie'];
  function val(id) { var v = parseFloat(document.getElementById(id).value.replace(',', '.')); return isNaN(v) || v < 0 ? 0 : v; }
  function fmt(n) { return n.toLocaleString('fr-FR', { maximumFractionDigits: 0 }) + ' €'; }
  function calc() {
    var n = Math.max(1, Math.min(20, parseInt(document.getElementById('b-pers').value, 10) || 1));
    var each = 0; ids.forEach(function (i) { each += val(i); });
    if (!each) { out.textContent = ''; return; }
    out.innerHTML = '<strong>Total : ' + fmt(each * n) + '</strong>' + (n > 1 ? ' (' + fmt(each) + ' par personne)' : '');
  }
  box.addEventListener('input', calc);
  calc();
})();

(function () {
  var svg = document.querySelector('.carte'), src = document.getElementById('carte-data');
  if (!svg || !src) return;
  var brut = JSON.parse(src.textContent), fiches = brut.f, data = brut.g, hero = svg.parentNode;
  var dep = null, nomDep = document.createElement('div'), fin = matchMedia('(hover: hover) and (pointer: fine)').matches;
  var bulle = document.createElement('div'), fixe = null, actif = null;
  bulle.className = 'carte-bulle'; bulle.hidden = true; hero.appendChild(bulle); FG.elastique(bulle, 'y');
  nomDep.className = fin ? 'carte-dep coin' : 'carte-dep'; nomDep.hidden = true; nomDep.setAttribute('role', 'status'); hero.appendChild(nomDep);
  // Département (ou province belge) sous la souris ou sous le doigt, même quand un point est dessus
  function departement(ev) {
    if (fin) { survol(ev); return; }
    var d = ev && document.elementsFromPoint(ev.clientX, ev.clientY).filter(function (n) { return n.matches('.c-deps path'); })[0] || null;
    if (d !== dep) {
      if (dep) dep.classList.remove('on');
      dep = d;
      if (d) {
        d.classList.add('on');
        var k = +d.getAttribute('data-k');
        nomDep.textContent = '';
        nomDep.appendChild(el('b', d.getAttribute('data-n')));
        nomDep.appendChild(el('span', k ? k + (k > 1 ? ' évènements' : ' évènement') : 'Aucun évènement dans le guide'));
      }
    }
    nomDep.hidden = !d || !bulle.hidden;
    if (nomDep.hidden) return;
    var h = hero.getBoundingClientRect(), x = ev.clientX - h.left, y = ev.clientY - h.top, w = nomDep.offsetWidth, t = nomDep.offsetHeight;
    nomDep.style.left = Math.max(8, Math.min(x - w / 2, h.width - w - 8)) + 'px';
    nomDep.style.top = (y - t - 16 < 8 ? y + 24 : y - t - 16) + 'px';
  }
  // À la souris : tout s'écrit dans le coin libre en haut à gauche (la Manche), jamais sur la carte
  function survol(ev) {
    var sur = ev && bulle.hidden, d = sur && document.elementsFromPoint(ev.clientX, ev.clientY).filter(function (n) { return n.matches('.c-deps path'); })[0] || null;
    var g = sur && cible(ev);
    if (bulle.hidden && g !== actif) { if (actif) actif.classList.remove('on'); actif = g || null; if (g) g.classList.add('on'); }
    svg.style.cursor = g ? 'pointer' : '';
    if (d !== dep) { if (dep) dep.classList.remove('on'); dep = d; if (d) d.classList.add('on'); }
    nomDep.hidden = !d && !g;
    if (nomDep.hidden) return;
    nomDep.textContent = '';
    if (g) {
      var ks = data[+g.getAttribute('data-i')][2], f = fiches[ks[0]];
      if (ks.length > 1) {
        nomDep.appendChild(el('b', ks.length + ' évènements'));
        nomDep.appendChild(el('span', ks.slice(0, 2).map(function (k) { return fiches[k][0]; }).join(', ') + (ks.length > 2 ? '…' : '')));
        nomDep.appendChild(el('em', 'Clique pour la liste'));
      } else {
        nomDep.appendChild(el('b', f[0])); nomDep.appendChild(el('span', f[1] + ' · ' + f[2]));
        if (f[4]) nomDep.appendChild(el('strong', f[4]));
      }
    } else {
      var k = +d.getAttribute('data-k');
      nomDep.appendChild(el('b', d.getAttribute('data-n')));
      nomDep.appendChild(el('span', k ? k + (k > 1 ? ' évènements' : ' évènement') : 'Aucun évènement dans le guide'));
    }
    var h = hero.getBoundingClientRect(), r = svg.getBoundingClientRect();
    nomDep.style.left = r.left - h.left + 'px';
    nomDep.style.top = r.top - h.top + 'px';
  }
  function cible(ev) { return ev.target.closest('.c-pt') || proche(ev); }
  function el(t, txt) { var e = document.createElement(t); e.textContent = txt; return e; }
  function ferme() { bulle.hidden = true; fixe = null; if (actif) actif.classList.remove('on'); actif = null; }
  function montre(g) {
    if (actif) actif.classList.remove('on');
    actif = g; g.classList.add('on');
    bulle.textContent = '';
    data[+g.getAttribute('data-i')][2].forEach(function (k) {
      var f = fiches[k];
      var a = document.createElement('a'); a.href = f[3] + '.html';
      a.appendChild(el('b', f[0])); a.appendChild(el('span', f[1] + ' · ' + f[2]));
      if (f[4]) a.appendChild(el('strong', f[4]));
      bulle.appendChild(a);
    });
    bulle.hidden = false;
    var r = g.getBoundingClientRect(), h = hero.getBoundingClientRect();
    var x = r.left + r.width / 2 - h.left, y = r.top + r.height / 2 - h.top, bw = bulle.offsetWidth, bh = bulle.offsetHeight;
    var gx = x + 16 + bw > h.width - 8 ? x - 16 - bw : x + 16;
    bulle.style.left = Math.max(8, gx) + 'px';
    bulle.style.top = Math.max(8, Math.min(y - 24, h.height - bh - 8)) + 'px';
  }
  function proche(ev) {
    // le point le plus proche du clic : facile à viser, sans empêcher de toucher le département au doigt
    var m = svg.getScreenCTM(); if (!m) return null;
    var pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; pt = pt.matrixTransform(m.inverse());
    var best = null, d = Infinity, k = (fin ? 8 : 16) / m.a;
    svg.querySelectorAll('.c-pt').forEach(function (n) {
      if (!n.getClientRects().length) return; // dessin de l'autre taille d'écran, masqué
      var g = data[+n.getAttribute('data-i')], dd = Math.hypot(g[0] - pt.x, g[1] - pt.y);
      if (dd < d) { d = dd; best = n; }
    });
    return d <= k + (fin ? 15 : 0) ? best : null;
  }
  svg.addEventListener('click', function (ev) {
    var g = cible(ev);
    if (!g) { ferme(); departement(ev); return; }
    if (fin) { // un seul évènement : sa fiche s'ouvre ; plusieurs : la liste s'affiche près du point
      var ks = data[+g.getAttribute('data-i')][2];
      if (ks.length === 1) {
        var u = fiches[ks[0]][3] + '.html';
        if (ev.ctrlKey || ev.metaKey) window.open(u); else location.href = u;
        return;
      }
    }
    if (fixe === g) { ferme(); departement(null); return; }
    montre(g); fixe = g; departement(ev);
    var l = bulle.querySelector('a'); if (l && ev.detail === 0) l.focus();
  });
  if (fin) {
    svg.addEventListener('pointermove', departement);
    svg.addEventListener('pointerleave', function () { departement(null); });
  }
  document.addEventListener('click', function (ev) { if (!bulle.hidden && !svg.contains(ev.target) && !bulle.contains(ev.target)) ferme(); if (dep && !svg.contains(ev.target)) departement(null); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !bulle.hidden) ferme(); });
  addEventListener('resize', ferme);
})();
