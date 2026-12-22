"""Version 136 : ce qui fait rester sur le site, partagé par toutes les pages (fichier plus-<empreinte>.js, chargé en différé).

- Barre collante sur les fiches : dès que le titre de la page sort de l'écran, une petite barre garde sous les yeux le nom,
  le cours, la variation du jour et l'avis de l'IA, avec « ☆ Suivre » (les mêmes favoris que l'appli) et « 🔔 Alerte ».
- « Tu as regardé récemment » : les dernières fiches ouvertes (gardées sur l'appareil seulement), en bas des fiches et
  sur l'accueil, pour reprendre où on en était.
- Animations : la courbe du cours se trace, les barres de chances se remplissent, les grands chiffres défilent jusqu'à
  leur valeur. Tout est coupé si l'appareil demande moins d'animations ou si le bouton « Sans animation » est activé.
Rien n'est envoyé : tout reste dans le navigateur (localStorage), comme les favoris de l'appli.
"""

CSS = """
/* version 178 : « Sur cette page » — le sommaire des pages longues, pour aller droit à l'information */
.rbx-som{display:flex;gap:6px;align-items:center;overflow-x:auto;scrollbar-width:none;margin:10px 0 14px;padding:2px 0 4px;-webkit-mask-image:linear-gradient(90deg,#000 92%,transparent);mask-image:linear-gradient(90deg,#000 92%,transparent)}
.rbx-som::-webkit-scrollbar{display:none}
.rbx-som span{flex:0 0 auto;font-size:13px;color:var(--muted);margin-right:2px}
.rbx-som a{flex:0 0 auto;font-size:13.5px;padding:5px 11px;border-radius:999px;border:1px solid var(--line);color:var(--ink);text-decoration:none;white-space:nowrap;background:var(--surface)}
.rbx-som a:hover,.rbx-som a:focus-visible{border-color:var(--accent);color:var(--accent)}
.rbx-som a.on{background:var(--accent);border-color:var(--accent);color:var(--on-accent,#fff)}
main h2[id]{scroll-margin-top:72px}

/* version 136 : barre collante des fiches */
.rbx-barre{position:fixed;left:0;right:0;top:0;z-index:60;display:flex;align-items:center;gap:10px;padding:8px max(14px,env(safe-area-inset-left)) 8px max(14px,env(safe-area-inset-right));
 background:color-mix(in srgb,var(--surface) 92%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line);
 box-shadow:0 6px 18px rgba(0,0,0,.18);transform:translateY(-110%);transition:transform .28s cubic-bezier(.2,.8,.2,1);font-size:15px}
.rbx-barre.on{transform:none}
html.rbx-barre-on .top{transform:translateY(-100%);transition:transform .2s ease}.top{transition:transform .2s ease}
.rbx-barre .n{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1 1 auto}
.rbx-barre .p{font-family:var(--m);font-variant-numeric:tabular-nums;white-space:nowrap}
.rbx-barre .ia{font-weight:700;white-space:nowrap;padding:2px 8px;border-radius:999px;border:1px solid currentColor;font-size:13px}
.rbx-barre button,.rbx-barre a.b{font:inherit;font-size:14px;padding:6px 10px;border-radius:999px;border:1px solid var(--line);background:var(--surface-2);color:var(--ink);cursor:pointer;white-space:nowrap;text-decoration:none}
.rbx-barre button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent,#fff)}
@media (max-width:560px){.rbx-barre{gap:7px;font-size:14px}.rbx-barre .p .v,.rbx-barre a.b span,.rbx-barre a.haut{display:none}.rbx-barre .n{flex:1 1 70px}
 .rbx-barre button,.rbx-barre a.b{padding:6px 9px}.rbx-barre .ia{padding:2px 6px}}
.rbx-suivre{margin:0 6px 0 0}
.rbx-suivre[aria-pressed=true]{background:var(--accent)!important;border-color:var(--accent)!important;color:var(--on-accent,#fff)!important}
.rbx-flash{position:fixed;left:50%;bottom:max(84px,calc(env(safe-area-inset-bottom) + 84px));transform:translateX(-50%);z-index:70;max-width:min(92vw,460px);
 padding:10px 16px;border-radius:12px;background:var(--ink);color:var(--surface);font-size:14px;box-shadow:0 8px 24px rgba(0,0,0,.3)}
@media (prefers-reduced-motion:no-preference){.rbx-flash{animation:rbx-monte .25s ease-out both}}
/* « Ton radar du jour » (accueil, pour qui revient) */
.rb-radar{margin:18px 0 4px;padding:14px;border-radius:16px;border:1px solid var(--line);background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 10%,var(--surface)),var(--surface))}
.rb-radar .rr-t{margin:0 0 10px;font-weight:700;font-size:15px}
.rb-radar ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px}
.rb-radar a{display:flex;gap:10px;align-items:center;padding:10px 12px;border-radius:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink);text-decoration:none;height:100%}
.rb-radar a:hover,.rb-radar a.rr-on{border-color:var(--accent)}
.rb-radar .rr-i{font-size:20px;width:26px;text-align:center}.rb-radar b{display:block;font-size:14px}.rb-radar small{display:block;color:var(--muted);font-size:12.5px}
.rb-radar .rr-pied{margin:10px 0 0;font-size:13px}.rb-radar .rr-pied a{display:inline;border:0;padding:0;background:none;color:var(--accent);text-decoration:underline}
/* « Tu as regardé récemment » */
.rb-recents{margin:22px 0}.rb-recents h2{font-size:18px;margin:0 0 8px}
.rb-recents ul{list-style:none;margin:0;padding:0;display:flex;gap:8px;overflow-x:auto;scrollbar-width:thin;padding-bottom:4px}
.rb-recents li a{display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--ink);text-decoration:none;white-space:nowrap}
.rb-recents li a:hover{border-color:var(--accent)}.rbx-lien{background:none;border:0;padding:0;margin:0;color:var(--accent);text-decoration:underline;font:inherit;cursor:pointer}.rb-recents .x{font-size:13px;margin-left:4px}
/* animations (seulement si l'appareil ne demande pas moins d'animations) */
@media (prefers-reduced-motion:no-preference){
 html:not(.calme):not([data-calme]) .rbx-anim .cs-ligne{stroke-dasharray:1;stroke-dashoffset:1;animation:rbx-trace 1.1s cubic-bezier(.4,0,.2,1) forwards}
 html:not(.calme):not([data-calme]) .rbx-anim .cs-aire{animation:rbx-fondu .9s ease-out .35s both}
 html:not(.calme):not([data-calme]) .rbx-anim .cs-point{animation:rbx-pop .4s cubic-bezier(.2,1.6,.4,1) 1.05s both;transform-box:fill-box;transform-origin:center}
 html:not(.calme):not([data-calme]) .rbx-anim.v-tri i{transform-origin:left;animation:rbx-barre .7s cubic-bezier(.2,.8,.2,1) both}
 html:not(.calme):not([data-calme]) .rbx-anim.v-tri i:nth-child(2){animation-delay:.12s}
 html:not(.calme):not([data-calme]) .rbx-anim.v-tri i:nth-child(3){animation-delay:.24s}
 html:not(.calme):not([data-calme]) .rbx-anim .bar-t i{transform-origin:left;animation:rbx-barre .7s cubic-bezier(.2,.8,.2,1) both}
 html:not(.calme):not([data-calme]) .rbx-anim .bar-t i.b-down{transform-origin:right}
 html:not(.calme):not([data-calme]) .rbx-anim .bar-l:nth-child(3) i{animation-delay:.06s}html:not(.calme):not([data-calme]) .rbx-anim .bar-l:nth-child(4) i{animation-delay:.12s}
 html:not(.calme):not([data-calme]) .rbx-anim .bar-l:nth-child(5) i{animation-delay:.18s}html:not(.calme):not([data-calme]) .rbx-anim .bar-l:nth-child(n+6) i{animation-delay:.24s}
 html:not(.calme):not([data-calme]) .rb-recents li{animation:rbx-monte .35s ease-out both}
 /* version 174 : l'aiguille de l'avis de l'IA part du 50/50, les cartes d'accueil arrivent en cascade, les barres se remplissent */
 html:not(.calme):not([data-calme]) .rc-jauge.rbx-anim i{animation:rbx-aiguille 1s cubic-bezier(.2,.8,.2,1) .15s both}
 html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin{animation:rbx-monte .45s ease-out both}
 html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin:nth-child(2){animation-delay:.06s}html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin:nth-child(3){animation-delay:.12s}
 html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin:nth-child(4){animation-delay:.18s}html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin:nth-child(5){animation-delay:.24s}
 html:not(.calme):not([data-calme]) .chemins-grille.rbx-anim .chemin:nth-child(6){animation-delay:.3s}
 html:not(.calme):not([data-calme]) .rbx-anim .cpt-barre i,html:not(.calme):not([data-calme]) .rbx-anim.cpt-barre i{transform-origin:left;animation:rbx-barre .8s cubic-bezier(.2,.8,.2,1) .2s both}
 html:not(.calme):not([data-calme]) .chemin-guide.rbx-brille{background-size:200% 100%;animation:rbx-brille 2.4s ease-in-out 1s 1}
 html:not(.calme):not([data-calme]) .rb-recents li:nth-child(2){animation-delay:.05s}html:not(.calme):not([data-calme]) .rb-recents li:nth-child(3){animation-delay:.1s}
 html:not(.calme):not([data-calme]) .rb-recents li:nth-child(4){animation-delay:.15s}html:not(.calme):not([data-calme]) .rb-recents li:nth-child(n+5){animation-delay:.2s}
 @keyframes rbx-trace{to{stroke-dashoffset:0}}
 @keyframes rbx-fondu{from{opacity:0}}
 @keyframes rbx-pop{from{transform:scale(0)}}
 @keyframes rbx-barre{from{transform:scaleX(0)}}
 @keyframes rbx-monte{from{opacity:0;transform:translateY(6px)}}
 @keyframes rbx-aiguille{from{left:50%}}
 @keyframes rbx-brille{0%,100%{box-shadow:0 0 0 0 rgba(61,220,132,0)}50%{box-shadow:0 0 0 6px rgba(61,220,132,.18)}}
}
"""

JS = r"""
(function(){
  if(window.__rbx) return; window.__rbx = 1;
  var D = document, H = D.documentElement;
  try{ var st = D.createElement('style'); st.id = 'rbx-css'; st.textContent = __CSS__; D.head.appendChild(st); }catch(e){}
  function calme(){ return matchMedia('(prefers-reduced-motion: reduce)').matches || H.classList.contains('calme') || H.hasAttribute('data-calme') || (D.body && D.body.classList.contains('calme')); }
  function lire(k, d){ try{ var v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? d : v; }catch(e){ return d; } }
  function ecrire(k, v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){} }
  function esc(s){ return String(s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  var en = (H.lang || '').slice(0, 2) === 'en';
  var CLE_FAV = 'radar-bourse-favoris', CLE_REC = 'rb-recents-v1';
  var info = D.getElementById('rb-fiche'), F = info ? info.dataset : null;

  /* ---- 1. fiche vue : on la range dans « récemment » ---- */
  if(F && F.tk){
    var rec = lire(CLE_REC, []).filter(function(x){ return x && x.tk !== F.tk; });
    rec.unshift({tk: F.tk, n: F.nom, u: location.pathname, t: Date.now()});
    ecrire(CLE_REC, rec.slice(0, 12));
  }

  /* ---- 2. « Tu as regardé récemment » ---- */
  function recents(){
    var z = D.getElementById('rb-recents'); if(!z) return;
    var L = lire(CLE_REC, []).filter(function(x){ return x && x.tk && x.u && (!F || x.tk !== F.tk); }).slice(0, 8);
    if(L.length < (F ? 2 : 1)){ z.hidden = true; return; }
    z.innerHTML = '<h2>' + (en ? 'You looked at recently' : 'Tu as regardé récemment') + '</h2><ul>' + L.map(function(x){
      return '<li><a href="' + esc(x.u) + '">' + esc(x.n || x.tk) + '</a></li>'; }).join('') + '</ul>'
      + '<p class="muted" style="font-size:13px;margin:6px 0 0">' + (en ? 'Kept on this device only. ' : 'Gardé sur cet appareil seulement. ')
      + '<button type="button" class="rbx-lien" id="rb-rec-x">' + (en ? 'Clear' : 'Effacer') + '</button></p>';
    z.hidden = false;
    var x = D.getElementById('rb-rec-x'); if(x) x.onclick = function(){ ecrire(CLE_REC, []); z.hidden = true; };
  }

  /* ---- 2 bis. « Ton radar du jour » (accueil) : pour qui revient, ce qui l'attend aujourd'hui (version 137) ---- */
  function radarDuJour(){
    var z = D.getElementById('rb-radar'); if(!z) return;
    var j = function(d){ var x = new Date(d); return x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0'); };
    var auj = j(Date.now()), L = [];
    var pr = lire('radar-prono-v1', null);
    if(pr && pr.jours){
      var joue = !!pr.jours[auj];
      L.push(['#prono', joue ? '✓' : '🎯', joue ? 'Pronostic du jour joué' : 'Ton pronostic du jour t\u2019attend',
              (+pr.serie || 0) ? 'série de ' + (+pr.serie) + ' jour' + (+pr.serie > 1 ? 's' : '') + (joue ? '' : ' à garder') : (joue ? 'reviens demain pour le résultat' : '30 secondes'), !joue]);
    }
    var ac = lire('radar-academie', null);
    if(ac && typeof ac === 'object'){
      var faits = Object.keys(ac).filter(function(k){ return ac[k] && typeof ac[k] === 'object' && ac[k].fait; }).length;
      L.push(['formation.html', '📚', faits ? 'Continuer l\u2019Académie' : 'Commencer l\u2019Académie', faits + ' chapitre' + (faits > 1 ? 's' : '') + ' validé' + (faits > 1 ? 's' : ''), false]);
    }
    var fv = lire(CLE_FAV, []);
    if(Array.isArray(fv) && fv.length) L.push(['mon-espace.html', '★', 'Tes favoris', fv.length + ' suivi' + (fv.length > 1 ? 's' : '') + ' · ce qui a bougé', false]);
    var df = lire('radar-bourse-defis-v1', null);
    if(Array.isArray(df) && df.length){ var enc = df.filter(function(x){ return x && !x.fin; }).length;
      L.push(['index.html#simulation', '⚔', 'Tes paris contre l\u2019IA', enc + ' en cours', false]); }
    if(!L.length){ z.hidden = true; return; }
    L.push(['defi-du-jour.html', '🧩', 'Le défi du jour', 'nouveau chaque matin', false]);
    z.innerHTML = '<p class="rr-t">' + (en ? 'Your radar for today' : 'Ton radar du jour') + '</p><ul>' + L.slice(0, 5).map(function(x){
      return '<li><a href="' + x[0] + '"' + (x[4] ? ' class="rr-on"' : '') + '><span class="rr-i" aria-hidden="true">' + x[1] + '</span><span><b>' + esc(x[2]) + '</b><small>' + esc(x[3]) + '</small></span></a></li>'; }).join('')
      + '</ul><p class="rr-pied"><a href="mon-espace.html">Mon espace : tout ce que tu as fait</a></p>';
    z.hidden = false;
  }

  /* ---- 3. ☆ Suivre (mêmes favoris que l'appli) ---- */
  function fav(){ return new Set(lire(CLE_FAV, [])); }
  function majSuivre(){
    if(!F) return; var on = fav().has(F.tk);
    D.querySelectorAll('.rbx-suivre-b').forEach(function(b){ b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.textContent = on ? (en ? '★ Following' : '★ Suivi') : (en ? '☆ Follow' : '☆ Suivre'); });
  }
  function basculer(){
    var S = fav(); if(S.has(F.tk)) S.delete(F.tk); else S.add(F.tk);
    ecrire(CLE_FAV, Array.from(S)); majSuivre();
    var n = D.createElement('div'); n.className = 'rbx-flash'; n.setAttribute('role', 'status');
    n.textContent = S.has(F.tk) ? (en ? 'Added to your favourites (on this device)' : 'Ajouté à tes favoris (retrouve-les dans l’appli, filtre « Mes favoris »)') : (en ? 'Removed from your favourites' : 'Retiré de tes favoris');
    D.body.appendChild(n); setTimeout(function(){ n.remove(); }, 2600);
  }

  /* ---- 4. barre collante ---- */
  function barre(){
    if(!F || !F.tk) return;
    var h1 = D.querySelector('main h1'); if(!h1) return;
    var ia = F.ia !== undefined && F.ia !== '' ? +F.ia : null, v = F.v !== undefined && F.v !== '' ? +F.v : null;
    var b = D.createElement('div'); b.className = 'rbx-barre'; b.setAttribute('role', 'region'); b.setAttribute('aria-label', en ? 'Quick bar' : 'Barre rapide');
    b.innerHTML = '<span class="n">' + esc(F.nom) + '</span>'
      + (F.px ? '<span class="p">' + esc(F.px) + (v !== null ? ' <span class="v ' + (v > 0 ? 'up' : v < 0 ? 'down' : '') + '">' + (v > 0 ? '+' : '') + (v * 100).toFixed(1).replace('.', en ? '.' : ',') + ' %</span>' : '') + '</span>' : '')
      + (ia !== null ? '<span class="ia ' + (ia >= .5 ? 'up' : 'down') + '" title="' + (en ? 'AI call: chances of a rise next month' : 'Avis de l’IA : chances de hausse le mois prochain') + '">IA ' + (ia >= .5 ? '↑' : '↓') + Math.round((ia >= .5 ? ia : 1 - ia) * 100) + '</span>' : '')
      + '<button type="button" class="rbx-suivre-b" aria-pressed="false"></button>'
      + (D.getElementById('h-alerte') ? '<a class="b" href="#h-alerte" aria-label="' + (en ? 'Alert' : 'Alerte') + '">🔔<span> ' + (en ? 'Alert' : 'Alerte') + '</span></a>' : '')
      + '<a class="b haut" href="#contenu" aria-label="' + (en ? 'Back to top' : 'Remonter en haut') + '">↑</a>';
    D.body.appendChild(b);
    b.querySelector('.rbx-suivre-b').onclick = basculer;
    if('IntersectionObserver' in window){
      new IntersectionObserver(function(e){ var on = !e[0].isIntersecting && e[0].boundingClientRect.top < 0; b.classList.toggle('on', on); H.classList.toggle('rbx-barre-on', on); }).observe(h1);   // version 177 : l'en-tête s'efface sous la barre rapide
    }
    // aussi un bouton « ☆ Suivre » en haut de la fiche, sous le titre
    // version 147 : rangé avec les autres boutons de la fiche (une seule ligne de boutons ronds)
    var fa = D.querySelector('main .f-actions'), sb;
    if(fa){ fa.insertAdjacentHTML('afterbegin', '<button type="button" class="btn ghost rbx-suivre rbx-suivre-b" aria-pressed="false"></button>'); sb = fa.firstElementChild; }
    else {
      var p = D.createElement('p'); p.style.margin = '-6px 0 12px';
      p.innerHTML = '<button type="button" class="btn ghost rbx-suivre rbx-suivre-b" aria-pressed="false" style="font-size:14px;padding:7px 12px"></button>';
      var apres = h1.nextElementSibling && h1.nextElementSibling.classList.contains('muted') ? h1.nextElementSibling : h1;
      apres.insertAdjacentElement('afterend', p); sb = p.querySelector('button');
    }
    sb.onclick = basculer;
    majSuivre();
    addEventListener('storage', function(e){ if(e.key === CLE_FAV) majSuivre(); });
  }

  /* ---- 5. animations à l'apparition ---- */
  function animer(){
    if(calme() || !('IntersectionObserver' in window)) return;
    var cibles = D.querySelectorAll('.courbe, .v-tri, .barres, .rc-jauge, .chemins-grille, .cpt-stats');   // version 174 : + jauge, cartes, tableau de bord
    D.querySelectorAll('.chemin-guide').forEach(function(g){ g.classList.add('rbx-brille'); });
    var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add('rbx-anim'); io.unobserve(e.target); } }); }, {threshold: .25});
    cibles.forEach(function(c){ var r = c.getBoundingClientRect(); if(r.top < innerHeight && r.bottom > 0) c.classList.add('rbx-anim'); else io.observe(c); });
    compter(D);
  }
  function compter(racineEl){
    if(calme()) return;
    var els = racineEl.querySelectorAll('[data-compte]:not([data-compte-ok]), .kpi .v:not([data-compte-ok]), .rc-t > b:first-child:not([data-compte-ok])');
    var io = new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ io.unobserve(e.target); defile(e.target); } }); }, {threshold: .4});
    els.forEach(function(el){ el.setAttribute('data-compte-ok', '1'); io.observe(el); });
  }
  function defile(el){
    var txt = el.textContent, m = txt.match(/-?\d{1,3}(?:[\s\u00a0\u202f]\d{3})+([.,]\d+)?|-?\d+([.,]\d+)?/);   // version 174 : l'espace après le nombre n'est plus avalé
    if(!m) return;
    var fr = m[1] || m[2], brut = m[0], dec = fr ? fr.length - 1 : 0, sep = fr ? fr[0] : ',';
    var cible = parseFloat(brut.replace(/[\s  ]/g, '').replace(',', '.'));
    if(!isFinite(cible) || Math.abs(cible) < 2) return;
    var avant = txt.slice(0, m.index), apres = txt.slice(m.index + brut.length), t0 = performance.now(), duree = 900;
    var milliers = /[\s\u00a0\u202f]/.test(brut);
    function fmt(v){ var s = v.toFixed(dec); if(milliers){ var p = s.split('.'); p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' '); s = p.join('.'); } return dec ? s.replace('.', sep) : s; }
    el.setAttribute('aria-label', txt.trim());
    (function pas(t){ var k = Math.min(1, (t - t0) / duree), e = 1 - Math.pow(1 - k, 3);
      el.textContent = avant + fmt(cible * e) + apres;
      if(k < 1) requestAnimationFrame(pas); else { el.textContent = txt; el.removeAttribute('aria-label'); } })(t0);
  }

  // version 178 : sommaire « Sur cette page » sur les pages longues (4 grandes parties ou plus)
  function sommaire(){
    var M = D.querySelector('main'); if(!M || D.querySelector('.rbx-som,#ta-q,.a-nav,.a-cote,[data-pas-sommaire]')) return;
    var p = location.pathname; if(/(\/|index\.html|app-en\.html)$/.test(p)) return;
    var h1 = M.querySelector('h1'); if(!h1) return;
    var hs = [].filter.call(M.querySelectorAll('h2'), function(h){ return h.offsetParent !== null && !h.closest('nav,footer,dialog,.rbv,.rbx-barre,aside,details:not([open])') && h.textContent.trim().length > 2; });
    if(hs.length < 4 || hs.length > 14) return;
    var en = H.lang === 'en', nav = D.createElement('nav'); nav.className = 'rbx-som'; nav.setAttribute('aria-label', en ? 'On this page' : 'Sur cette page');
    nav.innerHTML = '<span>' + (en ? 'On this page :' : 'Sur cette page :').replace(' :', en ? ':' : '\u00a0:') + '</span>';
    hs.forEach(function(h, i){
      if(!h.id) h.id = 'partie-' + (i + 1);
      var t = h.textContent.replace(/\s+/g, ' ').trim(); if(t.length > 34) t = t.slice(0, 32).replace(/\s+\S*$/, '') + '…';
      var a = D.createElement('a'); a.href = '#' + h.id; a.textContent = t; nav.appendChild(a);
    });
    // placé juste avant la 1re partie (et pas sous le titre) : rien ne bouge dans le haut de la page pendant le chargement
    // (Google mesure ces décalages, le « CLS »)
    hs[0].insertAdjacentElement('beforebegin', nav);
    if('IntersectionObserver' in window){
      var liens = nav.querySelectorAll('a'), vis = {};
      var io = new IntersectionObserver(function(es){ es.forEach(function(e){ vis[e.target.id] = e.isIntersecting ? e.boundingClientRect.top : null; });
        var best = null; hs.forEach(function(h){ if(vis[h.id] != null && best == null) best = h.id; });
        if(best) [].forEach.call(liens, function(a){ a.classList.toggle('on', a.getAttribute('href') === '#' + best); }); }, {rootMargin: '-60px 0px -55% 0px'});
      hs.forEach(function(h){ io.observe(h); });
    }
  }

  function go(){
    barre(); recents(); radarDuJour(); animer(); try{ sommaire(); }catch(e){}
    // l'appli remplit ses chiffres un peu plus tard : on repasse une fois
    setTimeout(function(){ compter(D); recents(); }, 1500);
  }
  if(D.readyState === 'loading') D.addEventListener('DOMContentLoaded', go); else go();
})();
"""


def code() -> str:
    import json
    return JS.replace("__CSS__", json.dumps(CSS.strip()))


def nom() -> str:
    import hashlib
    return "plus-" + hashlib.sha1(code().encode("utf-8")).hexdigest()[:10] + ".js"
