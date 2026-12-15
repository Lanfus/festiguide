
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
    Object.keys(styles).forEach(function (s) { ajoute(s, styles[s] + ' festivals', 'explorer.html?q=' + encodeURIComponent(s), 0); });
    Object.keys(villes).forEach(function (v) { if (villes[v] > 1) ajoute(v, villes[v] + ' festivals', 'explorer.html?q=' + encodeURIComponent(v), 2); });
    I.a.forEach(function (a) {
      var l = {}; a[1].forEach(function (p) { if (p[1]) l[p[0]] = 1; }); var n = Object.keys(l).length;
      if (n) ajoute(a[0], 'Artiste · ' + n + (n > 1 ? ' festivals' : ' festival'), 'artistes.html?q=' + encodeURIComponent(a[0]), n > 2 ? 3 : 4);
    });
    out.sort(function (a, b) { return a[0] - b[0] || a[1].length - b[1].length; });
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
