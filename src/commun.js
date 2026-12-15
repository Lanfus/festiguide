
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
