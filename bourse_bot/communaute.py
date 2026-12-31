"""Version 119 : la communauté Radar Bourse — comptes, commentaires modérés, sauvegarde de « Mon espace » dans le compte.

Le serveur (serveur_communaute/worker.js) tourne gratuitement chez Cloudflare ; il est installé par installer_communaute.py,
qui enregistre son adresse dans la variable GitHub RADAR_COMMU_API. Tant qu'elle n'est pas réglée, rien n'apparaît sur le site.

Ce que voit le visiteur :
- « Mon compte » (compte.html) : créer un compte (pseudo + mot de passe, sans e-mail), se connecter, code de secours,
  sauvegarder / récupérer sa progression (Académie, portefeuille, favoris…) sur tous ses appareils, supprimer son compte ;
- des commentaires en bas de chaque fiche et dans la page « Discussions » (4 salons), avec signalement ;
- les règles de la communauté et ce qui est enregistré (regles-communaute.html).
Pour toi : moderation.html (non indexée), où tu colles ta clé de modération une fois (gardée seulement dans ton navigateur).
"""
from __future__ import annotations

import json
import os
import re

from . import mon_espace, seo

_e = seo._e

SALONS = [("general", "Discussion générale", "Tout ce qui concerne la Bourse, la crypto et le site."),
          ("crypto", "Crypto", "Bitcoin, Ethereum, altcoins, memecoins : vos avis et vos questions."),
          ("actions", "Actions et ETF", "Actions françaises, américaines, ETF, PEA."),
          ("debutants", "Débutants : vos questions", "Aucune question n'est bête : on apprend ensemble.")]


def api() -> str:
    u = os.environ.get("RADAR_COMMU_API", "").strip().rstrip("/")
    return u if re.fullmatch(r"https://[a-z0-9.-]{3,120}(/[a-z0-9._-]{0,40})?", u, re.I) else ""


def google_id() -> str:
    """Version 121 : identifiant client Google (public, ce n'est pas un secret) pour « Continuer avec Google »."""
    from . import config
    g = (os.environ.get("RADAR_GOOGLE_ID", "") or getattr(config, "GOOGLE_CLIENT_ID", "")).strip()
    return g if re.fullmatch(r"[0-9]{5,20}-[a-z0-9]{10,40}\.apps\.googleusercontent\.com", g) else ""


def csp_google(c: str) -> str:
    if not c or not google_id():
        return c
    c = c.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/client", 1)
    c = c.replace("style-src 'self' 'unsafe-inline'", "style-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/style", 1)
    c = c.replace("connect-src 'self'", "connect-src 'self' https://accounts.google.com/gsi/", 1)
    return c.rstrip("; ") + "; frame-src https://accounts.google.com/gsi/"


def actif() -> bool:
    return bool(api())


def csp(c: str) -> str:
    a = api()
    if not c or not a or a in c:
        return c
    return c.replace("connect-src 'self'", f"connect-src 'self' {a}", 1)


JS = r"""/* Radar Bourse — communauté (version 119). Aucune donnée n'est envoyée tant qu'on n'utilise pas le compte ou les commentaires. */
(function(){
const API=document.documentElement.dataset.commu||(window.RBC_API||'');if(!API)return;
const K='rb-session',P='rb-pseudo';
const get=k=>{try{return localStorage.getItem(k)}catch(e){return null}},set=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}};
async function appel(m,ch,corps,admin){const h={'Content-Type':'application/json'};const t=admin||get(K);if(t)h.Authorization='Bearer '+t;
  let r;try{r=await fetch(API+ch,{method:m,headers:h,body:corps?JSON.stringify(corps):undefined})}catch(e){return {ok:false,erreur:'Serveur injoignable : vérifie ta connexion et réessaie.'}}
  let j={};try{j=await r.json()}catch(e){}if(r.status===401&&!admin&&t&&ch!=='/connexion')set(K,null);if(r.status===404&&j.erreur==='Adresse inconnue.')return {ok:false,inactif:true,erreur:'Cette fonction arrive bientôt : le serveur est en cours de mise à jour.'};return j.ok===undefined?{ok:false,erreur:'Erreur du serveur.'}:j}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const quand=d=>{const s=(Date.now()-d)/1e3;return s<60?'à l’instant':s<3600?'il y a '+Math.floor(s/60)+' min':s<86400?'il y a '+Math.floor(s/3600)+' h':s<86400*30?'il y a '+Math.floor(s/86400)+' j':new Date(d).toLocaleDateString('fr-FR')};
const base=(document.querySelector('link[rel=canonical]')||{}).href?'':'';
const racine=document.documentElement.dataset.racine||'';
window.RBC={api:API,appel,connecte:()=>!!get(K),pseudo:()=>get(P),
  entrer:(j)=>{set(K,j.jeton);set(P,j.pseudo);document.dispatchEvent(new Event('rbc-change'))},
  sortir:()=>{appel('POST','/deconnexion');set(K,null);set(P,null);document.dispatchEvent(new Event('rbc-change'))}};
// ---------- commentaires : <section class="rbc-com" data-page="titres/aapl" data-titre="Apple">
function brancher(sec){const page=sec.dataset.page;if(!page)return;
  sec.innerHTML=`<h2>${esc(sec.dataset.titre||'Commentaires')}</h2><div class="rbc-form"></div><ol class="rbc-liste" aria-live="polite"><li class="muted">Chargement des commentaires…</li></ol>
   <p class="muted rbc-pied">Respect, pas de lien, pas de conseil d'achat présenté comme sûr : <a href="${racine}regles-communaute.html">règles de la communauté</a>. Les avis des membres ne sont pas ceux de Radar Bourse.</p>`;
  const form=sec.querySelector('.rbc-form'),liste=sec.querySelector('.rbc-liste');
  const formulaire=()=>{if(!RBC.connecte()){form.innerHTML=`<p class="rbc-invite"><a class="btn" href="${racine}compte.html?retour=${encodeURIComponent(location.pathname)}">Créer un compte ou se connecter pour commenter</a> <span class="muted">gratuit, sans e-mail</span></p>`;return}
    form.innerHTML=`<label class="sr" for="rbc-t-${page.replace(/\W/g,'')}">Ton commentaire</label><textarea id="rbc-t-${page.replace(/\W/g,'')}" maxlength="1000" rows="3" placeholder="Ton avis, ta question… (connecté en tant que ${esc(RBC.pseudo())})"></textarea>
     <div class="rbc-act"><button type="button" class="btn">Publier</button><span class="rbc-msg" role="status"></span></div>`;
    const ta=form.querySelector('textarea'),bt=form.querySelector('button'),msg=form.querySelector('.rbc-msg');
    bt.onclick=async()=>{const t=ta.value.trim();if(t.length<2){msg.textContent='Écris au moins quelques mots.';return}bt.disabled=true;msg.textContent='Publication…';
      const r=await appel('POST','/commentaires',{page,texte:t});bt.disabled=false;
      if(!r.ok){msg.textContent=r.erreur||'Impossible de publier.';formulaire.r&&0;return}
      ta.value='';msg.textContent='Publié ✓';try{goatcounter.count({path:'commentaire/publie',title:page,event:true})}catch(e){}charger()}};
  const rendu=L=>{if(!L.length){liste.innerHTML='<li class="muted rbc-vide">Pas encore de commentaire : lance la discussion !</li>';return}
    const moi=(RBC.pseudo()||'').toLowerCase();
    liste.innerHTML=L.slice().reverse().map(c=>`<li class="rbc-c" data-id="${esc(c.id)}"><div class="rbc-tete"><b>${esc(c.p)}</b>${c.plus?' <span class="rbc-plus" title="Membre Radar Bourse+">★ Radar+</span>':''} <span class="muted">${quand(c.d)}</span></div><p>${esc(c.t).replace(/\n/g,'<br>')}</p>
      <div class="rbc-outils">${c.p.toLowerCase()===moi?'<button type="button" data-a="suppr">Supprimer</button>':RBC.connecte()?'<button type="button" data-a="sig">Signaler</button>':''}</div></li>`).join('');
    liste.querySelectorAll('button[data-a]').forEach(b=>b.onclick=async()=>{const li=b.closest('li'),id=li.dataset.id;
      if(b.dataset.a==='suppr'){if(!confirmer(b))return;const r=await appel('DELETE','/commentaires',{page,id});if(r.ok)li.remove();else b.textContent=r.erreur||'Erreur'}
      else{const r=await appel('POST','/signaler',{page,id});b.textContent=r.ok?'Signalé, merci':(r.erreur||'Erreur');b.disabled=true;if(r.cache)li.remove()}})};
  const confirmer=b=>{if(b.dataset.ok)return true;b.dataset.ok=1;b.textContent='Confirmer la suppression ?';return false};
  async function charger(){const r=await appel('GET','/commentaires?page='+encodeURIComponent(page));if(!r.ok){liste.innerHTML='<li class="muted">Commentaires indisponibles pour le moment.</li>';return}
    rendu(r.commentaires||[]);const n=sec.dataset.compteur?document.getElementById(sec.dataset.compteur):null;if(n)n.textContent=(r.commentaires||[]).length}
  formulaire();charger();document.addEventListener('rbc-change',()=>{formulaire();charger()})}
// ---------- version 124 : le sondage des membres <section class="rbc-vote" data-page="titres/aapl" data-nom="Apple" data-ia="h|b" data-iap="56">
function sondage(sec){const page=sec.dataset.page,nom=sec.dataset.nom||'ce titre',ia=sec.dataset.ia,iap=sec.dataset.iap;
  sec.innerHTML=`<h2>Et toi, tu vois ${esc(nom)} monter ou baisser ?</h2><p class="muted">Dans un mois, plus haut ou plus bas qu'aujourd'hui ? Même question que l'IA. Un clic, et tu vois l'avis des autres membres à côté du sien.</p>
    <div class="rbc-v-bt"><button type="button" class="btn ghost" data-s="h">📈 Hausse</button><button type="button" class="btn ghost" data-s="b">📉 Baisse</button></div>
    <div class="rbc-v-res" aria-live="polite"></div><p class="rbc-msg"></p>`;
  const res=sec.querySelector('.rbc-v-res'),msg=sec.querySelector('.rbc-msg'),bts=sec.querySelectorAll('[data-s]');
  const montrer=r=>{const n=(r.h||0)+(r.b||0);bts.forEach(b=>b.setAttribute('aria-pressed',r.moi===b.dataset.s?'true':'false'));
    const ph=n?Math.round(100*r.h/n):0;
    res.innerHTML=(n?`<div class="rbc-v-barre" role="img" aria-label="${ph} % des membres voient une hausse"><i style="width:${ph}%"></i></div>
      <p><b>Les membres :</b> ${ph} % hausse, ${100-ph} % baisse <span class="muted">(${n} vote${n>1?'s':''} ce mois)</span></p>`:'<p class="muted">Pas encore de vote ce mois : sois le premier !</p>')+
      (ia?`<p><b>L'IA :</b> ${ia==='h'?'hausse':'baisse'}, ${esc(iap)} chances sur 100.</p>`:'')};
  const charger=async()=>{const r=await appel('GET','/votes?page='+encodeURIComponent(page));if(r.ok)montrer(r)};
  bts.forEach(b=>b.onclick=async()=>{if(!RBC.connecte()){msg.innerHTML=`<a href="${racine}compte.html?retour=${encodeURIComponent(location.pathname)}">Crée un compte gratuit (30 secondes) pour voter</a>`;return}
    const r=await appel('POST','/votes',{page,sens:b.dataset.s});if(!r.ok){msg.textContent=r.erreur||'Erreur';return}msg.textContent='Vote enregistré ✓ Tu peux changer d’avis quand tu veux.';montrer(r);
    try{goatcounter.count({path:'vote/'+b.dataset.s,title:page,event:true})}catch(e){}});
  charger();document.addEventListener('rbc-change',charger)}
const go=()=>{document.querySelectorAll('section.rbc-vote').forEach(s=>{if('IntersectionObserver' in window){const io=new IntersectionObserver(e=>{if(e.some(x=>x.isIntersecting)){io.disconnect();sondage(s)}},{rootMargin:'400px'});io.observe(s)}else sondage(s)});
  document.querySelectorAll('section.rbc-com').forEach(s=>{if('IntersectionObserver' in window){const io=new IntersectionObserver(e=>{if(e.some(x=>x.isIntersecting)){io.disconnect();brancher(s)}},{rootMargin:'600px'});io.observe(s)}else brancher(s)});
  document.querySelectorAll('[data-rbc-etat]').forEach(a=>{const m=()=>{a.textContent=RBC.connecte()?'👤 '+RBC.pseudo():'Se connecter'};m();document.addEventListener('rbc-change',m)})};
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',go):go();
})();
"""

CSS = """<style>
.rbc-com{margin:28px 0 8px;border-top:1px solid var(--line);padding-top:8px}
.rbc-com textarea{width:100%;box-sizing:border-box;font:inherit;font-size:16px;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);resize:vertical}
.rbc-act{display:flex;gap:10px;align-items:center;margin:8px 0}.rbc-msg{font-size:14px;color:var(--muted)}
.rbc-liste{list-style:none;padding:0;margin:12px 0}.rbc-c{border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:8px 0;background:var(--surface)}
.rbc-plus{display:inline-block;font-size:11.5px;font-weight:700;padding:1px 7px;border-radius:99px;background:color-mix(in srgb,#f2c14e 22%,transparent);color:inherit;border:1px solid color-mix(in srgb,#f2c14e 60%,transparent);vertical-align:1px}
.rbc-c p{margin:6px 0;white-space:normal;overflow-wrap:anywhere}.rbc-tete{font-size:14.5px}.rbc-outils button{background:none;border:0;color:var(--muted);font:inherit;font-size:13px;cursor:pointer;padding:2px 0}
.rbc-outils button:hover{color:var(--ink);text-decoration:underline}.rbc-pied{font-size:13px}.rbc-vide{padding:8px 0}
.rbc-vote{margin:24px 0 8px;border:1px solid var(--line);border-radius:14px;padding:6px 16px 10px;background:var(--surface)}
.rbc-v-bt{display:flex;gap:10px;flex-wrap:wrap}.rbc-v-bt button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent,#fff)}
.rbc-v-barre{height:10px;border-radius:99px;background:var(--down);overflow:hidden;margin:12px 0 4px}.rbc-v-barre i{display:block;height:100%;background:var(--up)}
#g-bouton,#g-bouton iframe{color-scheme:light}   /* sinon Google dessine un rectangle blanc autour du bouton en mode sombre */
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.cpt-form{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;max-width:420px}.cpt-form input{min-width:0;max-width:100%}.cpt-form label{display:flex;flex-direction:column;gap:5px;font-size:14px}
.cpt-form input{font:inherit;font-size:16px;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
.cpt-onglets{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}.cpt-onglets button{border:1px solid var(--line);background:none;color:inherit;font:inherit;padding:8px 14px;border-radius:999px;cursor:pointer}
.cpt-onglets button[aria-selected=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent,#fff)}
.cpt-code{font-family:var(--m,monospace);font-size:20px;letter-spacing:1px;padding:12px;border:2px dashed var(--accent);border-radius:10px;text-align:center;user-select:all}
.cpt-msg{min-height:1.3em}.cpt-ok{color:var(--up)}.cpt-ko{color:var(--down)}
</style>"""


def section(page: str, titre: str = "Commentaires", prefixe: str = "") -> str:
    """Bloc de commentaires (vide si la communauté n'est pas installée)."""
    if not actif():
        return ""
    return (f"<section class='rbc-com' data-page='{_e(page)}' data-titre='{_e(titre)}'><h2>{_e(titre)}</h2>"
            "<noscript><p>Les commentaires ont besoin de JavaScript.</p></noscript></section>")


def sondage(page: str, nom: str, ia: str = "", iap: str = "") -> str:
    """Version 124 : « Et toi, hausse ou baisse ? » — vote des membres à côté de l'avis de l'IA (vide sans communauté)."""
    if not actif():
        return ""
    return (f"<section class='rbc-vote' data-page='{_e(page)}' data-nom='{_e(nom)}' data-ia='{_e(ia)}' data-iap='{_e(iap)}'>"
            f"<h2>Et toi, tu vois {_e(nom)} monter ou baisser ?</h2><noscript><p>Le sondage a besoin de JavaScript.</p></noscript></section>")


def bouton_compte(prefixe: str = "") -> str:
    """Version 122 : le compte en haut à droite de chaque page (avatar + pseudo, ou « Se connecter »). Sans appel au serveur :
    le pseudo est lu dans ce navigateur, donc rien ne ralentit la page."""
    if not actif():
        return ""
    return (f"<a class='rb-moi' href='{prefixe}compte.html' title='Mon compte'><span class='rb-av' aria-hidden='true'>"
            "<svg viewBox='0 0 24 24' width='16' height='16'><circle cx='12' cy='8' r='4' fill='currentColor'/><path d='M4 21a8 8 0 0 1 16 0' fill='currentColor'/></svg></span>"
            "<span class='rb-moi-t'>Se connecter</span></a>"
            "<script>(function(){let p='';try{p=localStorage.getItem('rb-pseudo')||'';if(!localStorage.getItem('rb-session'))p=''}catch(e){}"
            "const a=document.currentScript.previousElementSibling;if(!p)return;let h=0;for(const c of p)h=(h*31+c.charCodeAt(0))%360;"
            "a.classList.add('co');a.querySelector('.rb-av').textContent=p[0].toUpperCase();a.querySelector('.rb-av').style.background='hsl('+h+' 60% 45%)';"
            "a.querySelector('.rb-moi-t').textContent=p;a.title='Mon compte ('+p+')'})();</script>"
            "<style>.rb-moi{display:inline-flex;align-items:center;gap:7px;padding:4px 10px 4px 4px;border:1px solid var(--line,rgba(127,127,127,.35));border-radius:999px;"
            "text-decoration:none;color:inherit;font-size:14px;font-weight:600;white-space:nowrap;max-width:170px;flex:none}"
            ".rb-moi:hover{border-color:var(--accent,#7398ff)}.rb-av{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;"
            "background:rgba(127,127,127,.25);color:#fff;font-size:13px;font-weight:800;flex:none}.rb-moi-t{overflow:hidden;text-overflow:ellipsis}"
            "@media (max-width:640px){.rb-moi{padding:3px}.rb-moi-t{display:none}}</style>")


CSS_VERROU = """<style>html.rb-verrou main{filter:blur(7px);pointer-events:none;user-select:none}
html.rb-verrou body{overflow:hidden}
.rbv-fond{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:18px;background:color-mix(in srgb,var(--bg,#0b1426) 62%,transparent);backdrop-filter:blur(2px)}
.rbv{width:min(440px,100%);max-height:calc(100vh - 36px);overflow:auto;box-sizing:border-box;background:var(--surface,#14213d);color:var(--ink,#fff);border:1px solid var(--line,#2a3a5e);border-radius:22px;padding:28px 26px 22px;box-shadow:0 24px 60px rgba(0,0,0,.45);text-align:center;animation:rbv-in .35s cubic-bezier(.2,.8,.2,1)}
@keyframes rbv-in{from{opacity:0;transform:translateY(14px) scale(.98)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.rbv{animation:none}}html.calme .rbv{animation:none}
.rbv-ic{width:58px;height:58px;margin:0 auto 12px;border-radius:18px;display:grid;place-items:center;background:color-mix(in srgb,var(--accent,#7398ff) 18%,transparent);color:var(--accent,#7398ff)}
.rbv h2{margin:0 0 8px;font-size:23px;line-height:1.2}.rbv p{margin:0 0 16px;color:var(--muted,#b9c3d6);font-size:15.5px;line-height:1.5}
.rbv-b{display:flex;align-items:center;justify-content:center;gap:10px;width:100%;box-sizing:border-box;padding:13px 16px;border-radius:999px;font:inherit;font-weight:700;font-size:16px;text-decoration:none;margin:0 0 10px;border:1px solid var(--line,#2a3a5e);color:inherit;background:transparent}
.rbv-b:hover,.rbv-b:focus-visible{border-color:var(--accent,#7398ff)}
.rbv a.rbv-g,.rbv a.rbv-g:visited{background:#fff;color:#1f1f1f!important;border-color:#dadce0}.rbv a.rbv-b:not(.rbv-g){color:var(--ink,#fff)}.rbv a.rbv-g:hover,.rbv a.rbv-g:focus-visible{background:#eef3fd}
.rbv-ou{display:flex;align-items:center;gap:12px;color:var(--muted,#b9c3d6);font-size:13px;margin:6px 0 12px}
.rbv-ou:before,.rbv-ou:after{content:'';flex:1;height:1px;background:var(--line,#2a3a5e)}
.rbv-pts{list-style:none;padding:0;margin:0 0 18px;text-align:left;display:grid;gap:6px;font-size:14.5px}
.rbv-pts li:before{content:'\\2713';color:var(--up,#35c27d);font-weight:800;margin-right:8px}
.rbv-bas{font-size:14px;margin:6px 0 0!important}.rbv-bas a{color:inherit}</style>"""

JS_VERROU = r"""<script>(function(){var co=false;try{co=!!localStorage.getItem('rb-session')}catch(e){}if(co)return;
var R=__R__,P=__P__,N=__N__,ret=encodeURIComponent(location.pathname+location.hash);
document.documentElement.classList.add('rb-verrou');
function poser(){if(document.querySelector('.rbv-fond'))return;var m=document.querySelector('main');if(m){m.setAttribute('aria-hidden','true');m.inert=true}
var f=document.createElement('div');f.className='rbv-fond';
f.innerHTML='<div class="rbv" role="dialog" aria-modal="true" aria-labelledby="rbv-t">'
+'<div class="rbv-ic" aria-hidden="true"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/></svg></div>'
+'<h2 id="rbv-t">Continue l’Académie avec ton compte</h2>'
+'<p>Le premier chapitre était offert. Pour suivre les '+N+' autres, crée ton compte Radar Bourse : gratuit, en 10 secondes.</p>'
+'<ul class="rbv-pts"><li>Tous les chapitres, quiz et exercices</li><li>Ta progression gardée sur tous tes appareils</li><li>Ton certificat à la fin</li></ul>'
+'<a class="rbv-b rbv-g" href="'+R+'compte.html?retour='+ret+'&google=1">Continuer avec Google</a>'
+'<div class="rbv-ou">ou</div>'
+'<a class="rbv-b" href="'+R+'compte.html?retour='+ret+'&o=creer">Créer un compte avec un pseudo</a>'
+'<p class="rbv-bas">Déjà membre ? <a href="'+R+'compte.html?retour='+ret+'&o=entrer"><b>Se connecter</b></a> · <a href="'+P+'">Revoir le chapitre 1</a></p></div>';
document.body.appendChild(f);var a=f.querySelector('a');if(a)a.focus({preventScroll:true});
try{if(window.goatcounter&&goatcounter.count)goatcounter.count({path:'academie/verrou',title:document.title,event:true})}catch(e){}}
window.addEventListener('storage',function(e){if(e.key==='rb-session'&&e.newValue)location.reload()});
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',poser):poser()})();</script>"""


def script_compte_requis(premier: str, n_chapitres: int, prefixe: str = "../") -> str:
    """Version 142 : à partir du 2e chapitre de l'Académie, un compte gratuit est demandé (le 1er chapitre est offert).
    Le cours reste dans la page (Google le lit ; il est balisé « réservé aux membres » dans les données structurées, comme
    Google le demande pour les contenus à inscription). Sans compte sur cet appareil, il est flouté et une carte propose de
    se connecter. Vérification sur l'appareil seulement (aucun appel au serveur) : rien n'est ralenti ; c'est une invitation,
    pas une forteresse. Rien sans la communauté installée (sinon on ne pourrait pas créer de compte)."""
    if not actif():
        return ""
    return CSS_VERROU + (JS_VERROU.replace("__R__", json.dumps(prefixe)).replace("__P__", json.dumps(premier))
                         .replace("__N__", json.dumps(str(max(1, n_chapitres - 1)))))


def balises(prefixe: str = "") -> str:
    """À mettre dans les pages qui utilisent le compte : adresse du serveur + script (chargé en différé)."""
    if not actif():
        return ""
    return (CSS + f"<script>window.RBC_API={json.dumps(api())};document.documentElement.dataset.racine={json.dumps(prefixe)};</script>"
            f"<script src='{prefixe}communaute.js' defer></script><script src='{prefixe}alertes.js' defer></script>")


CSS_CARTE = """<style>
.cpt-hello{display:flex;gap:16px;align-items:center}.cpt-hello h2{margin:0 0 4px}.cpt-hello p{margin:0}
.cpt-av{flex:0 0 auto;width:56px;height:56px;border-radius:50%;display:grid;place-items:center;font-size:26px;font-weight:700;color:#fff;background:linear-gradient(135deg,var(--accent,#5b8cff),#3ddc84)}
.cpt-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:6px 0 4px}
.cpt-st{display:flex;flex-direction:column;gap:4px;padding:14px;border:1px solid var(--line);border-radius:14px;color:var(--ink);text-decoration:none;background:var(--bg)}
.cpt-st:hover,.cpt-st:focus-visible{border-color:var(--accent,#5b8cff)}.cpt-st b{font-size:26px;line-height:1.1}.cpt-st span{font-size:13.5px;color:var(--muted)}
.cpt-barre{display:block;height:6px;border-radius:3px;background:var(--line);overflow:hidden;margin-top:4px}.cpt-barre i{display:block;height:100%;width:0;background:#3ddc84;border-radius:3px;transition:width .6s}
.cpt-der{font-size:14px;margin:10px 0 0}.cpt-alerte{color:#e0a100;font-weight:600}
.cpt-mdp{display:flex;gap:6px;align-items:stretch}.cpt-mdp input{flex:1;min-width:0}
.cpt-oeil{flex:0 0 auto;padding:0 12px;border:1px solid var(--line);border-radius:10px;background:transparent;color:var(--ink);font:inherit;font-size:14px;cursor:pointer}
.btn:disabled{opacity:.6;cursor:wait}
.cpt-form [hidden],.cpt-carte [hidden]{display:none!important}   /* version 170 : les champs cachés restaient visibles (display:flex) */
@media (prefers-reduced-motion:reduce){.cpt-barre i{transition:none}}
.cpt-carte{max-width:440px;margin:10px auto 26px;background:var(--surface);border:1px solid var(--line);border-radius:22px;padding:26px 24px 20px;box-shadow:0 18px 50px rgba(0,0,0,.22)}
.cpt-tete{text-align:center;margin-bottom:16px}.cpt-tete img{border-radius:14px}.cpt-tete h2{margin:10px 0 6px;font-size:25px}
.cpt-tete p{margin:0;color:var(--muted);font-size:15px;line-height:1.5}
.cpt-g{display:flex;flex-direction:column;align-items:center}#g-bouton{width:100%;display:flex;justify-content:center;min-height:44px}
.cpt-ou{display:flex;align-items:center;gap:12px;color:var(--muted);font-size:13px;margin:16px 0 4px}.cpt-ou:before,.cpt-ou:after{content:'';flex:1;height:1px;background:var(--line)}
.cpt-carte .cpt-onglets{justify-content:center;background:color-mix(in srgb,var(--ink) 6%,transparent);border-radius:999px;padding:4px;gap:2px;flex-wrap:nowrap}
.cpt-carte .cpt-onglets button{border:0;padding:8px 10px;font-size:14px;flex:1;white-space:nowrap}
.cpt-carte .cpt-form{max-width:none}.cpt-carte .cpt-form .btn{width:100%;justify-content:center;padding:12px;border-radius:999px;font-size:16px}
.cpt-note{font-size:13px;text-align:center;margin:14px 0 0}
@media (max-width:480px){.cpt-carte{padding:22px 14px 16px;border-radius:18px}.cpt-carte .cpt-onglets{flex-wrap:wrap;border-radius:16px}
.cpt-carte .cpt-onglets button{font-size:13.5px;padding:8px 8px;flex:1 1 40%}}
</style>"""


def _n_chapitres() -> int:
    """Nombre de chapitres de l'Académie (version 170, pour le tableau de bord du compte)."""
    try:
        from bourse_bot import formation
        return len(formation.CHAPITRES) or 47
    except Exception:
        return 47


def _page_compte(base, csp_):
    cles = json.dumps(mon_espace.CLES)
    corps = (CSS + CSS_CARTE + "<h1 class='sr'>Mon compte Radar Bourse</h1>"
             "<div id='cpt-dehors' class='cpt-carte'><div class='cpt-tete'><img src='icone-192.png' width='56' height='56' alt=''>"
             "<h2>Bienvenue sur Radar Bourse</h2><p>Connecte-toi ou crée ton compte gratuit pour suivre toute l'Académie "
             "et garder ta progression sur tous tes appareils.</p></div>"
             + (f"<div id='cpt-google' class='cpt-g'><div id='g-bouton'></div>"
                "<div id='g-pseudo' hidden style='margin-top:12px'><label class='cpt-form' style='display:grid;gap:8px'><span>Choisis ton pseudo (il sera visible par les autres membres)</span>"
                "<input id='g-p' maxlength='20' autocomplete='nickname'></label><label style='display:flex;gap:8px;align-items:flex-start;margin:8px 0'><input type='checkbox' id='g-regles' style='margin-top:3px'> "
                "<span>J'accepte les <a href='regles-communaute.html' target='_blank'>règles de la communauté</a>.</span></label>"
                "<button class='btn' type='button' id='g-ok'>Terminer l'inscription</button></div><p class='cpt-msg' id='g-msg' role='status'></p>"
                "<p class='muted' style='font-size:13px;margin:8px 0 0'>Google confirme seulement que c'est toi : le site ne garde ni ton e-mail ni ton nom.</p></div>"
                "<div class='cpt-ou'>ou avec un pseudo</div>"
                f"<script src='https://accounts.google.com/gsi/client' async defer></script>" if google_id() else "")
             + "<div class='cpt-onglets' role='tablist'>"
             "<button type='button' role='tab' data-o='creer' aria-selected='true'>Créer un compte</button>"
             "<button type='button' role='tab' data-o='entrer' aria-selected='false'>Se connecter</button>"
             "<button type='button' role='tab' data-o='secours' aria-selected='false'>Mot de passe oublié</button></div>"
             "<form class='cpt-form' id='cpt-f' autocomplete='on'>"
             "<label><span id='cpt-pseudo-lib'>Pseudo (visible par les autres membres)</span> <input name='pseudo' id='cpt-pseudo' autocomplete='username' required maxlength='254'></label>"
             "<label id='cpt-l-email'>E-mail (facultatif : pour te connecter avec, il n'est jamais affiché) <input type='email' id='cpt-email' autocomplete='email' maxlength='254'></label>"
             "<label id='cpt-l-code' hidden>Code de secours <input name='code' id='cpt-code' autocomplete='off' placeholder='XXXX-XXXX-XXXX-XXXX-XXXX'></label>"
             "<label id='cpt-l-mdp'><span id='cpt-mdp-lib'>Mot de passe (8 caractères au moins)</span> <span class='cpt-mdp'><input type='password' name='mdp' id='cpt-mdp' autocomplete='new-password' required minlength='8'>"
             "<button type='button' class='cpt-oeil' id='cpt-oeil' aria-label='Afficher le mot de passe' aria-pressed='false'>Afficher</button></span></label>"
             "<label id='cpt-l-regles' style='flex-direction:row;align-items:flex-start;gap:8px'><input type='checkbox' id='cpt-regles' style='width:auto;margin-top:3px'> "
             "<span>J'accepte les <a href='regles-communaute.html' target='_blank'>règles de la communauté</a> (respect, pas de lien, pas d'arnaque).</span></label>"
             "<button type='submit' class='btn' id='cpt-go'>Créer mon compte</button><p class='cpt-msg' id='cpt-msg' role='status'></p></form>"
             "<p class='muted cpt-note'>Gratuit, l'e-mail est facultatif et jamais affiché. Ton mot de passe n'est jamais enregistré tel quel "
             "(seulement une empreinte impossible à inverser) : choisis-en un que tu n'utilises nulle part ailleurs.</p>"
             "<p class='muted cpt-note'>Tu préfères sans compte ? <a href='mon-espace.html'>Mon espace</a> sauvegarde aussi ta progression dans un fichier "
             "ou un code de transfert, sans rien envoyer sur Internet.</p></div>"
             "<div id='cpt-secours-box' hidden class='carte'><h2>⚠️ Garde ce code de secours</h2><p>C'est le seul moyen de changer ton mot de passe si tu "
             "l'oublies (le site ne connaît pas ton e-mail). Note-le ou fais une capture d'écran. Il ne sera plus jamais affiché.</p>"
             "<p class='cpt-code' id='cpt-secours'></p><button type='button' class='btn' id='cpt-secours-ok'>Je l'ai noté</button></div>"
             "<div id='cpt-dedans' hidden><div class='carte cpt-hello'><span class='cpt-av' id='cpt-av' aria-hidden='true'></span><div><h2>Bonjour <span id='cpt-nom'></span> 👋</h2>"
             "<p>Tu peux commenter sur les fiches et dans les <a href='discussions.html'>discussions</a>.</p></div></div>"
             # version 170 : tableau de bord du membre (lu sur cet appareil, rien n'est envoyé)
             "<div class='carte'><h2>Mon tableau de bord</h2><div class='cpt-stats'>"
             "<a class='cpt-st' href='formation.html'><b id='tb-aca'>0</b><span>chapitres validés sur " + str(_n_chapitres()) + "</span><i class='cpt-barre'><i id='tb-aca-b'></i></i></a>"
             "<a class='cpt-st' href='formation/examen.html'><b id='tb-exa'>–</b><span id='tb-exa-l'>examen final</span></a>"
             "<a class='cpt-st' href='defi-du-jour.html'><b id='tb-defi'>0</b><span>jours de suite au Défi</span></a>"
             "<a class='cpt-st' href='mon-espace.html'><b id='tb-fav'>0</b><span>titres en favoris</span></a></div>"
             "<p class='muted cpt-der' id='cpt-der'></p></div>"
             "<div class='carte'><h2>Ma progression sur tous mes appareils</h2><p>Sauvegarde ce que tu as fait sur cet appareil (Académie, portefeuille, "
             "favoris, défis, réglages), puis récupère-le sur ton téléphone ou ton ordinateur en te connectant.</p>"
             "<p style='display:flex;gap:8px;flex-wrap:wrap'><button type='button' class='btn' id='cpt-sauver'>Sauvegarder dans mon compte</button>"
             "<button type='button' class='btn ghost' id='cpt-recup'>Récupérer sur cet appareil</button></p><p class='cpt-msg' id='cpt-msg2' role='status'></p></div>"
             "<div class='carte'><h2>Se connecter avec son e-mail</h2><p>Ajoute (ou change) une adresse e-mail pour te connecter avec elle au lieu du pseudo. "
             "Elle n'est jamais affichée ni gardée en clair : le site ne t'écrira jamais.</p><p style='display:flex;gap:8px;flex-wrap:wrap'>"
             "<input type='email' id='cpt-email2' autocomplete='email' placeholder='ton@adresse.fr' style='flex:1 1 220px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit;font-size:16px'>"
             "<button type='button' class='btn ghost' id='cpt-email-ok'>Enregistrer</button></p><p class='cpt-msg' id='cpt-msg3' role='status'></p></div>"
             "<div class='carte'><h2>Mon compte</h2><p style='display:flex;gap:8px;flex-wrap:wrap'><button type='button' class='btn ghost' id='cpt-sortir'>Se déconnecter</button>"
             "<button type='button' class='btn ghost' id='cpt-suppr' style='border-color:var(--down)'>Supprimer mon compte</button></p>"
             "<p class='muted' style='font-size:14px'>La suppression efface ton compte, ta sauvegarde et tous tes commentaires, définitivement.</p></div></div>"
             "<script>(function(){const go=()=>{if(!window.RBC){document.getElementById('cpt-msg').textContent='Le compte est indisponible pour le moment.';return}"
             "const $=i=>document.getElementById(i),CLES=" + cles + ";let o='creer';"
             "const retour=new URLSearchParams(location.search).get('retour');"
             "const Q=new URLSearchParams(location.search);const lire=(k,d)=>{try{return JSON.parse(localStorage.getItem(k)||'null')??d}catch(e){return d}};"
             "const bord=()=>{const A=lire('radar-academie',{})||{},N="+str(_n_chapitres())+";const f=Object.keys(A).filter(k=>A[k]&&A[k].fait).length;"
             "$('tb-aca').textContent=Math.min(f,N);$('tb-aca-b').style.width=Math.min(100,Math.round(100*f/N))+'%';"
             "const X=A.examen||{};if(X.v===2&&X.essais){$('tb-exa').textContent=X.meilleur+'/'+(X.sur||30);$('tb-exa-l').textContent=X.reussi?'examen réussi 🎓':'meilleure note à l’examen'}"
             "else{$('tb-exa').textContent=f>=Math.ceil(N*.8)?'Prêt':'🔒';$('tb-exa-l').textContent=f>=Math.ceil(N*.8)?'examen final ouvert':'examen à 80 % des chapitres'}"
             "const S=(lire('radar-dossier',{})||{}).jours||{};let n=0;const j=d=>{const x=new Date();x.setUTCDate(x.getUTCDate()-d);return x.toISOString().slice(0,10)};"
             "let i=(S[j(0)]&&S[j(0)].fini)?0:1;while(S[j(i)]&&S[j(i)].fini){n++;i++}$('tb-defi').textContent=n+(n>=3?' 🔥':'');"
             "const fav=lire('radar-bourse-favoris',[]);$('tb-fav').textContent=Array.isArray(fav)?fav.length:0;"
             "const t=+(localStorage.getItem('rb-cpt-sauve')||0),der=$('cpt-der');if(!t){der.textContent='Pas encore de sauvegarde dans ton compte : clique sur « Sauvegarder » ci-dessous pour ne rien perdre.';der.className='cpt-der cpt-alerte'}"
             "else{const jj=Math.floor((Date.now()-t)/864e5);der.textContent='Dernière sauvegarde dans ton compte : '+(jj<1?'aujourd’hui':jj===1?'hier':'il y a '+jj+' jours')+'.';der.className='muted cpt-der'+(jj>7?' cpt-alerte':'')}};"
             "const etat=()=>{const c=RBC.connecte();$('cpt-dehors').hidden=c;$('cpt-dedans').hidden=!c;if(c){const p=RBC.pseudo()||'';$('cpt-nom').textContent=p;$('cpt-av').textContent=(p[0]||'?').toUpperCase();bord()}};"
             "$('cpt-oeil').onclick=e=>{const m=$('cpt-mdp'),v=m.type==='password';m.type=v?'text':'password';e.target.textContent=v?'Masquer':'Afficher';e.target.setAttribute('aria-pressed',v);e.target.setAttribute('aria-label',v?'Masquer le mot de passe':'Afficher le mot de passe')};"
             "const occupe=async(b,fn)=>{if(b.disabled)return;b.disabled=true;try{await fn()}catch(x){}finally{b.disabled=false}};"
             "document.querySelectorAll('[data-o]').forEach(b=>b.onclick=()=>{o=b.dataset.o;document.querySelectorAll('[data-o]').forEach(x=>x.setAttribute('aria-selected',x===b));"
             "$('cpt-l-code').hidden=o!=='secours';$('cpt-l-regles').hidden=o!=='creer';$('cpt-l-email').hidden=o!=='creer';"
             "$('cpt-pseudo-lib').textContent=o==='creer'?'Pseudo (visible par les autres membres)':'Pseudo ou e-mail';$('cpt-mdp-lib').textContent=o==='entrer'?'Mot de passe':o==='secours'?'Nouveau mot de passe (8 caractères au moins)':'Mot de passe (8 caractères au moins)';"
             "$('cpt-mdp').autocomplete=o==='entrer'?'current-password':'new-password';$('cpt-go').textContent=o==='entrer'?'Se connecter':o==='secours'?'Changer mon mot de passe':'Créer mon compte';$('cpt-msg').textContent=''});"
             "$('cpt-f').onsubmit=async e=>{e.preventDefault();const bt=$('cpt-go');if(bt.disabled)return;bt.disabled=true;setTimeout(()=>bt.disabled=false,2500);const m=$('cpt-msg');const pseudo=$('cpt-pseudo').value.trim(),mdp=$('cpt-mdp').value;m.className='cpt-msg';m.textContent='…';"
             "let r;if(o==='creer'){if(!/^[A-Za-z0-9_-]{3,20}$/.test(pseudo)){m.textContent='Pseudo : 3 à 20 caractères, lettres, chiffres, - et _ seulement.';return}"
             "if(!$('cpt-regles').checked){m.textContent='Coche la case des règles de la communauté.';return}r=await RBC.appel('POST','/inscription',{pseudo,mdp,regles:true,email:$('cpt-email').value.trim()})}"
             "else if(o==='entrer')r=await RBC.appel('POST','/connexion',{pseudo,mdp});else r=await RBC.appel('POST','/secours',{pseudo,code:$('cpt-code').value,mdp});"
             "if(!r.ok){m.className='cpt-msg cpt-ko';m.textContent=r.erreur||'Erreur';return}RBC.entrer(r);try{goatcounter.count({path:'compte/'+o,event:true})}catch(e){}"
             "if(r.secours){$('cpt-secours').textContent=r.secours;$('cpt-secours-box').hidden=false;$('cpt-dehors').hidden=true}else{etat();if(retour&&retour[0]==='/'&&!/^.[\\\\/]/.test(retour))location.href=retour}};"
             "$('cpt-secours-ok').onclick=()=>{$('cpt-secours-box').hidden=true;etat();if(retour&&retour[0]==='/'&&!/^.[\\\\/]/.test(retour))location.href=retour};"
             "$('cpt-sortir').onclick=()=>{RBC.sortir();etat()};"
             "$('cpt-email-ok').onclick=async()=>{const r=await RBC.appel('POST','/email',{email:$('cpt-email2').value.trim()});$('cpt-msg3').textContent=r.ok?'Enregistré ✓ : tu peux maintenant te connecter avec cette adresse.':(r.erreur||'Erreur')};"
             "$('cpt-suppr').onclick=async e=>{const b=e.target;if(!b.dataset.ok){b.dataset.ok=1;b.textContent='Confirmer : tout supprimer définitivement';return}"
             "const r=await RBC.appel('DELETE','/compte',{});if(r.ok){RBC.sortir();etat();$('cpt-msg').textContent='Compte supprimé.'}else b.textContent=r.erreur||'Erreur'};"
             "$('cpt-sauver').onclick=e=>occupe(e.currentTarget,async()=>{const d={};CLES.forEach(k=>{try{const v=localStorage.getItem(k);if(v!=null)d[k]=v}catch(e){}});"
             "$('cpt-msg2').textContent='Sauvegarde…';const r=await RBC.appel('POST','/donnees',{donnees:d});"
             "if(r.ok){try{localStorage.setItem('rb-cpt-sauve',Date.now())}catch(x){}bord()}"
             "$('cpt-msg2').textContent=r.ok?'Sauvegardé ✓ ('+Object.keys(d).length+' éléments)':(r.erreur||'La sauvegarde n’a pas marché : vérifie ta connexion et réessaie.')});"
             "$('cpt-recup').onclick=e=>occupe(e.currentTarget,async()=>{$('cpt-msg2').textContent='Récupération…';const r=await RBC.appel('GET','/donnees');if(!r.ok){$('cpt-msg2').textContent=r.erreur||'La récupération n’a pas marché : vérifie ta connexion et réessaie.';return}"
             "const d=r.donnees||{};let n=0;Object.entries(d).forEach(([k,v])=>{if(CLES.includes(k)&&typeof v==='string'){try{localStorage.setItem(k,v);n++}catch(e){}}});"
             "bord();$('cpt-msg2').textContent=n?n+' éléments récupérés ✓ : ton tableau de bord est à jour, recharge les autres pages pour les voir.':'Rien à récupérer : sauvegarde d’abord depuis ton autre appareil.'});"
             "document.addEventListener('rbc-change',etat);etat();"
             "const oq=Q.get('o');if(oq){const b=document.querySelector('[data-o='+JSON.stringify(oq)+']');if(b)b.click()}"
             "const GID=" + json.dumps(google_id()) + ";let cred='';"
             "const gEnvoyer=async(extra)=>{const r=await RBC.appel('POST','/google',Object.assign({credential:cred},extra||{}));"
             "if(r.nouveau){$('g-pseudo').hidden=false;$('g-msg').textContent=r.erreur;$('g-p').focus();return}"
             "if(!r.ok){$('g-msg').className='cpt-msg cpt-ko';$('g-msg').textContent=r.erreur||'Erreur';return}"
             "RBC.entrer(r);try{goatcounter.count({path:'compte/google',event:true})}catch(e){}etat();if(retour&&retour[0]==='/'&&!/^.[\\\\/]/.test(retour))location.href=retour};"
             "if(GID&&$('g-bouton')){const init=()=>{if(!window.google||!google.accounts){return setTimeout(init,300)}"
             "google.accounts.id.initialize({client_id:GID,callback:x=>{cred=x.credential;gEnvoyer()},ux_mode:'popup',use_fedcm_for_prompt:true});"
             "google.accounts.id.renderButton($('g-bouton'),{theme:'outline',size:'large',text:'continue_with',locale:'fr',shape:'pill',width:Math.min(360,$('g-bouton').clientWidth||320)});"
             "if(Q.get('google')==='1'&&!RBC.connecte()){try{google.accounts.id.prompt()}catch(e){}}};init();"
             "$('g-ok').onclick=()=>{if(!$('g-regles').checked){$('g-msg').textContent='Coche la case des règles.';return}gEnvoyer({pseudo:$('g-p').value.trim(),regles:true})}}"
             "};"
             "document.readyState==='loading'?document.addEventListener('DOMContentLoaded',()=>setTimeout(go,0)):setTimeout(go,0)})();</script>")
    return "compte.html", seo._page(base, f"Mon compte : commenter et garder sa progression | {seo.NOM}",
                                    "Crée ton compte Radar Bourse gratuit, sans e-mail : commente, discute avec les autres membres et retrouve ta "
                                    "progression sur tous tes appareils.", "compte.html", balises("") + corps, csp=csp_google(csp(csp_)))


def _page_regles(base, csp_):
    corps = ("<h1>Les règles de la communauté</h1>"
             "<p>Radar Bourse est un endroit pour apprendre et échanger sur la Bourse et la crypto, entre débutants comme entre passionnés. "
             "Pour que ça reste agréable et sûr pour tout le monde :</p><ol>"
             "<li><b>Respect</b> : pas d'insulte, de moquerie, de harcèlement, de propos racistes, sexistes ou haineux.</li>"
             "<li><b>Pas de lien ni d'adresse</b> (sites, Telegram, comptes, e-mails) : c'est le premier outil des arnaques. Ils sont bloqués automatiquement.</li>"
             "<li><b>Pas d'arnaque ni de promesse</b> : « gain garanti », « je double ton argent », groupes de signaux payants, demandes d'argent ou de "
             "codes : supprimés, compte suspendu.</li>"
             "<li><b>Pas de conseil présenté comme sûr</b> : partage ton avis, mais personne ne sait ce que fera la Bourse. Un avis de membre n'est pas "
             "un conseil en investissement, et n'engage pas Radar Bourse.</li>"
             "<li><b>Pas de données personnelles</b> : ne publie ni ton adresse, ni ton téléphone, ni ceux des autres.</li></ol>"
             "<h2>Modération</h2><p>Chaque membre peut <b>signaler</b> un commentaire : après 3 signalements il est caché en attendant d'être relu. "
             "Les commentaires qui ne respectent pas les règles sont supprimés, et les comptes qui insistent sont suspendus. "
             "Tu peux supprimer tes propres commentaires à tout moment.</p>"
             "<h2>Ce qui est enregistré</h2><ul><li>Si tu donnes ton <b>e-mail</b> pour te connecter : seulement une empreinte non réversible "
             "(on ne peut ni le lire ni t'écrire).</li><li>Ton <b>pseudo</b> et une <b>empreinte</b> de ton mot de passe et de ton code de secours (impossible à "
             "inverser : personne ne peut lire ton mot de passe, pas même nous). Si tu passes par <b>« Continuer avec Google »</b>, Google confirme "
             "seulement que c'est toi : on ne garde ni ton e-mail ni ton nom, juste une empreinte non réversible de ton identifiant Google.</li><li>Tes <b>commentaires</b> (publics) et, si tu l'utilises, la "
             "<b>sauvegarde de ta progression</b>.</li><li><b>Aucune adresse e-mail</b>, aucun nom, aucune publicité ciblée, aucun traçage. Contre les abus, "
             "une empreinte de ton adresse IP (non réversible) est gardée 24 heures au plus.</li></ul>"
             "<p>Les données sont hébergées par Cloudflare. Tu peux <b>tout supprimer</b> toi-même depuis <a href='compte.html'>Mon compte</a> "
             "(compte, sauvegarde et commentaires). Une question ou un signalement urgent : <a href='contact.html'>contact</a>.</p>")
    return "regles-communaute.html", seo._page(base, f"Règles de la communauté et données enregistrées | {seo.NOM}",
                                               "Les règles des commentaires et discussions de Radar Bourse : respect, pas de lien, pas d'arnaque. "
                                               "Ce qui est enregistré (pas d'e-mail) et comment tout supprimer.", "regles-communaute.html", corps, csp=csp_)


def _page_discussions(base, csp_):
    onglets = "".join(f"<a href='#s-{k}'>{_e(t)}</a>" for k, t, _ in SALONS)
    salons = "".join(f"<div id='s-{k}'><p class='muted' style='margin:18px 0 -14px'>{_e(d)}</p>{section('salon/' + k, t)}</div>" for k, t, d in SALONS)
    corps = (CSS + "<h1>Les discussions de la communauté</h1>"
             "<p>Pose tes questions, partage tes analyses, discute des marchés avec les autres membres. Compte gratuit, sans e-mail. "
             "Chaque fiche d'action ou de crypto a aussi ses propres commentaires.</p>"
             "<p id='rbc-membres' class='muted' style='font-size:15px'></p>"
             "<div id='rbc-top' hidden><h2>Le sondage des membres ce mois-ci</h2><p class='muted'>Les titres les plus votés : dans un mois, plus haut ou plus bas ? "
             "Vote depuis chaque fiche.</p><ol id='rbc-top-l'></ol></div>"
             f"<p class='pm-onglets' style='display:flex;gap:8px;flex-wrap:wrap'>{onglets}</p>{salons}"
             "<script>(function(){const go=async()=>{if(!window.RBC)return;const r=await RBC.appel('GET','/stats');if(r.ok&&r.membres>0)"
             "document.getElementById('rbc-membres').textContent='👥 '+r.membres.toLocaleString('fr-FR')+' membre'+(r.membres>1?'s':'')+' dans la communauté';"
             "const t=await RBC.appel('GET','/votes/top');if(t.ok&&t.titres&&t.titres.length){const e=s=>String(s).replace(/[&<>\"']/g,'');"
             "document.getElementById('rbc-top-l').innerHTML=t.titres.slice(0,10).map(([p,h,b])=>{const n=h+b,ph=Math.round(100*h/n);"
             "return `<li><a href='${e(p)}.html'>${e(p.split('/').pop().toUpperCase())}</a> : ${ph} % hausse <span class='muted'>(${n} vote${n>1?'s':''})</span></li>`}).join('');"
             "document.getElementById('rbc-top').hidden=false}};"
             "document.readyState==='loading'?document.addEventListener('DOMContentLoaded',()=>setTimeout(go,0)):setTimeout(go,0)})();</script>")
    return "discussions.html", seo._page(base, f"Discussions bourse et crypto entre membres | {seo.NOM}",
                                         "Forum de discussion gratuit sur la Bourse et la crypto : questions de débutants, actions, ETF, bitcoin. "
                                         "Compte sans e-mail, modération et règles claires.", "discussions.html", balises("") + corps, csp=csp(csp_),
                                         mots="forum bourse, forum crypto, discussion bourse débutant, forum bitcoin français, questions bourse débutant")


def _page_moderation(base, csp_):
    corps = ("<h1>Modération</h1><p class='muted'>Page réservée à la modération (non indexée). Colle ta clé de modération : elle est gardée seulement "
             "dans ce navigateur.</p><p style='display:flex;gap:8px;flex-wrap:wrap'><input id='md-cle' type='password' autocomplete='off' placeholder='Clé de modération' "
             "style='flex:1 1 260px;padding:10px;border-radius:9px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit'>"
             "<button class='btn' id='md-ok' type='button'>Ouvrir</button><button class='btn ghost' id='md-oubli' type='button'>Oublier la clé</button></p>"
             "<p id='md-msg' role='status'></p><div id='md-stats'></div><h2>Signalés</h2><div id='md-sig'></div><h2>Derniers commentaires</h2><div id='md-rec'></div>"
             "<script>(function(){const go=()=>{if(!window.RBC)return;const $=i=>document.getElementById(i),esc=s=>String(s??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));"
             "let cle='';try{cle=localStorage.getItem('rb-modo')||''}catch(e){}"
             "const ligne=(x,sig)=>`<div class='carte' data-p='${esc(x[0])}' data-i='${esc(x[1])}' data-u='${esc(x[2])}'><b>${esc(x[2])}</b> · <a href='${x[0].startsWith('salon/')?'discussions.html':esc(x[0])+'.html'}'>${esc(x[0])}</a> · ${new Date(x[4]).toLocaleString('fr-FR')}<p>${esc(x[3])}</p>`"
             "+`<button class='btn ghost' data-a='suppr'>Supprimer</button> ${sig?\"<button class='btn ghost' data-a='retablir'>Rétablir (pas de problème)</button> \":''}<button class='btn ghost' data-a='bannir'>Suspendre ${esc(x[2])}</button></div>`;"
             "async function charger(){if(!cle)return;const r=await RBC.appel('GET','/admin/apercu',null,cle);if(!r.ok){$('md-msg').textContent=r.erreur||'Erreur';return}"
             "$('md-msg').textContent='Connecté à la modération ✓';"
             "const I=r.inscrits||[],sem=I.filter(x=>Date.now()-x[1]<7*864e5).length,jr=I.filter(x=>Date.now()-x[1]<864e5).length;"
             "$('md-stats').innerHTML=`<div class='carte' style='display:flex;gap:24px;flex-wrap:wrap'><div><b style='font-size:30px'>${r.membres??'–'}</b><br><span class='muted'>comptes en tout</span></div>`"
             "+`<div><b style='font-size:30px'>${jr}</b><br><span class='muted'>inscrits en 24 h</span></div><div><b style='font-size:30px'>${sem}</b><br><span class='muted'>inscrits en 7 jours</span></div>`"
             "+`<div><b style='font-size:30px'>${I.filter(x=>x[2]).length}</b><br><span class='muted'>via Google (parmi les 100 derniers)</span></div></div>`"
             "+(I.length?`<details class='carte'><summary><b>Derniers inscrits</b></summary><ol>${I.slice(0,30).map(x=>`<li>${esc(x[0])} <span class='muted'>· ${new Date(x[1]).toLocaleString('fr-FR')}${x[2]?' · Google':''}</span></li>`).join('')}</ol></details>`:'');"
             "$('md-sig').innerHTML=r.signales.map(x=>ligne(x,1)).join('')||'<p class=muted>Rien à traiter.</p>';"
             "$('md-rec').innerHTML=r.recents.map(x=>ligne(x,0)).join('')||'<p class=muted>Aucun commentaire.</p>';"
             "document.querySelectorAll('[data-a]').forEach(b=>b.onclick=async()=>{const d=b.closest('[data-i]'),page=d.dataset.p,id=d.dataset.i,a=b.dataset.a;let r;"
             "if(a==='suppr'){r=await RBC.appel('DELETE','/commentaires',{page,id},cle);await RBC.appel('POST','/admin/classer',{id},cle)}"
             "else if(a==='retablir')r=await RBC.appel('POST','/admin/retablir',{page,id},cle);else r=await RBC.appel('POST','/admin/bannir',{pseudo:d.dataset.u},cle);"
             "b.textContent=r.ok?'Fait ✓':(r.erreur||'Erreur');b.disabled=true})}"
             "$('md-ok').onclick=()=>{cle=$('md-cle').value.trim();try{localStorage.setItem('rb-modo',cle)}catch(e){}charger()};"
             "$('md-oubli').onclick=()=>{cle='';try{localStorage.removeItem('rb-modo')}catch(e){}$('md-msg').textContent='Clé oubliée.'};charger()};"
             "document.readyState==='loading'?document.addEventListener('DOMContentLoaded',()=>setTimeout(go,0)):setTimeout(go,0)})();</script>")
    page = seo._page(base, f"Modération | {seo.NOM}", "Page de modération.", "moderation.html", balises("") + corps, csp=csp(csp_))
    return "moderation.html", re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, nofollow">', page, 1)


def generer(base: str, dossier: str, csp_: str) -> list:
    if not actif():
        return []
    with open(os.path.join(dossier, "communaute.js"), "w", encoding="utf-8") as f:
        f.write(JS)
    with open(os.path.join(dossier, "alertes.js"), "w", encoding="utf-8") as f:   # version 128
        f.write(JS_ALERTES)
    urls = []
    for fn, indexer in ((_page_compte, True), (_page_regles, True), (_page_discussions, True), (_page_moderation, False)):
        chemin, page = fn(base, csp_)
        with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
            f.write(page)
        if indexer:
            urls.append((chemin, "weekly", "0.5"))
    return urls


# ============================================================ version 128 : notifications (alertes sur téléphone / ordinateur)
def bloc_alerte(ticker: str, nom: str, prix: float | None = None, devise: str = "") -> str:
    """Sur une fiche : « Être prévenu si <nom> bouge fort », et (version 132) une alerte de prix. Rien sans communauté."""
    if not actif():
        return ""
    import html as _h
    fmt = (lambda v: f"{v:,.6f}".rstrip("0").rstrip(".") if v < 1 else f"{v:,.2f}")
    seuil = ""
    if isinstance(prix, (int, float)) and prix > 0:
        pas = "any"
        seuil = ("<form class='rb-seuil' data-ticker='" + _h.escape(ticker) + "' data-nom='" + _h.escape(nom) + "' hidden>"
                 f"<p style='margin:.6em 0 .3em'><b>Alerte de prix</b> <span class='muted'>(cours actuel : {_h.escape(fmt(prix).replace(',', ' ').replace('.', ','))}{(' ' + _h.escape(devise)) if devise else ''})</span></p>"
                 "<p style='display:flex;gap:8px;flex-wrap:wrap;align-items:end;margin:0'>"
                 f"<label>Sous <input type='number' inputmode='decimal' step='{pas}' min='0' name='b' style='width:8em'></label>"
                 f"<label>Au-dessus de <input type='number' inputmode='decimal' step='{pas}' min='0' name='h' style='width:8em'></label>"
                 "<button class='btn ghost' type='submit'>Enregistrer</button></p></form>")
    return ("<aside class='carte rb-alerte-c' aria-labelledby='h-alerte'><h2 id='h-alerte' style='margin-top:0'>🔔 Être prévenu</h2>"
            f"<p>Une notification sur ton téléphone ou ton ordinateur si <b>{_h.escape(nom)}</b> bouge de plus de 4 % dans la journée "
            "(8 % pour une crypto), et le point de la semaine. Gratuit, sans compte ni e-mail, désactivable en un clic.</p>"
            f"<p><button class='btn' type='button' data-rb-alerte='{_h.escape(ticker)}' data-nom='{_h.escape(nom)}' hidden>M'alerter pour {_h.escape(nom)}</button></p>"
            "<p class='muted rb-alerte-msg' aria-live='polite'></p>"
            + seuil +
            "<p style='margin:.6em 0 0'><button class='btn ghost' type='button' data-rb-installer hidden>📲 Installer Radar Bourse sur cet appareil</button></p></aside>")


def carte_alertes() -> str:
    """Dans « Mon espace » : activer / couper les notifications."""
    if not actif():
        return ""
    return ("<section class='carte' id='rb-alertes'><h2 style='margin-top:0'>🔔 Mes alertes</h2>"
            "<p>Reçois une notification quand une de tes <b>actions favorites</b> bouge de plus de 4 % dans la journée (8 % pour une crypto), "
            "et chaque semaine quand le point de la semaine sort. Gratuit, sans compte ni e-mail.</p>"
            "<p id='rb-alertes-t' class='muted' aria-live='polite'></p>"
            "<ul id='rb-seuils-l' class='liste' hidden></ul>"
            "<p class='me-actions'><button class='btn' type='button' id='rb-alertes-b' hidden>Activer les alertes</button> "
            "<button class='btn ghost' type='button' data-rb-installer hidden>📲 Installer Radar Bourse sur cet appareil</button></p></section>")


JS_ALERTES = r"""/* Radar Bourse : alertes (notifications Web Push). Version 128. */
(function(){
const API=window.RBC_API; if(!API) return;
const R=document.documentElement.dataset.racine||'', CLE_FAV='radar-bourse-favoris', CLE='rb-push';
const ios=/iPhone|iPad|iPod/.test(navigator.userAgent), app=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
const gere='serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window&&isSecureContext;
const lire=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(k)||'null');return v==null?d:v}catch(e){return d}};
const fav=()=>{const f=lire(CLE_FAV,[]);return Array.isArray(f)?f:[]};
const ecrire=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const portee=()=>new URL(R||'./',location.href).href;
const b64=s=>{s=s.replace(/-/g,'+').replace(/_/g,'/');while(s.length%4)s+='=';return Uint8Array.from(atob(s),c=>c.charCodeAt(0))};
const actif=()=>!!lire(CLE,null)&&gere&&Notification.permission==='granted';
/* Version 129 : « Installer l'appli » (Chrome, Edge, Android) : une icône sur l'écran d'accueil = des visites qui reviennent */
let invite=null;
window.addEventListener('beforeinstallprompt',ev=>{ev.preventDefault();invite=ev;document.querySelectorAll('[data-rb-installer]').forEach(b=>b.hidden=false);});
window.addEventListener('appinstalled',()=>{invite=null;document.querySelectorAll('[data-rb-installer]').forEach(b=>b.hidden=true);});
const CLE_S='rb-seuils',seuils=()=>{const s=lire(CLE_S,{});return s&&typeof s==='object'?s:{}};
const empreinte=()=>fav().join(',')+'|'+JSON.stringify(seuils());
async function envoyer(sub){const j=sub.toJSON();
  const r=await fetch(API+'/push/abonner',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({abo:{endpoint:j.endpoint,keys:j.keys},suivis:fav(),seuils:seuils()})});
  const d=await r.json().catch(()=>({}));if(!d.ok)throw new Error(d.erreur||'Serveur indisponible.');ecrire(CLE,{e:j.endpoint,h:empreinte()});}
/* version 132 : une alerte de prix qui a sonné est effacée par le serveur ; on relit l'état avant de renvoyer quoi que ce soit */
async function relire(){const s=lire(CLE,null);if(!s||!s.e)return;
  try{const d=await (await fetch(API+'/push/etat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:s.e})})).json();
    if(d.ok&&d.abonne){ecrire(CLE_S,d.seuils||{});ecrire(CLE,{e:s.e,h:empreinte()});}else if(d.ok&&!d.abonne)ecrire(CLE,null);}catch(e){}}
async function activer(){
  if(!gere)throw new Error(ios&&!app?"Sur iPhone : ajoute d'abord Radar Bourse à l'écran d'accueil (bouton Partager, puis « Sur l'écran d'accueil »), ouvre-le depuis l'icône, puis reviens ici.":"Ton navigateur ne gère pas les notifications.");
  const p=await Notification.requestPermission();
  if(p!=='granted')throw new Error("Notifications refusées. Tu peux les autoriser dans les réglages du navigateur (icône à gauche de l'adresse).");
  const reg=await navigator.serviceWorker.register(new URL(R+'sw.js',location.href).href,{scope:portee()});
  await navigator.serviceWorker.ready;
  const d=await (await fetch(API+'/push/cle')).json();if(!d.ok)throw new Error('Serveur indisponible.');
  let sub=await reg.pushManager.getSubscription();
  if(!sub)sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(d.cle)});
  await envoyer(sub);}
async function couper(){
  const reg=gere?await navigator.serviceWorker.getRegistration(portee()):null,sub=reg?await reg.pushManager.getSubscription():null,e=(sub&&sub.endpoint)||(lire(CLE,{})||{}).e;
  if(sub)await sub.unsubscribe().catch(()=>{});
  if(e)await fetch(API+'/push/desabonner',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:e})}).catch(()=>{});
  ecrire(CLE,null);}
async function synchro(){if(!actif())return;const s=lire(CLE,{});if(s.h===empreinte())return;
  try{const reg=await navigator.serviceWorker.getRegistration(portee()),sub=reg&&await reg.pushManager.getSubscription();if(sub)await envoyer(sub);else ecrire(CLE,null);}catch(e){}}
function majFiche(b){const tk=b.dataset.rbAlerte,nom=b.dataset.nom,on=actif()&&fav().includes(tk);
  b.textContent=on?'✓ Alerte activée pour '+nom+' (couper)':"M'alerter pour "+nom;b.setAttribute('aria-pressed',on?'true':'false');b.hidden=false;}
function majCarte(){const t=document.getElementById('rb-alertes-t'),b=document.getElementById('rb-alertes-b');if(!t||!b)return;b.hidden=false;
  if(actif()){const n=fav().length;t.innerHTML='Alertes <b>activées</b> sur cet appareil · '+(n?n+' action'+(n>1?'s':'')+' suivie'+(n>1?'s':''):"aucune action favorite pour l'instant (ajoute-en avec ★ ou « M'alerter » sur une fiche)")+'.';b.textContent='Couper les alertes';}
  else{t.textContent=gere?'Alertes coupées sur cet appareil.':(ios&&!app?"Sur iPhone : ajoute d'abord Radar Bourse à l'écran d'accueil (Partager → « Sur l'écran d'accueil »), puis ouvre-le depuis l'icône.":"Ton navigateur ne gère pas les notifications.");b.textContent='Activer les alertes';b.hidden=!gere&&!(ios&&!app);}majSeuils();}
function fmt(v){return (+v).toLocaleString('fr-FR',{maximumFractionDigits:+v<1?6:2})}
function majSeuils(){const l=document.getElementById('rb-seuils-l');if(!l)return;const S=seuils(),ks=Object.keys(S);l.hidden=!ks.length||!actif();l.innerHTML='';
  ks.forEach(tk=>{const o=S[tk],li=document.createElement('li');li.textContent=tk+' : '+[o.b!=null?'sous '+fmt(o.b):'',o.h!=null?'au-dessus de '+fmt(o.h):''].filter(Boolean).join(' ou ')+' ';
    const b=document.createElement('button');b.type='button';b.className='btn ghost';b.textContent='Supprimer';b.setAttribute('aria-label','Supprimer l\'alerte de prix '+tk);
    b.addEventListener('click',async()=>{const S2=seuils();delete S2[tk];ecrire(CLE_S,S2);await synchro();majSeuils();});li.appendChild(b);l.appendChild(li);});}
document.addEventListener('DOMContentLoaded',async function(){
  if(actif())await relire();
  synchro();
  document.querySelectorAll('form.rb-seuil').forEach(f=>{f.hidden=false;const tk=f.dataset.ticker,o=seuils()[tk]||{};if(o.b!=null)f.b.value=o.b;if(o.h!=null)f.h.value=o.h;
    const msg=f.closest('.carte')&&f.closest('.carte').querySelector('.rb-alerte-msg');
    f.addEventListener('submit',async ev=>{ev.preventDefault();const b=parseFloat(String(f.b.value).replace(',','.')),h=parseFloat(String(f.h.value).replace(',','.'));
      const S=seuils(),o={};if(b>0)o.b=b;if(h>0)o.h=h;if(o.b!=null||o.h!=null)S[tk]=o;else delete S[tk];ecrire(CLE_S,S);
      const btn=f.querySelector('button');btn.disabled=true;
      try{if(actif())await synchro();else await activer();if(msg)msg.textContent=(o.b!=null||o.h!=null)?'Alerte de prix enregistrée : une notification, une seule fois, quand le cours passe le seuil.':'Alerte de prix supprimée.';}
      catch(e){if(msg)msg.textContent=e.message;}btn.disabled=false;document.querySelectorAll('[data-rb-alerte]').forEach(majFiche);});});
  majSeuils();
  document.querySelectorAll('[data-rb-alerte]').forEach(b=>{majFiche(b);const msg=b.closest('.carte')&&b.closest('.carte').querySelector('.rb-alerte-msg');
    b.addEventListener('click',async()=>{const tk=b.dataset.rbAlerte;b.disabled=true;if(msg)msg.textContent='';
      try{if(actif()&&fav().includes(tk)){ecrire(CLE_FAV,fav().filter(x=>x!==tk));await synchro();if(msg)msg.textContent='Alerte coupée pour '+b.dataset.nom+'.';}
        else{const f=fav();if(!f.includes(tk)){f.push(tk);ecrire(CLE_FAV,f);}if(actif())await synchro();else await activer();if(msg)msg.textContent="C'est noté : tu seras prévenu(e). Tes alertes se gèrent dans « Mon espace ».";}}
      catch(e){if(msg)msg.textContent=e.message;}b.disabled=false;majFiche(b);});});
  document.querySelectorAll('[data-rb-installer]').forEach(b=>{b.hidden=!invite;b.addEventListener('click',async()=>{if(!invite)return;invite.prompt();try{await invite.userChoice}catch(e){}invite=null;b.hidden=true;});});
  const b=document.getElementById('rb-alertes-b');majCarte();
  if(b)b.addEventListener('click',async()=>{b.disabled=true;const t=document.getElementById('rb-alertes-t');
    try{if(actif())await couper();else await activer();}catch(e){majCarte();b.disabled=false;if(t)t.textContent=e.message;return;}b.disabled=false;majCarte();});
});
})();
"""
