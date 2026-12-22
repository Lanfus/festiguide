// Administration locale. Tout texte passe par textContent : une donnée ne peut pas devenir du code.
(function () {
  'use strict';
  var cle = location.hash.slice(1) || sessionStorage.getItem('cle') || '', D, cour = null, sale = false;
  sessionStorage.setItem('cle', cle); history.replaceState(null, '', '/');
  var $ = function (i) { return document.getElementById(i); };
  function el(t, x, c) { var e = document.createElement(t); if (x != null) e.textContent = x; if (c) e.className = c; return e; }
  function dire(t, non) { $('m').textContent = t; $('m').className = non ? 'non' : ''; }
  function rate(e) { dire(e.message, true); }
  function api(u, b) {
    return fetch('/api/' + u, { method: b ? 'POST' : 'GET', headers: { 'X-Cle': cle }, body: b ? JSON.stringify(b) : null }).then(function (r) {
      if (u === 'csv' && r.ok) return r.blob();
      return r.json().then(function (j) { if (!r.ok) throw new Error(j.erreur); return j; });
    });
  }
  var AIDE = { iso: 'dates confirmées par une source officielle : ["2027-07-01","2027-07-04"], sinon null', prices: 'paires [libellé, prix]', sources: 'paires [titre, adresse]', liens: 'paires [titre, adresse]', geo: '[latitude, longitude]', lineup_edition: 'année de la programmation', visiteurs_note: 'édition et source du chiffre', prices_note: 'édition des tarifs', releves: '{"dates": [avant, après], "lignes": [[billet, prix, prix]], "note": sources}, sinon null', calendrier: '{"dates": [édition passée, édition à venir], "lignes": [[étape, date passée, état actuel]], "note": sources}, sinon null', exemples: '[{"titre": …, "lignes": [[poste, "63 €"]]}]', exemples_note: 'source et date des prix' };
  function charge(s) {
    return api('liste').then(function (j) {
      D = j; ['neuf', 'imp', 'gen'].forEach(function (b) { $(b).disabled = D.lecture; });
      liste(); if (s) ouvrir(s);
    }).catch(rate);
  }
  function liste() {
    var q = $('q').value.toLowerCase(), t = $('t').value; $('l').textContent = '';
    D.fiches.forEach(function (x) {
      if (q && (x.f.name + ' ' + x.f.city).toLowerCase().indexOf(q) < 0) return;
      if ((t === 'erreur' || t === 'alerte') && !x.pb.some(function (p) { return p[0] === t; })) return;
      if ((t === 'sans' && x.f.iso) || (t === 'bas' && x.score >= 75)) return;
      var li = el('li'), b = el('button', x.f.name); b.appendChild(el('span', x.score + ' %'));
      if (cour === x.f.slug) b.setAttribute('aria-current', 'true');
      b.onclick = function () { if (!sale || confirm('Abandonner les modifications en cours ?')) ouvrir(x.f.slug); };
      li.appendChild(b); $('l').appendChild(li);
    });
  }
  function ouvrir(s) {
    var x = s ? D.fiches.filter(function (y) { return y.f.slug === s; })[0] : { f: JSON.parse(JSON.stringify(D.vide)), pb: [] }; if (!x) return;
    cour = s; sale = false; liste();
    var d = $('d'), ch = {}; d.textContent = ''; d.scrollTop = 0; d.appendChild(el('h2', s ? x.f.name : 'Nouvelle fiche'));
    var ul = el('ul', null, 'pb'); x.pb.forEach(function (p) { ul.appendChild(el('li', p[1], p[0])); }); d.appendChild(ul);
    D.champs.forEach(function (k) {
      var v = x.f[k], o = D.vide[k], objet = Array.isArray(o) || Array.isArray(v) || k === 'iso' || k === 'geo' || k === 'releves' || k === 'calendrier', lab = el('label', k + ' '), c = el(objet || k === 'about' || /note/.test(k) ? 'textarea' : 'input');
      if (AIDE[k]) lab.appendChild(el('small', AIDE[k]));
      c.id = 'c-' + k; lab.htmlFor = c.id; c.value = objet ? JSON.stringify(v === undefined ? o : v, null, 1) : v == null ? '' : v; c.readOnly = D.lecture || (k === 'slug' && !!s);
      var dep = c.value; c.oninput = function () { sale = true; };
      ch[k] = { c: c, objet: objet, change: function () { return c.value !== dep; } }; d.appendChild(lab); d.appendChild(c);
    });
    if (D.lecture) return;
    var lm = el('label', 'Motif et source de la modification'), m = el('input'); m.id = 'motif'; lm.htmlFor = 'motif'; d.appendChild(lm); d.appendChild(m);
    var a = el('div', null, 'act'), b = el('button', 'Enregistrer', 'p'); a.appendChild(b);
    b.onclick = function () {
      var f = JSON.parse(JSON.stringify(x.f)), mal = null; // seuls les champs touchés changent
      D.champs.forEach(function (k) {
        if (!ch[k].change()) return;
        var v = ch[k].c.value;
        if (ch[k].objet) { try { v = JSON.parse(v); } catch (e) { mal = mal || k; } } else if (k === 'price_from' || k === 'visiteurs') { v = v.trim() === '' ? null : Number(v.replace(',', '.')); if (isNaN(v)) mal = mal || k; } else if (v === '' && D.vide[k] === null) v = null;
        f[k] = v;
      });
      if (mal) { dire('Champ « ' + mal + ' » mal écrit.', true); ch[mal].c.focus(); return; }
      api('sauver', { fiche: f, origine: s ? x.f : null, nouveau: !s, motif: m.value }).then(function (r) { dire(r.message + ' Pense à régénérer le site.'); sale = false; return charge(f.slug); }).catch(rate);
    };
    if (s) {
      var z = el('button', 'Archiver'); a.appendChild(z);
      z.onclick = function () { if (confirm('Retirer « ' + x.f.name + ' » du site ? La fiche reste dans les archives.')) api('archiver', { slug: s, motif: m.value }).then(function (r) { dire(r.message); cour = null; $('d').textContent = ''; return charge(); }).catch(rate); };
    }
    d.appendChild(a);
  }
  function vide(t) { var d = $('d'); cour = null; d.textContent = ''; d.appendChild(el('h2', t)); return d; }
  function donne(o, n) { var a = el('a'); a.href = URL.createObjectURL(o); a.download = n; a.click(); }
  $('q').oninput = $('t').onchange = liste;
  $('neuf').onclick = function () { ouvrir(null); };
  $('csv').onclick = function () { api('csv').then(function (b) { donne(b, 'festivals.csv'); }).catch(rate); };
  $('json').onclick = function () { api('json').then(function (j) { donne(new Blob([JSON.stringify(j, null, 1)]), 'festivals.json'); }).catch(rate); };
  $('histo').onclick = function () {
    api('historique').then(function (h) {
      var d = vide('Historique'); if (!h.length) d.appendChild(el('p', 'Aucune modification enregistrée.'));
      h.forEach(function (x) { d.appendChild(el('pre', x.date.replace('T', ' ') + '  ' + x.action + ' ' + x.slug + (x.motif ? '\n' + x.motif : '') + '\n' + Object.keys(x.champs).map(function (k) { return k + ' : ' + JSON.stringify(x.champs[k][0]) + ' → ' + JSON.stringify(x.champs[k][1]); }).join('\n'))); });
    }).catch(rate);
  };
  $('arch').onclick = function () {
    var d = vide('Archives'); if (!D.archives.length) d.appendChild(el('p', 'Aucune fiche archivée.'));
    D.archives.forEach(function (f) {
      var p = el('p', f.name + ' '), b = el('button', 'Restaurer'); b.disabled = D.lecture; p.appendChild(b); d.appendChild(p);
      b.onclick = function () { api('restaurer', { slug: f.slug, motif: 'Restaurée depuis les archives' }).then(function (r) { dire(r.message); return charge(f.slug); }).catch(rate); };
    });
  };
  $('imp').onclick = function () {
    var i = el('input'); i.type = 'file'; i.accept = '.csv';
    i.onchange = function () {
      i.files[0].text().then(function (t) {
        return api('importer', { csv: t }).then(function (r) {
          var d = vide(r.message); d.appendChild(el('pre', r.plan.join('\n'))); if (!r.plan.length) return;
          var b = el('button', 'Appliquer', 'p'); d.appendChild(b);
          b.onclick = function () { api('importer', { csv: t, ok: true }).then(function (x) { dire(x.message); return charge(); }).catch(rate); };
        });
      }).catch(rate);
    };
    i.click();
  };
  $('gen').onclick = function () { dire('Régénération en cours…'); $('gen').disabled = true; api('reconstruire', { ok: 1 }).then(function (r) { dire(r.message); }).catch(rate).then(function () { $('gen').disabled = false; }); };
  addEventListener('beforeunload', function (e) { if (sale) e.preventDefault(); });
  charge();
})();
