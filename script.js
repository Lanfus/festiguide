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
      if (t) t.textContent = on ? 'Dans ma liste' : 'Ajouter à ma liste'; // sur une carte, le nom fixe du bouton + aria-pressed suffisent
    });
    document.querySelectorAll('.fav-n').forEach(function (n) {
      var avant = n.textContent;
      n.textContent = l.length; n.hidden = !l.length;
      if (avant !== '' && avant !== String(l.length)) { n.classList.remove('bump'); void n.offsetWidth; n.classList.add('bump'); }
    });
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
  addEventListener('fg-liste', maj);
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

// Fiche sur téléphone : les longues listes montrent l'essentiel, le reste s'ouvre d'un geste. Sans JavaScript, tout est affiché.
(function () {
  if (!document.querySelector('.fiche:not(.guide)') || !window.matchMedia('(max-width:640px)').matches) return;
  [['#prix .prices tr', 4, 'tarifs'], ['#programme>.lineup>.act', 14, 'artistes'], ['.onsite>div', 4, 'services'], ['#y-aller>ul:not(.src)>li', 2, 'conseils'], ['#a-savoir>ul>li', 2, 'conseils'], ['.rel>li', 3, 'festivals'], ['#sources>.src>li', 3, 'sources']].forEach(function (r) {
    var l = [].slice.call(document.querySelectorAll(r[0])), reste = l.slice(r[1]);
    if (reste.length < 2) return; // replier une seule ligne ne ferait rien gagner
    var b = document.createElement('button'), bloc = l[0].closest('table,ul,dl,p');
    b.type = 'button'; b.className = 'btn ghost voir-reste'; b.textContent = 'Voir les ' + reste.length + ' autres ' + r[2];
    reste.forEach(function (e) { e.classList.add('replie'); });
    b.addEventListener('click', function () { reste.forEach(function (e) { e.classList.remove('replie'); }); b.remove(); reste[0].tabIndex = -1; reste[0].focus({ preventScroll: true }); });
    bloc.parentNode.insertBefore(b, bloc.nextSibling);
  });
  addEventListener('beforeprint', function () { document.querySelectorAll('.replie').forEach(function (e) { e.classList.remove('replie'); }); });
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
    var pers = document.getElementById('b-pers'), np = parseFloat(pers.value), faux = [];
    if (pers.value !== '' && !(np >= 1 && np <= 20 && np % 1 === 0)) faux.push(pers);
    ids.forEach(function (i) { var e = document.getElementById(i); if (parseFloat(e.value) < 0) faux.push(e); });
    [pers].concat(ids.map(function (i) { return document.getElementById(i); })).forEach(function (e) { if (faux.indexOf(e) > -1) e.setAttribute('aria-invalid', 'true'); else e.removeAttribute('aria-invalid'); });
    if (faux.length) { out.textContent = faux[0] === pers ? 'Indique un nombre entier de personnes, de 1 à 20.' : 'Un montant ne peut pas être négatif.'; return; }
    if (!each) { out.textContent = ''; return; }
    out.innerHTML = '<strong>Total : ' + fmt(each * n) + '</strong>' + (n > 1 ? ' (' + fmt(each) + ' par personne)' : '');
  }
  var choix = document.getElementById('b-form'), billet = document.getElementById('b-bil');
  box.addEventListener('input', function (e) {
    if (choix && e.target === choix && choix.value) billet.value = choix.value;
    if (choix && e.target === billet) choix.value = [].some.call(choix.options, function (o) { return o.value === billet.value; }) ? billet.value : '';
    calc();
  });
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
  // Département (ou province belge) sous la souris ou sous le doigt, sauf quand c'est un point qui est visé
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
    var sur = ev && bulle.hidden, g = sur && cible(ev);
    // sur un point, seul le point réagit : le département ne s'allume que si on le vise lui
    var d = sur && !g && document.elementsFromPoint(ev.clientX, ev.clientY).filter(function (n) { return n.matches('.c-deps path'); })[0] || null;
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
    var best = null, d = Infinity, k = (fin ? 4 : 16) / m.a;
    svg.querySelectorAll('.c-pt').forEach(function (n) {
      if (!n.getClientRects().length) return; // dessin de l'autre taille d'écran, masqué
      var g = data[+n.getAttribute('data-i')], dd = Math.hypot(g[0] - pt.x, g[1] - pt.y) - (fin ? +n.firstChild.getAttribute('r') : 0); // souris : 4 px autour du bord
      if (dd < d) { d = dd; best = n; }
    });
    return d <= k ? best : null;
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
    montre(g); fixe = g; departement(null);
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

// Menu du téléphone.
(function () {
  var b = document.querySelector('.burger'), t = document.querySelector('.top');
  if (!b) return;
  function pose(o) { t.classList.toggle('ouvert', o); b.setAttribute('aria-expanded', o ? 'true' : 'false'); }
  b.addEventListener('click', function () { pose(!t.classList.contains('ouvert')); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && t.classList.contains('ouvert')) { pose(false); b.focus(); } });
  document.addEventListener('click', function (e) { if (!t.contains(e.target)) pose(false); });
})();

// Accueil : un festival terminé depuis la dernière mise à jour du site ne reste pas dans « Les prochains ».
(function () {
  var g = document.querySelector('[data-prochains]');
  if (!g) return;
  var d = new Date(), j = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2), n = 0;
  g.querySelectorAll('.card').forEach(function (c) { var e = c.querySelector('.cd'); c.hidden = (e && e.dataset.end < j) || ++n > 8; });
})();

// Moteur de recherche commun (accueil, Explorer, comparateur). Chaque mot doit être trouvé dans la fiche : « rap belgique ».
// Rien trouvé : il corrige la faute la plus proche, et la page le dit. Renvoie { l: festivals, art: {rang: artiste}, corr: texte corrigé }.
window.FG_RECH = (function () {
  var I, D, V;
  var VIDES = /^(festivals?|concerts?|musiques?|de|des|du|d|la|le|les|l|en|a|au|aux|et|un|une|dans|pour|sur|20\d\d)$/;
  function norm(s) { return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function mots(s) { return norm(s).split(/[^a-z0-9]+/).filter(Boolean); }
  function prepare() {
    I = window.FG_INDEX; D = []; V = {};
    function voc(s) { mots(s).forEach(function (m) { if (m.length > 3 && !VIDES.test(m)) V[m] = (V[m] || 0) + 1; }); }
    I.f.forEach(function (f, i) {
      var r = norm(f.r), plus = [f.p === 'BE' ? 'belgique belge' : 'france francais', f.m.join(' ')];
      if (/ile-de-france/.test(r)) plus.push('idf francilien');
      if (/provence/.test(r)) plus.push('paca');
      if (f.x === 0) plus.push('gratuit');
      if (f.x != null && f.x <= 50) plus.push('petitprix'); // même seuil que la page « Festivals pas chers »
      if (f.g.indexOf('Hip-hop') > -1) plus.push('hiphop');
      if (f.k === 'oui') plus.push('camping');
      if (f.m.some(function (m) { return /juin|juillet|ao/.test(m); })) plus.push('ete');
      var base = [f.n, f.c, f.r, f.l, f.g.join(' ')].join(' ');
      voc(base + ' ' + plus.join(' '));
      D[i] = { n: ' ' + mots(f.n).join(' '), q: ' ' + mots(base).join(' '), m: mots(base + ' ' + plus.join(' ')), a: [] };
    });
    I.a.forEach(function (a) {
      var vus = {}, n = norm(a[0]), m = mots(a[0]);
      a[1].forEach(function (p) { if (p[1] && !vus[p[0]]) { vus[p[0]] = 1; D[p[0]].a.push([n, m, a[0]]); } });
      for (var k in vus) { voc(a[0]); break; }
    });
  }
  // Trois lettres ou moins : mot entier (« rap » ne trouve pas « rapide »). Au-delà : début du mot, pluriel ignoré.
  var MOIS = /^(janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)$/; // « mars » ne trouve pas Marseille
  function dedans(m, l) {
    var r = m.length > 3 ? m.replace(/[sx]$/, '') : m;
    return l.some(function (x) { return m.length < 4 || MOIS.test(m) ? x === m || x === m + 's' : x.indexOf(r) === 0; });
  }
  function trouve(t) {
    var p = ' ' + mots(t).join(' '), tous = mots(t.replace(/\bpas chers?\b/, 'petitprix')), l = tous.filter(function (m) { return !VIDES.test(m); });
    // « fête de la musique » : un nom exact de trois mots ou plus passe avant les fiches qui ont un seul de ces mots
    var exact = tous.length > 2 && D.some(function (d) { return d.n.indexOf(p) > -1; }), mois = MOIS.test(t), out = { l: [], art: {}, corr: '' };
    I.f.forEach(function (f, i) {
      var d = D[i], ok = exact ? d.n.indexOf(p) > -1 : (p.length > 1 && !mois && d.q.indexOf(p) > -1) || (l.length > 0 && l.every(function (m) { return dedans(m, d.m); }));
      if (!ok && !exact && t.length > 2) {
        // Un artiste annoncé, seul ou avec d'autres mots : « angele belgique »
        var reste = l.filter(function (m) { return !dedans(m, d.m); });
        var a = d.a.filter(function (a) { return a[0].indexOf(t) > -1 || (reste.length && reste.every(function (m) { return dedans(m, a[1]); })); })[0];
        if (a) { ok = true; out.art[i] = a[2]; }
      }
      if (ok) out.l.push(f);
    });
    return out;
  }
  function ecart(a, b) { // nombre de lettres à changer, ajouter, retirer ou inverser
    var p2, p = [], c, i, j;
    for (j = 0; j <= b.length; j++) p[j] = j;
    for (i = 1; i <= a.length; i++) {
      c = [i];
      for (j = 1; j <= b.length; j++) {
        c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (p2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) c[j] = Math.min(c[j], p2[j - 2] + 1);
      }
      p2 = p; p = c;
    }
    return p[b.length];
  }
  function corrige(m) {
    if (m.length < 4 || VIDES.test(m) || /\d/.test(m)) return m;
    var max = m.length < 7 ? 1 : 2, best = m, note = 1e9;
    for (var v in V) {
      if (v.indexOf(m) === 0) return m;
      if (Math.abs(v.length - m.length) > max || (v[0] !== m[0] && v[1] !== m[1])) continue;
      var e = ecart(m, v), n = e * 1000 - V[v];
      if (e <= max && n < note) { note = n; best = v; }
    }
    return best;
  }
  function cherche(q) {
    if (!window.FG_INDEX) return null;
    if (!D) prepare();
    var t = norm(q).trim().replace(/\s+/g, ' ');
    if (!t) return { l: I.f.slice(), art: {}, corr: '' };
    var r = trouve(t);
    if (r.l.length) return r;
    var c = mots(t).map(corrige).join(' ');
    if (c === mots(t).join(' ')) return r;
    var r2 = trouve(c);
    if (r2.l.length) r2.corr = c;
    return r2.l.length ? r2 : r;
  }
  return cherche;
})();

// Suggestions pendant la frappe : festivals, artistes annoncés, villes, styles. L'index n'est chargé qu'au premier usage.
(function () {
  var q = document.querySelector('[data-suggest]');
  if (!q) return;
  var hote = q.parentNode, ul = document.createElement('ul'), choix = [], k = -1, villes, styles;
  hote.classList.add('sg-hote');
  ul.className = 'sg'; ul.id = 'sg'; ul.hidden = true; ul.setAttribute('role', 'listbox'); ul.setAttribute('aria-label', 'Suggestions');
  hote.appendChild(ul);
  q.setAttribute('role', 'combobox'); q.setAttribute('aria-controls', 'sg'); q.setAttribute('aria-expanded', 'false'); q.setAttribute('aria-autocomplete', 'list'); q.setAttribute('autocomplete', 'off');
  function norm(s) { return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function charge() {
    if (window.FG_INDEX || charge.ok) return;
    charge.ok = 1;
    var s = document.createElement('script'); s.src = document.querySelector('script[data-index]').dataset.index; s.onload = cherche; s.onerror = function () { charge.ok = 0; }; document.head.appendChild(s);
  }
  function ferme() { ul.hidden = true; k = -1; q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); }
  function cherche() {
    var t = norm(q.value).trim(), I = window.FG_INDEX;
    if (t.length < 2 || !I || document.activeElement !== q) { ferme(); return; }
    if (!villes) {
      villes = {}; styles = {};
      I.f.forEach(function (f) { var c = (f.c || '').replace(/ \(.*/, ''); if (c) villes[c] = (villes[c] || 0) + 1; f.g.forEach(function (g) { styles[g] = (styles[g] || 0) + 1; }); });
    }
    function note(s) { s = norm(s); var i = s.indexOf(t); return i < 0 ? -1 : i === 0 ? 0 : /[^a-z0-9]/.test(s[i - 1]) ? 1 : t.length > 2 ? 2 : -1; }
    var out = [];
    function ajoute(nom, type, url, poids) { var n = note(nom); if (n > -1) out.push([n * 10 + poids, nom, type, url]); }
    I.f.forEach(function (f) { ajoute(f.n, f.c || 'Festival', f.s + '.html', 1); });
    Object.keys(styles).forEach(function (s) { ajoute(s, styles[s] + (styles[s] > 1 ? ' festivals' : ' festival'), 'explorer.html?q=' + encodeURIComponent(s), 0); });
    Object.keys(villes).forEach(function (v) { if (villes[v] > 1) ajoute(v, villes[v] + ' festivals', 'explorer.html?q=' + encodeURIComponent(v), 2); });
    I.a.forEach(function (a) {
      var l = {}; a[1].forEach(function (p) { if (p[1]) l[p[0]] = 1; }); var n = Object.keys(l).length;
      if (n) ajoute(a[0], 'Artiste · ' + n + (n > 1 ? ' festivals' : ' festival'), 'artistes.html?q=' + encodeURIComponent(a[0]), n > 2 ? 3 : 4);
    });
    out.sort(function (a, b) { return a[0] - b[0] || a[1].length - b[1].length; });
    if (!out.length) { // plusieurs mots ou faute de frappe : on propose la recherche, puis les festivals trouvés
      var r = window.FG_RECH(q.value);
      if (r && r.l.length) {
        var mot = r.corr || q.value.trim();
        if (r.l.length > 1) out.push([50, mot, r.l.length + ' festivals', 'explorer.html?q=' + encodeURIComponent(mot)]);
        r.l.slice(0, 5).forEach(function (f) { out.push([60, f.n, f.c || 'Festival', f.s + '.html']); });
      }
    }
    choix = out.slice(0, 8); ul.textContent = ''; k = -1;
    choix.forEach(function (c, i) {
      var li = document.createElement('li'), b = document.createElement('b'), s = document.createElement('span');
      li.id = 'sg-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
      b.textContent = c[1]; s.textContent = c[2]; li.appendChild(b); li.appendChild(s);
      li.addEventListener('mousedown', function (e) { e.preventDefault(); });
      li.addEventListener('click', function () { location.href = c[3]; });
      ul.appendChild(li);
    });
    ul.hidden = !choix.length; q.setAttribute('aria-expanded', choix.length ? 'true' : 'false');
  }
  q.addEventListener('focus', charge);
  q.addEventListener('input', function () { charge(); cherche(); });
  q.addEventListener('blur', ferme);
  q.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !ul.hidden) { e.preventDefault(); ferme(); return; }
    if (e.key === 'Enter') { if (k > -1 && !ul.hidden) { e.preventDefault(); location.href = choix[k][3]; } else ferme(); return; }
    if ((e.key !== 'ArrowDown' && e.key !== 'ArrowUp') || ul.hidden) return;
    e.preventDefault();
    k = (k + (e.key === 'ArrowDown' ? 1 : -1) + choix.length + 1) % (choix.length + 1); if (k === choix.length) k = -1;
    [].forEach.call(ul.children, function (li, i) { li.setAttribute('aria-selected', i === k ? 'true' : 'false'); if (i === k) li.scrollIntoView({ block: 'nearest' }); });
    if (k > -1) q.setAttribute('aria-activedescendant', 'sg-' + k); else q.removeAttribute('aria-activedescendant');
  });
})();

// Vidéo de l'accueil : grand écran seulement, après le chargement de la page. Jamais si la personne a demandé
// moins d'animations ou l'économie de données : l'image fixe suffit.
(function () {
  var b = document.querySelector('.pause'), cadre = document.querySelector('.photo');
  if (!b || !cadre || !matchMedia('(min-width:980px)').matches || matchMedia('(prefers-reduced-motion:reduce)').matches || (navigator.connection && navigator.connection.saveData)) return;
  function lance() {
    var v = document.createElement('video'), arret = false;
    v.muted = v.loop = v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('aria-hidden', 'true'); v.tabIndex = -1;
    function joue() { var p = v.play(); if (p) p.catch(function () { etat(true); }); }
    function etat(a) { arret = a; b.classList.toggle('arret', a); b.querySelector('.vh').textContent = a ? 'Lire la vidéo' : 'Mettre la vidéo en pause'; }
    v.addEventListener('playing', function () { v.classList.add('on'); b.hidden = false; });
    // AV1 (plus net, plus léger) d'abord, H.264 pour les navigateurs qui ne le lisent pas
    [['-av1', 'av01.0.12M.10'], ['-h264', 'avc1.640028']].forEach(function (f) {
      var s = document.createElement('source'); s.src = b.dataset.video + f[0] + '.mp4'; s.type = 'video/mp4; codecs="' + f[1] + '"'; v.appendChild(s);
    });
    cadre.appendChild(v); joue();
    b.addEventListener('click', function () { etat(!arret); if (arret) v.pause(); else joue(); });
    // hors de l'écran, la vidéo s'arrête : rien ne tourne pour rien
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { if (arret) return; if (e[0].isIntersecting) joue(); else v.pause(); }).observe(cadre);
  }
  if (document.readyState === 'complete') lance(); else addEventListener('load', lance);
})();
