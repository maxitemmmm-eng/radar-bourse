// Radar Bourse — serveur « communauté » (version 119) : comptes, commentaires modérés, sauvegarde de « Mon espace ».
// Cloudflare Worker gratuit, mémoire KV « COMMU ». Installé par installer_communaute.py (aucune clé ne passe par le site).
//
// Comptes : pseudo + mot de passe (jamais stocké : empreinte PBKDF2-SHA256, 100 000 tours, sel propre à chaque compte),
// + un code de secours donné une seule fois à l'inscription (pour changer de mot de passe sans e-mail).
// Aucune adresse e-mail, aucune donnée personnelle demandée. Adresse IP : seulement une empreinte salée, gardée 24 h (anti-abus).
// Commentaires : publiés tout de suite s'ils passent les filtres (pas de lien, pas d'insulte, 2 à 1 000 caractères, rythme limité),
// cachés automatiquement après 3 signalements, supprimables par l'auteur et par la modération (clé ADMIN_KEY).

const enc = new TextEncoder();
const b64 = u8 => btoa(String.fromCharCode(...u8)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const hex = u8 => [...u8].map(b => b.toString(16).padStart(2, "0")).join("");
const alea = n => crypto.getRandomValues(new Uint8Array(n));
const PSEUDO = /^[A-Za-z0-9_-]{3,20}$/;
const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,24}$/i;
// version 123 : l'e-mail sert seulement d'identifiant de connexion. Il n'est JAMAIS gardé en clair : seulement une empreinte salée
// (le site ne peut donc ni écrire aux membres ni perdre leurs adresses).
const cleEmail = async (email, env) => "e:" + (await sha("email|" + String(email).trim().toLowerCase() + "|" + (env.SEL || ""))).slice(0, 40);
const PAGE = /^[a-z0-9][a-z0-9/._-]{0,119}$/;
// version 127 : Radar Bourse+ par Ko-fi (2 € par mois). Le paiement se fait sur Ko-fi ; Ko-fi prévient ce serveur (webhook /kofi,
// protégé par le jeton secret KOFI_TOKEN) avec l'e-mail du payeur. Le compte qui a la MÊME adresse e-mail devient Radar Bourse+
// pendant 34 jours, renouvelés à chaque paiement mensuel. L'e-mail n'est toujours jamais gardé en clair (empreinte salée).
const PLUS_JOURS = 34;
const LECONS_PLUS = {} /*LECONS_PLUS*/;   // rempli par installer_communaute.py au moment d'installer le serveur
const estPlus = u => !!(u && u.plus && u.plus > Date.now());
async function appliquerAttente(env, ek, cleCompte, u) {   // paiement Ko-fi arrivé avant que l'e-mail soit relié au compte
  const fin = +(await env.COMMU.get("kp:" + ek) || 0);
  if (fin > Date.now()) { u.plus = Math.max(u.plus || 0, fin); await ecrireJ(env, cleCompte, u); await env.COMMU.delete("kp:" + ek); }
}
const LIEN = /(https?:\/\/|www\.|\b[a-z0-9-]{2,}\.(com|fr|net|org|io|xyz|co|me|ly|gg|link|app|site|online|info|biz|ru|top|shop|club)\b|t\.me\/|@[a-z0-9_]{3,}\b)/i;
const GROS_MOTS = ["connard", "connards", "connasse", "salope", "salopes", "encule", "enculer", "encules", "pute", "putes", "batard", "batards",
  "nique ta", "ntm", "fdp", "pd", "tapette", "negro", "bougnoul", "youpin", "sale arabe", "sale noir", "sale juif", "kys", "suicide toi"];
// mot entier seulement (« réputé » ou « computer » ne sont pas bloqués)
const RX_GROS = new RegExp("(^|[^a-z0-9])(" + GROS_MOTS.map(m => m.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")(?=$|[^a-z0-9])");
const RESERVES = ["admin", "moderateur", "moderation", "radarbourse", "radar-bourse", "radar_bourse", "support", "officiel"];

function reponse(env, req, corps, statut = 200) {
  const o = req.headers.get("Origin") || "";
  const ok = !env.SITE || o === env.SITE || o === env.SITE.replace("https://", "https://www.") || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o);
  return new Response(JSON.stringify(corps), {status: statut, headers: {
    "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": ok ? o : (env.SITE || "*"), "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS", "Vary": "Origin"}});
}
const erreur = (env, req, msg, statut = 400) => reponse(env, req, {ok: false, erreur: msg}, statut);

async function empreinte(mdp, sel) {
  const cle = await crypto.subtle.importKey("raw", enc.encode(mdp), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({name: "PBKDF2", hash: "SHA-256", salt: sel, iterations: 100000}, cle, 256);
  return hex(new Uint8Array(bits));
}
const egal = (a, b) => { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; };
async function sha(t) { return hex(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(t)))); }
const ipEmpreinte = async (req, env) => (await sha((req.headers.get("CF-Connecting-IP") || "?") + "|" + (env.SEL || "sel") + "|" + new Date().toISOString().slice(0, 10))).slice(0, 24);

async function lireJ(env, k, def = null) { const v = await env.COMMU.get(k); if (v == null) return def; try { return JSON.parse(v); } catch (e) { return def; } }
const ecrireJ = (env, k, v, opts) => env.COMMU.put(k, JSON.stringify(v), opts);

// compteur simple par jour (anti-abus) ; renvoie true si la limite est dépassée
async function limite(env, cle, max, ttl = 86400) {
  const k = "lim:" + cle; const n = +(await env.COMMU.get(k) || 0);
  if (n >= max) return true;
  await env.COMMU.put(k, String(n + 1), {expirationTtl: ttl});
  return false;
}

// version 122 : compteur de membres + liste des derniers inscrits (pour la modération)
async function nouveauMembre(env, pseudo, google) {
  await env.COMMU.put("stats:membres", String(+(await env.COMMU.get("stats:membres") || 0) + 1));
  const L = await lireJ(env, "inscrits", []); L.unshift([pseudo, Date.now(), google ? 1 : 0]); await ecrireJ(env, "inscrits", L.slice(0, 100));
}
async function compterMembres(env) {   // recompte exact (liste des clés), seulement pour la modération
  if (!env.COMMU.list) return null;
  let n = 0, cursor;
  do { const r = await env.COMMU.list({prefix: "u:", cursor}); n += r.keys.length; cursor = r.list_complete ? null : r.cursor; } while (cursor);
  await env.COMMU.put("stats:membres", String(n));
  return n;
}

async function retirerRecents(env, ids) {
  if (!ids.length) return;
  const R = await lireJ(env, "recents", []), S = await lireJ(env, "signales", []);
  const R2 = R.filter(x => !ids.includes(x[1])), S2 = S.filter(x => !ids.includes(x[1]));
  if (R2.length !== R.length) await ecrireJ(env, "recents", R2);
  if (S2.length !== S.length) await ecrireJ(env, "signales", S2);
}

async function session(req, env) {
  const h = req.headers.get("Authorization") || ""; const t = h.startsWith("Bearer ") ? h.slice(7) : "";
  if (!/^[A-Za-z0-9_-]{30,60}$/.test(t)) return null;
  const s = await lireJ(env, "s:" + t); if (!s) return null;
  const u = await lireJ(env, "u:" + s.p.toLowerCase()); if (!u || u.banni) return null;
  return {jeton: t, pseudo: u.pseudo, u};
}
async function nouvelleSession(env, pseudo) {
  const t = b64(alea(32));
  await ecrireJ(env, "s:" + t, {p: pseudo, d: Date.now()}, {expirationTtl: 60 * 86400});
  return t;
}
const estAdmin = (req, env) => { const h = req.headers.get("Authorization") || ""; return !!env.ADMIN_KEY && env.ADMIN_KEY.length >= 24 && egal(h, "Bearer " + env.ADMIN_KEY); };

// ---------------------------------------------------------------- version 121 : connexion avec Google (jeton d'identité vérifié ici)
let CERTS = null, CERTS_T = 0;
async function clesGoogle() {
  if (CERTS && Date.now() - CERTS_T < 3600e3) return CERTS;
  const r = await fetch("https://www.googleapis.com/oauth2/v3/certs"); if (!r.ok) throw new Error("certs");
  CERTS = (await r.json()).keys || []; CERTS_T = Date.now(); return CERTS;
}
const deB64 = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), c => c.charCodeAt(0));
async function verifierGoogle(jeton, client) {
  const p = String(jeton || "").split("."); if (p.length !== 3 || !client) return null;
  let tete, corps; try { tete = JSON.parse(new TextDecoder().decode(deB64(p[0]))); corps = JSON.parse(new TextDecoder().decode(deB64(p[1]))); } catch (e) { return null; }
  if (tete.alg !== "RS256") return null;
  const jwk = (await clesGoogle()).find(k => k.kid === tete.kid); if (!jwk) return null;
  const cle = await crypto.subtle.importKey("jwk", jwk, {name: "RSASSA-PKCS1-v1_5", hash: "SHA-256"}, false, ["verify"]);
  const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", cle, deB64(p[2]), enc.encode(p[0] + "." + p[1]));
  if (!ok) return null;
  if (!["accounts.google.com", "https://accounts.google.com"].includes(corps.iss) || corps.aud !== client) return null;
  if (!(corps.exp * 1000 > Date.now()) || !corps.sub) return null;
  return corps;
}

function filtrer(texte) {
  const t = String(texte || "").replace(/\r/g, "").replace(/\n{3,}/g, "\n\n").trim();
  if (t.length < 2) return [null, "Message trop court."];
  if (t.length > 1000) return [null, "Message trop long (1 000 caractères au plus)."];
  if (LIEN.test(t)) return [null, "Les liens et les adresses sont interdits dans les commentaires."];
  const bas = t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[-_]/g, " ");
  if (RX_GROS.test(bas)) return [null, "Ce message contient des mots interdits par les règles de la communauté."];
  if (/(.)\1{9,}/.test(t)) return [null, "Message refusé (caractères répétés)."];
  return [t, null];
}


// ============================================================ version 128 : notifications (Web Push, sans service extérieur)
// Clés VAPID créées par le serveur lui-même au premier besoin (la clé privée ne quitte jamais Cloudflare).
// Abonnements anonymes : « pa:<empreinte de l'adresse> » = {e: adresse du service de notification, p, a: clés du navigateur,
// s: actions suivies, g: point de la semaine, t: date}. Le site publie notifs.json ; une tâche planifiée l'envoie.
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const ub64u = s => { s = String(s).replace(/-/g, "+").replace(/_/g, "/"); while (s.length % 4) s += "="; return Uint8Array.from(atob(s), c => c.charCodeAt(0)); };
const PUSH_HOTES = /^https:\/\/([a-z0-9.-]+\.)?(fcm\.googleapis\.com|push\.services\.mozilla\.com|notify\.windows\.com|push\.apple\.com|push\.api\.chromium\.org)(\/|$)/;
const TICKER = /^[A-Z0-9^][A-Z0-9.\-=^]{0,19}$/;
async function vapid(env) {
  let j = await lireJ(env, "vapid");
  if (!j) {
    const kp = await crypto.subtle.generateKey({name: "ECDSA", namedCurve: "P-256"}, true, ["sign", "verify"]);
    j = {priv: await crypto.subtle.exportKey("jwk", kp.privateKey), pub: b64u(await crypto.subtle.exportKey("raw", kp.publicKey))};
    await ecrireJ(env, "vapid", j);
  }
  return j;
}
async function hkdf(sel, ikm, info, n) {
  const k = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({name: "HKDF", hash: "SHA-256", salt: sel, info}, k, n * 8));
}
const concat = (...a) => { const r = new Uint8Array(a.reduce((n, x) => n + x.length, 0)); let o = 0; for (const x of a) { r.set(x, o); o += x.length; } return r; };
async function chiffrerPush(p256dh, auth, texte) {   // RFC 8291 (aes128gcm)
  const ua = ub64u(p256dh), secret = ub64u(auth);
  const eph = await crypto.subtle.generateKey({name: "ECDH", namedCurve: "P-256"}, true, ["deriveBits"]);
  const as = new Uint8Array(await crypto.subtle.exportKey("raw", eph.publicKey));
  const uaCle = await crypto.subtle.importKey("raw", ua, {name: "ECDH", namedCurve: "P-256"}, false, []);
  const ecdh = new Uint8Array(await crypto.subtle.deriveBits({name: "ECDH", public: uaCle}, eph.privateKey, 256));
  const ikm = await hkdf(secret, ecdh, concat(enc.encode("WebPush: info\0"), ua, as), 32);
  const sel = crypto.getRandomValues(new Uint8Array(16));
  const cek = await hkdf(sel, ikm, enc.encode("Content-Encoding: aes128gcm\0"), 16);
  const nonce = await hkdf(sel, ikm, enc.encode("Content-Encoding: nonce\0"), 12);
  const k = await crypto.subtle.importKey("raw", cek, "AES-GCM", false, ["encrypt"]);
  const chiffre = new Uint8Array(await crypto.subtle.encrypt({name: "AES-GCM", iv: nonce}, k, concat(enc.encode(texte), new Uint8Array([2]))));
  const rs = new Uint8Array([0, 0, 16, 0]);
  return concat(sel, rs, new Uint8Array([as.length]), as, chiffre);
}
async function jwtVapid(env, aud) {
  const v = await vapid(env);
  const cle = await crypto.subtle.importKey("jwk", v.priv, {name: "ECDSA", namedCurve: "P-256"}, false, ["sign"]);
  const t = b64u(enc.encode(JSON.stringify({typ: "JWT", alg: "ES256"}))) + "." +
            b64u(enc.encode(JSON.stringify({aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: env.SITE || "https://radarbourse.fr"})));
  const sig = await crypto.subtle.sign({name: "ECDSA", hash: "SHA-256"}, cle, enc.encode(t));
  return {jwt: t + "." + b64u(sig), pub: v.pub};
}
async function envoyerPush(env, a, message) {
  const corps = await chiffrerPush(a.p, a.a, JSON.stringify(message));
  const {jwt, pub} = await jwtVapid(env, new URL(a.e).origin);
  const r = await fetch(a.e, {method: "POST", body: corps, headers: {"Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
    "TTL": "86400", "Urgency": "normal", "Authorization": `vapid t=${jwt}, k=${pub}`}});
  return r.status;
}
function messagePour(it, a) {
  if (it.mouv) {   // « tes actions suivies ont bougé » : un seul message par personne
    const l = (a.s || []).filter(t => it.mouv[t]).map(t => it.mouv[t]).sort((x, y) => Math.abs(y.v) - Math.abs(x.v));
    if (!l.length) return null;
    const pc = v => (v > 0 ? "+" : "−") + Math.abs(v * 100).toFixed(1).replace(".", ",") + " %";
    return {titre: l.length === 1 ? `${l[0].n} : ${pc(l[0].v)} aujourd'hui` : `${l.length} de tes actions ont bougé fort`,
            texte: l.slice(0, 3).map(x => `${x.n} ${pc(x.v)}`).join(" · ") + (l.length > 3 ? " …" : "") + " — voir ce que prévoit l'IA",
            url: l.length === 1 ? l[0].u : "mon-espace.html"};
  }
  if (a.g === false) return null;
  return {titre: it.titre, texte: it.texte || "", url: it.url || ""};
}
async function tourneeNotifs(env) {
  if (!env.SITE) return {envoyes: 0};
  let liste;
  try { const r = await fetch(env.SITE + "/notifs.json?" + Date.now()); if (!r.ok) return {envoyes: 0}; liste = await r.json(); } catch (e) { return {envoyes: 0}; }
  const items = (Array.isArray(liste.items) ? liste.items : []).filter(i => i && typeof i.id === "string" && i.id.length < 80).slice(0, 10);
  const etat = await lireJ(env, "pe", {faits: [], id: null, curseur: null, saut: 0});
  let budget = 40, envoyes = 0;
  for (let tour = 0; tour < 6 && budget > 0; tour++) {
    let it = items.find(i => i.id === etat.id);
    if (!it) { it = items.find(i => !etat.faits.includes(i.id)); if (!it) break; etat.id = it.id; etat.curseur = null; etat.saut = 0; }
    let vu = +(await env.COMMU.get("pv:" + it.id) || 0);
    if (!vu) { vu = Date.now(); await env.COMMU.put("pv:" + it.id, String(vu), {expirationTtl: 14 * 86400}); }
    const l = await env.COMMU.list({prefix: "pa:", cursor: etat.curseur || undefined, limit: 100});
    let i = etat.saut || 0;
    for (; i < l.keys.length && budget > 0; i++) {
      const a = await lireJ(env, l.keys[i].name);
      if (!a || (a.t || 0) > vu) continue;   // abonné après la sortie du message : rien d'ancien
      const m = messagePour(it, a);
      if (!m) continue;
      budget--;
      try {
        const st = await envoyerPush(env, a, m);
        if (st === 404 || st === 410) await env.COMMU.delete(l.keys[i].name);   // abonnement expiré
        else if (st < 300) envoyes++;
      } catch (e) {}
    }
    if (i < l.keys.length) { etat.saut = i; break; }   // budget épuisé au milieu de la page : on reprendra ici
    if (l.list_complete) { etat.faits = [it.id, ...etat.faits].slice(0, 60); etat.id = null; etat.curseur = null; etat.saut = 0; }
    else { etat.curseur = l.cursor; etat.saut = 0; }
  }
  await ecrireJ(env, "pe", etat);
  // version 132 : alertes de prix. Chaque seuil ne sert qu'UNE fois (effacé dès qu'il a sonné).
  const prix = liste.prix && typeof liste.prix === "object" ? liste.prix : null;
  if (prix && budget > 0) {
    const avec = await lireJ(env, "pxs", []);
    const reste = [];
    for (const cle of avec) {
      const a = await lireJ(env, cle);
      if (!a || !a.x || !Object.keys(a.x).length) continue;   // abonnement disparu ou plus de seuil : retiré de la liste
      reste.push(cle);
      if (budget <= 0) continue;
      const sonnes = [];
      for (const [tk, o] of Object.entries(a.x)) {
        const q = prix[tk];
        if (!q || !Number.isFinite(+q.p)) continue;
        if (o.b !== undefined && +q.p <= o.b) sonnes.push([tk, "sous", o.b, q]);
        else if (o.h !== undefined && +q.p >= o.h) sonnes.push([tk, "au-dessus de", o.h, q]);
      }
      if (!sonnes.length) continue;
      const f = v => (+v).toLocaleString("fr-FR", {maximumFractionDigits: +v < 1 ? 6 : 2});
      const [tk, sens, seuil, q] = sonnes[0];
      const m = {titre: `${q.n || tk} est passé ${sens} ${f(seuil)}${q.d || ""}`,
                 texte: `Cours : ${f(q.p)}${q.d || ""}` + (sonnes.length > 1 ? ` · et ${sonnes.length - 1} autre(s) alerte(s) de prix` : "") + " — voir ce que prévoit l'IA",
                 url: sonnes.length > 1 ? "mon-espace.html" : (q.u || "")};
      budget--;
      try {
        const st = await envoyerPush(env, a, m);
        if (st === 404 || st === 410) { await env.COMMU.delete(cle); reste.pop(); continue; }
        if (st < 300) {
          envoyes++;
          for (const [t2] of sonnes) delete a.x[t2];   // une alerte de prix ne sonne qu'une fois
          await ecrireJ(env, cle, a);
          if (!Object.keys(a.x).length) reste.pop();
        }
      } catch (e) {}
    }
    if (reste.length !== avec.length) await ecrireJ(env, "pxs", reste);
  }
  if (envoyes) await env.COMMU.put("stats:push_envoyes", String(+(await env.COMMU.get("stats:push_envoyes") || 0) + envoyes));
  return {envoyes};
}

// version 155 : GitHub saute la plupart de ses lancements planifiés (3 à 5 par jour au lieu de 48).
// L'horloge de Cloudflare, elle, est fiable : chaque heure (créneau :00) elle lance la mise à jour du site, et à 22h30 UTC
// le calcul du soir (registre scellé). Il faut un jeton GitHub limité au dépôt, avec le seul droit « Actions » (secret GH_ACTIONS).
async function lancerMiseAJour(evt, env) {
  if (!env.GH_ACTIONS || !env.GH_DEPOT) return;
  const d = new Date(evt.scheduledTime || Date.now()), h = d.getUTCHours(), m = d.getUTCMinutes();
  const mode = (h === 22 && m >= 30) ? "soir" : (m < 30 && h !== 22 ? "horaire" : "");
  if (!mode) return;
  let statut = 0;
  try {
    const r = await fetch(`https://api.github.com/repos/${env.GH_DEPOT}/actions/workflows/radar.yml/dispatches`, {
      method: "POST",
      headers: {"Authorization": "Bearer " + env.GH_ACTIONS, "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "radar-bourse-communaute", "Content-Type": "application/json"},
      body: JSON.stringify({ref: "main", inputs: {mode}})});
    statut = r.status;   // 204 = lancé
  } catch (e) { statut = -1; }
  try { await env.COMMU.put("stats:maj_auto", JSON.stringify({t: d.toISOString(), mode, statut})); } catch (e) {}
}

export default {
  async scheduled(evt, env, ctx) { ctx.waitUntil(tourneeNotifs(env)); ctx.waitUntil(lancerMiseAJour(evt, env)); },   // version 128 : toutes les 30 minutes
  async fetch(req, env) {
    if (req.method === "OPTIONS") return reponse(env, req, {});
    const url = new URL(req.url); const ch = url.pathname;
    if (ch === "/kofi" && req.method === "POST") {   // version 127 : paiement Ko-fi (formulaire « data= » contenant du JSON)
      let d = {};
      try { d = JSON.parse((await req.formData()).get("data") || "{}"); } catch (e) { return new Response("mauvaise requete", {status: 400}); }
      if (!env.KOFI_TOKEN || d.verification_token !== env.KOFI_TOKEN) return new Response("refuse", {status: 401});
      const tx = String(d.kofi_transaction_id || d.message_id || "");
      if (!tx || await env.COMMU.get("kt:" + tx)) return new Response("ok");   // déjà traité (Ko-fi peut renvoyer)
      await env.COMMU.put("kt:" + tx, "1", {expirationTtl: 90 * 86400});
      const montant = parseFloat(d.amount || "0"), mini = parseFloat(env.PLUS_PRIX_MIN || "2");
      if (d.type !== "Subscription" || !(montant >= mini - 0.001) || !EMAIL.test(String(d.email || ""))) return new Response("ok");
      const ek = await cleEmail(d.email, env), fin = Date.now() + PLUS_JOURS * 86400000;
      const pk = await env.COMMU.get(ek);
      if (pk) {
        const u = await lireJ(env, "u:" + pk);
        if (u) { u.plus = Math.max(u.plus || 0, fin); await ecrireJ(env, "u:" + pk, u); }
      } else {
        await env.COMMU.put("kp:" + ek, String(fin), {expirationTtl: (PLUS_JOURS + 30) * 86400});
      }
      await env.COMMU.put("stats:plus_paiements", String(+(await env.COMMU.get("stats:plus_paiements") || 0) + 1));
      return new Response("ok");
    }
    let corps = {};
    if (req.method === "POST" || req.method === "DELETE") { try { corps = await req.json(); } catch (e) { corps = {}; } }
    try {
      // ---------------------------------------------------------------- notifications (version 128)
      if (ch === "/push/cle" && req.method === "GET") return reponse(env, req, {ok: true, cle: (await vapid(env)).pub});
      if (ch === "/push/abonner" && req.method === "POST") {
        const ab = corps.abo || {}, e = String(ab.endpoint || ""), k = ab.keys || {};
        if (e.length > 600 || !PUSH_HOTES.test(e) || !/^[A-Za-z0-9_-]{80,100}$/.test(String(k.p256dh || "")) || !/^[A-Za-z0-9_-]{16,32}$/.test(String(k.auth || "")))
          return erreur(env, req, "Abonnement aux notifications invalide.");
        const cle = "pa:" + (await sha(e)).slice(0, 32), ancien = await lireJ(env, cle);
        if (!ancien && await limite(env, "push:" + await ipEmpreinte(req, env), 20)) return erreur(env, req, "Trop d'abonnements aujourd'hui depuis cette connexion.", 429);
        const s = [...new Set((Array.isArray(corps.suivis) ? corps.suivis : []).map(x => String(x).toUpperCase()).filter(x => TICKER.test(x)))].slice(0, 30);
        // version 132 : alertes de prix (« préviens-moi si Renault passe sous 25 € »), 20 au plus
        const x = {};
        for (const [tk, v] of Object.entries(corps.seuils && typeof corps.seuils === "object" ? corps.seuils : {}).slice(0, 20)) {
          const T = String(tk).toUpperCase(), b = Number(v && v.b), h = Number(v && v.h);
          if (!TICKER.test(T)) continue;
          const o = {};
          if (Number.isFinite(b) && b > 0 && b < 1e9) o.b = b;
          if (Number.isFinite(h) && h > 0 && h < 1e9) o.h = h;
          if (o.b !== undefined || o.h !== undefined) x[T] = o;
        }
        await ecrireJ(env, cle, {e, p: k.p256dh, a: k.auth, s, x, g: corps.semaine !== false, t: ancien ? ancien.t : Date.now()});
        const avec = new Set(await lireJ(env, "pxs", []));
        if (Object.keys(x).length) avec.add(cle); else avec.delete(cle);
        await ecrireJ(env, "pxs", [...avec].slice(-5000));
        if (!ancien) await env.COMMU.put("stats:push_abonnes", String(+(await env.COMMU.get("stats:push_abonnes") || 0) + 1));
        return reponse(env, req, {ok: true, suivis: s.length});
      }
      if (ch === "/push/etat" && req.method === "POST") {   // version 132 : le navigateur relit ses alertes de prix restantes
        const e = String(corps.endpoint || "");
        const a = e ? await lireJ(env, "pa:" + (await sha(e)).slice(0, 32)) : null;
        return reponse(env, req, {ok: true, abonne: !!a, seuils: (a && a.x) || {}, suivis: (a && a.s) || []});
      }
      if (ch === "/push/desabonner" && req.method === "POST") {
        const e = String(corps.endpoint || "");
        if (e) {
          const cle = "pa:" + (await sha(e)).slice(0, 32);
          await env.COMMU.delete(cle);
          const avec = await lireJ(env, "pxs", []);
          if (avec.includes(cle)) await ecrireJ(env, "pxs", avec.filter(k => k !== cle));
        }
        return reponse(env, req, {ok: true});
      }
      // ---------------------------------------------------------------- comptes
      if (ch === "/inscription" && req.method === "POST") {
        const pseudo = String(corps.pseudo || "").trim(), mdp = String(corps.mdp || "");
        if (!PSEUDO.test(pseudo)) return erreur(env, req, "Pseudo : 3 à 20 caractères, lettres, chiffres, - et _ seulement.");
        if (RESERVES.some(r => pseudo.toLowerCase().includes(r))) return erreur(env, req, "Ce pseudo est réservé.");
        if (mdp.length < 8 || mdp.length > 200) return erreur(env, req, "Mot de passe : 8 caractères au moins.");
        if (corps.regles !== true) return erreur(env, req, "Il faut accepter les règles de la communauté.");
        const email = String(corps.email || "").trim();
        if (email && !EMAIL.test(email)) return erreur(env, req, "Adresse e-mail invalide.");
        const ek = email ? await cleEmail(email, env) : null;
        if (ek && await env.COMMU.get(ek)) return erreur(env, req, "Cette adresse e-mail a déjà un compte : connecte-toi.");
        if (await limite(env, "insc:" + await ipEmpreinte(req, env), 5)) return erreur(env, req, "Trop de comptes créés aujourd'hui depuis cette connexion. Réessaie demain.", 429);
        const k = "u:" + pseudo.toLowerCase();
        if (await env.COMMU.get(k)) return erreur(env, req, "Ce pseudo est déjà pris.");
        const sel = alea(16), secours = hex(alea(10)).toUpperCase().match(/.{4}/g).join("-"), sel2 = alea(16);
        await ecrireJ(env, k, {pseudo, sel: b64(sel), h: await empreinte(mdp, sel), s2: b64(sel2), hs: await empreinte(secours, sel2), cree: Date.now(), ...(ek ? {e: ek} : {})});
        if (ek) { await env.COMMU.put(ek, pseudo.toLowerCase()); await appliquerAttente(env, ek, k, await lireJ(env, k)); }
        await nouveauMembre(env, pseudo, false);
        return reponse(env, req, {ok: true, pseudo, jeton: await nouvelleSession(env, pseudo), secours});
      }
      if (ch === "/google" && req.method === "POST") {
        if (!env.GOOGLE_CLIENT_ID) return erreur(env, req, "La connexion avec Google n'est pas activée.", 404);
        const ip = await ipEmpreinte(req, env);
        if (await limite(env, "gg:" + ip, 40, 3600)) return erreur(env, req, "Trop d'essais : attends une heure.", 429);
        const g = await verifierGoogle(corps.credential, env.GOOGLE_CLIENT_ID);
        if (!g) return erreur(env, req, "Connexion Google refusée : réessaie.", 401);
        const gk = "g:" + (await sha("google|" + g.sub + "|" + (env.SEL || ""))).slice(0, 40);   // on ne garde ni l'e-mail ni l'identifiant Google en clair
        const lie = await env.COMMU.get(gk);
        if (lie) {
          const u = await lireJ(env, "u:" + lie); if (!u) { await env.COMMU.delete(gk); return erreur(env, req, "Compte introuvable : réessaie.", 404); }
          if (u.banni) return erreur(env, req, "Ce compte a été suspendu pour non-respect des règles.", 403);
          return reponse(env, req, {ok: true, pseudo: u.pseudo, jeton: await nouvelleSession(env, u.pseudo)});
        }
        const pseudo = String(corps.pseudo || "").trim();
        if (!pseudo) return reponse(env, req, {ok: false, nouveau: true, erreur: "Choisis ton pseudo pour terminer l'inscription."});
        if (!PSEUDO.test(pseudo)) return erreur(env, req, "Pseudo : 3 à 20 caractères, lettres, chiffres, - et _ seulement.");
        if (RESERVES.some(r => pseudo.toLowerCase().includes(r))) return erreur(env, req, "Ce pseudo est réservé.");
        if (corps.regles !== true) return erreur(env, req, "Il faut accepter les règles de la communauté.");
        if (await limite(env, "insc:" + ip, 5)) return erreur(env, req, "Trop de comptes créés aujourd'hui depuis cette connexion. Réessaie demain.", 429);
        const k = "u:" + pseudo.toLowerCase();
        if (await env.COMMU.get(k)) return erreur(env, req, "Ce pseudo est déjà pris.");
        await ecrireJ(env, k, {pseudo, google: gk, cree: Date.now()});
        await env.COMMU.put(gk, pseudo.toLowerCase());
        await nouveauMembre(env, pseudo, true);
        return reponse(env, req, {ok: true, pseudo, jeton: await nouvelleSession(env, pseudo)});
      }
      if ((ch === "/connexion" || ch === "/secours") && req.method === "POST" && String(corps.pseudo || "").includes("@")) {
        const lie = await env.COMMU.get(await cleEmail(corps.pseudo, env));   // e-mail → pseudo, puis même vérification
        corps.pseudo = lie || "inconnu-" + Date.now();
      }
      if (ch === "/connexion" && req.method === "POST") {
        const pseudo = String(corps.pseudo || "").trim(), mdp = String(corps.mdp || "");
        const ip = await ipEmpreinte(req, env);
        if (await limite(env, "cx:" + ip, 30, 3600)) return erreur(env, req, "Trop d'essais : attends une heure.", 429);
        const u = PSEUDO.test(pseudo) ? await lireJ(env, "u:" + pseudo.toLowerCase()) : null;
        const sel = u && u.sel ? Uint8Array.from(atob(u.sel.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0)) : alea(16);
        const h = await empreinte(mdp, sel);   // calcul fait même si le compte n'existe pas (même durée de réponse)
        if (u && !u.h && u.google) return erreur(env, req, "Ce compte se connecte avec le bouton Google.", 401);
        if (!u || !u.h || !egal(h, u.h)) return erreur(env, req, "Identifiant ou mot de passe incorrect.", 401);
        if (u.banni) return erreur(env, req, "Ce compte a été suspendu pour non-respect des règles.", 403);
        return reponse(env, req, {ok: true, pseudo: u.pseudo, jeton: await nouvelleSession(env, u.pseudo)});
      }
      if (ch === "/secours" && req.method === "POST") {   // nouveau mot de passe avec le code de secours
        const pseudo = String(corps.pseudo || "").trim(), code = String(corps.code || "").trim().toUpperCase(), mdp = String(corps.mdp || "");
        if (await limite(env, "sec:" + await ipEmpreinte(req, env), 10, 3600)) return erreur(env, req, "Trop d'essais : attends une heure.", 429);
        if (mdp.length < 8) return erreur(env, req, "Nouveau mot de passe : 8 caractères au moins.");
        const u = PSEUDO.test(pseudo) ? await lireJ(env, "u:" + pseudo.toLowerCase()) : null;
        if (u && u.google && !u.hs) return erreur(env, req, "Ce compte se connecte avec le bouton Google : pas besoin de code de secours.", 400);
        const s2 = u && u.s2 ? Uint8Array.from(atob(u.s2.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0)) : alea(16);
        const h = await empreinte(code, s2);
        if (!u || !u.hs || !egal(h, u.hs)) return erreur(env, req, "Identifiant ou code de secours incorrect.", 401);
        const sel = alea(16), secours = hex(alea(10)).toUpperCase().match(/.{4}/g).join("-"), sel2 = alea(16);
        Object.assign(u, {sel: b64(sel), h: await empreinte(mdp, sel), s2: b64(sel2), hs: await empreinte(secours, sel2)});
        await ecrireJ(env, "u:" + u.pseudo.toLowerCase(), u);
        return reponse(env, req, {ok: true, pseudo: u.pseudo, jeton: await nouvelleSession(env, u.pseudo), secours});
      }
      if (ch === "/moi" && req.method === "GET") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Non connecté.", 401);
        return reponse(env, req, {ok: true, pseudo: s.pseudo, cree: s.u.cree, google: !!s.u.google, email: !!s.u.e, plus: estPlus(s.u) ? s.u.plus : 0});
      }
      if (ch === "/email" && req.method === "POST") {   // ajouter ou changer l'e-mail de connexion d'un compte
        const s = await session(req, env); if (!s) return erreur(env, req, "Non connecté.", 401);
        const email = String(corps.email || "").trim();
        if (!EMAIL.test(email)) return erreur(env, req, "Adresse e-mail invalide.");
        const ek = await cleEmail(email, env), deja = await env.COMMU.get(ek);
        if (deja && deja !== s.pseudo.toLowerCase()) return erreur(env, req, "Cette adresse e-mail est déjà utilisée par un autre compte.");
        if (s.u.e && s.u.e !== ek) await env.COMMU.delete(s.u.e);
        s.u.e = ek; await ecrireJ(env, "u:" + s.pseudo.toLowerCase(), s.u); await env.COMMU.put(ek, s.pseudo.toLowerCase());
        await appliquerAttente(env, ek, "u:" + s.pseudo.toLowerCase(), s.u);
        return reponse(env, req, {ok: true, plus: estPlus(s.u) ? s.u.plus : 0});
      }
      if (ch === "/deconnexion" && req.method === "POST") {
        const s = await session(req, env); if (s) await env.COMMU.delete("s:" + s.jeton);
        return reponse(env, req, {ok: true});
      }
      if (ch === "/compte" && req.method === "DELETE") {   // RGPD : suppression du compte, de ses données et de ses commentaires
        const s = await session(req, env); if (!s) return erreur(env, req, "Non connecté.", 401);
        const mes = await lireJ(env, "mes:" + s.pseudo.toLowerCase(), []);
        for (const [page, id] of mes) { const L = await lireJ(env, "c:" + page, []); await ecrireJ(env, "c:" + page, L.filter(c => c.id !== id)); }
        await retirerRecents(env, mes.map(m => m[1]));
        if (s.u.google) await env.COMMU.delete(s.u.google);
        if (s.u.e) await env.COMMU.delete(s.u.e);
        await env.COMMU.put("stats:membres", String(Math.max(0, +(await env.COMMU.get("stats:membres") || 1) - 1)));
        await ecrireJ(env, "inscrits", (await lireJ(env, "inscrits", [])).filter(x => x[0].toLowerCase() !== s.pseudo.toLowerCase()));
        await Promise.all(["u:", "d:", "mes:"].map(p => env.COMMU.delete(p + s.pseudo.toLowerCase())));
        if (corps.semaine && /^\d{4}-S\d{2}$/.test(corps.semaine)) { const C = await lireJ(env, "cl:" + corps.semaine, {}); delete C[s.pseudo]; await ecrireJ(env, "cl:" + corps.semaine, C); }
        await env.COMMU.delete("s:" + s.jeton);
        return reponse(env, req, {ok: true});
      }
      // ---------------------------------------------------------------- sauvegarde de « Mon espace » (favoris, progression…)
      if (ch === "/donnees") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Non connecté.", 401);
        const k = "d:" + s.pseudo.toLowerCase();
        if (req.method === "GET") return reponse(env, req, {ok: true, donnees: await lireJ(env, k, {}), });
        if (req.method === "POST") {
          const txt = JSON.stringify(corps.donnees || {});
          if (txt.length > 200000) return erreur(env, req, "Données trop volumineuses.");
          if (await limite(env, "sync:" + s.pseudo.toLowerCase(), 40)) return erreur(env, req, "Trop de sauvegardes aujourd'hui.", 429);
          await env.COMMU.put(k, txt);
          return reponse(env, req, {ok: true, le: Date.now()});
        }
      }
      // ---------------------------------------------------------------- commentaires
      if (ch === "/commentaires" && req.method === "GET") {
        const page = String(url.searchParams.get("page") || "");
        if (!PAGE.test(page)) return erreur(env, req, "Page inconnue.");
        const L = await lireJ(env, "c:" + page, []);
        return reponse(env, req, {ok: true, commentaires: L.filter(c => !c.cache).map(({id, p, t, d, r, plus}) => ({id, p, t, d, r: r ? r.length : 0, ...(plus ? {plus: true} : {})}))});
      }
      if (ch === "/commentaires" && req.method === "POST") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Connecte-toi pour commenter.", 401);
        const page = String(corps.page || "");
        if (!PAGE.test(page)) return erreur(env, req, "Page inconnue.");
        const [t, pb] = filtrer(corps.texte); if (pb) return erreur(env, req, pb);
        const pk = s.pseudo.toLowerCase();
        if (await env.COMMU.get("rythme:" + pk)) return erreur(env, req, "Attends 30 secondes entre deux commentaires.", 429);
        if (await limite(env, "com:" + pk, 20)) return erreur(env, req, "20 commentaires par jour au plus.", 429);
        await env.COMMU.put("rythme:" + pk, "1", {expirationTtl: 60});
        const L = await lireJ(env, "c:" + page, []);
        const c = {id: b64(alea(9)), p: s.pseudo, t, d: Date.now(), r: [], ...(estPlus(s.u) ? {plus: true} : {})};
        L.push(c); while (L.length > 300) L.shift();
        await ecrireJ(env, "c:" + page, L);
        const mes = await lireJ(env, "mes:" + pk, []); mes.push([page, c.id]); await ecrireJ(env, "mes:" + pk, mes.slice(-500));
        const R = await lireJ(env, "recents", []); R.unshift([page, c.id, s.pseudo, t.slice(0, 200), c.d]); await ecrireJ(env, "recents", R.slice(0, 200));
        return reponse(env, req, {ok: true, commentaire: {id: c.id, p: c.p, t: c.t, d: c.d, r: 0, ...(c.plus ? {plus: true} : {})}});
      }
      if (ch === "/commentaires" && req.method === "DELETE") {   // l'auteur ou la modération
        const page = String(corps.page || ""), id = String(corps.id || "");
        if (!PAGE.test(page)) return erreur(env, req, "Page inconnue.");
        const admin = estAdmin(req, env), s = admin ? null : await session(req, env);
        if (!admin && !s) return erreur(env, req, "Non autorisé.", 401);
        const L = await lireJ(env, "c:" + page, []);
        const c = L.find(x => x.id === id); if (!c) return erreur(env, req, "Commentaire introuvable.", 404);
        if (!admin && c.p.toLowerCase() !== s.pseudo.toLowerCase()) return erreur(env, req, "Tu ne peux supprimer que tes propres commentaires.", 403);
        await ecrireJ(env, "c:" + page, L.filter(x => x.id !== id));
        await retirerRecents(env, [id]);   // version 125 : sinon un commentaire effacé restait visible dans la modération
        return reponse(env, req, {ok: true});
      }
      if (ch === "/signaler" && req.method === "POST") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Connecte-toi pour signaler un commentaire.", 401);
        const page = String(corps.page || ""), id = String(corps.id || "");
        if (!PAGE.test(page)) return erreur(env, req, "Page inconnue.");
        if (await limite(env, "sig:" + s.pseudo.toLowerCase(), 30)) return erreur(env, req, "Trop de signalements aujourd'hui.", 429);
        const L = await lireJ(env, "c:" + page, []); const c = L.find(x => x.id === id);
        if (!c) return erreur(env, req, "Commentaire introuvable.", 404);
        c.r = c.r || []; if (!c.r.includes(s.pseudo.toLowerCase())) c.r.push(s.pseudo.toLowerCase());
        if (c.r.length >= 3) c.cache = true;   // caché en attendant la modération
        await ecrireJ(env, "c:" + page, L);
        const S = await lireJ(env, "signales", []); if (!S.some(x => x[1] === id)) S.unshift([page, id, c.p, c.t.slice(0, 200), Date.now()]);
        await ecrireJ(env, "signales", S.slice(0, 200));
        return reponse(env, req, {ok: true, cache: !!c.cache});
      }
      // ---------------------------------------------------------------- version 120 : classement de la semaine de l'Académie
      // Les points sont ceux que l'appareil déclare (pas de calcul côté serveur) : plafonnés et limités dans le temps, c'est un jeu.
      if (ch === "/xp" && req.method === "POST") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Connecte-toi pour entrer dans le classement.", 401);
        const sem = String(corps.semaine || ""), xp = Math.floor(+corps.xp || 0);
        if (!/^\d{4}-S\d{2}$/.test(sem)) return erreur(env, req, "Semaine inconnue.");
        if (!(xp >= 0 && xp <= 5000)) return erreur(env, req, "Points impossibles.");
        const pk = s.pseudo.toLowerCase();
        if (await env.COMMU.get("xpr:" + pk)) return reponse(env, req, {ok: true, attente: true});
        await env.COMMU.put("xpr:" + pk, "1", {expirationTtl: 300});
        const C = await lireJ(env, "cl:" + sem, {});
        if ((C[s.pseudo] || 0) < xp) { C[s.pseudo] = xp; await ecrireJ(env, "cl:" + sem, C, {expirationTtl: 40 * 86400}); }
        return reponse(env, req, {ok: true});
      }
      if (ch === "/classement" && req.method === "GET") {
        const sem = String(url.searchParams.get("semaine") || "");
        if (!/^\d{4}-S\d{2}$/.test(sem)) return erreur(env, req, "Semaine inconnue.");
        const C = await lireJ(env, "cl:" + sem, {});
        const L = Object.entries(C).sort((a, b) => b[1] - a[1]);
        const moi = String(url.searchParams.get("moi") || "").toLowerCase();
        const rang = moi ? L.findIndex(x => x[0].toLowerCase() === moi) + 1 : 0;
        return reponse(env, req, {ok: true, total: L.length, top: L.slice(0, 20).map(([p, x]) => ({p, x})), rang, moi_xp: rang ? L[rang - 1][1] : 0});
      }
      // ---------------------------------------------------------------- modération (toi seule, avec la clé ADMIN_KEY)
      if (ch.startsWith("/admin/")) {
        if (!estAdmin(req, env)) return erreur(env, req, "Clé de modération incorrecte.", 401);
        if (ch === "/admin/apercu" && req.method === "GET")
          return reponse(env, req, {ok: true, recents: await lireJ(env, "recents", []), signales: await lireJ(env, "signales", []),
                                    membres: await compterMembres(env) ?? +(await env.COMMU.get("stats:membres") || 0), inscrits: await lireJ(env, "inscrits", []), plus_paiements: +(await env.COMMU.get("stats:plus_paiements") || 0), push_abonnes: +(await env.COMMU.get("stats:push_abonnes") || 0), push_envoyes: +(await env.COMMU.get("stats:push_envoyes") || 0), maj_auto: await lireJ(env, "stats:maj_auto", null)});
        if (ch === "/admin/retablir" && req.method === "POST") {
          const page = String(corps.page || ""), id = String(corps.id || "");
          const L = await lireJ(env, "c:" + page, []); const c = L.find(x => x.id === id); if (!c) return erreur(env, req, "Introuvable.", 404);
          c.cache = false; c.r = []; await ecrireJ(env, "c:" + page, L);
          await ecrireJ(env, "signales", (await lireJ(env, "signales", [])).filter(x => x[1] !== id));
          return reponse(env, req, {ok: true});
        }
        if (ch === "/admin/classer" && req.method === "POST") {   // retire de la liste des signalés après traitement
          await ecrireJ(env, "signales", (await lireJ(env, "signales", [])).filter(x => x[1] !== String(corps.id || "")));
          return reponse(env, req, {ok: true});
        }
        if (ch === "/admin/bannir" && req.method === "POST") {
          const pk = String(corps.pseudo || "").toLowerCase(); const u = await lireJ(env, "u:" + pk);
          if (!u) return erreur(env, req, "Compte introuvable.", 404);
          u.banni = corps.banni !== false; await ecrireJ(env, "u:" + pk, u);
          if (u.banni && corps.semaine && /^\d{4}-S\d{2}$/.test(corps.semaine)) { const C = await lireJ(env, "cl:" + corps.semaine, {}); delete C[u.pseudo]; await ecrireJ(env, "cl:" + corps.semaine, C); }
          return reponse(env, req, {ok: true, banni: u.banni});
        }
      }
      // ---------------------------------------------------------------- version 124 : le sondage des membres (hausse ou baisse d'ici la fin du mois)
      if (ch === "/votes" && req.method === "GET") {
        const page = String(url.searchParams.get("page") || ""), mois = new Date().toISOString().slice(0, 7);
        if (!PAGE.test(page)) return erreur(env, req, "Page inconnue.");
        const T = await lireJ(env, "vtop:" + mois, {}); const [h, b] = T[page] || [0, 0];
        const s = await session(req, env); const moi = s ? await env.COMMU.get(`vu:${mois}:${page}:${s.pseudo.toLowerCase()}`) : null;
        return reponse(env, req, {ok: true, mois, h, b, moi});
      }
      if (ch === "/votes/top" && req.method === "GET") {
        const mois = new Date().toISOString().slice(0, 7); const T = await lireJ(env, "vtop:" + mois, {});
        const L = Object.entries(T).map(([p, [h, b]]) => [p, h, b]).sort((x, y) => (y[1] + y[2]) - (x[1] + x[2])).slice(0, 20);
        return reponse(env, req, {ok: true, mois, titres: L});
      }
      if (ch === "/votes" && req.method === "POST") {
        const s = await session(req, env); if (!s) return erreur(env, req, "Connecte-toi pour voter.", 401);
        const page = String(corps.page || ""), sens = corps.sens, mois = new Date().toISOString().slice(0, 7);
        if (!PAGE.test(page) || !page.startsWith("titres/")) return erreur(env, req, "Page inconnue.");
        if (sens !== "h" && sens !== "b") return erreur(env, req, "Vote invalide.");
        const k = `vu:${mois}:${page}:${s.pseudo.toLowerCase()}`, avant = await env.COMMU.get(k);
        const T = await lireJ(env, "vtop:" + mois, {}); const v = T[page] || [0, 0];
        if (avant === sens) return reponse(env, req, {ok: true, mois, h: v[0], b: v[1], moi: sens});
        if (await limite(env, "vote:" + s.pseudo.toLowerCase(), 60)) return erreur(env, req, "60 votes par jour au plus.", 429);
        if (avant === "h") v[0] = Math.max(0, v[0] - 1); if (avant === "b") v[1] = Math.max(0, v[1] - 1);
        v[sens === "h" ? 0 : 1]++; T[page] = v;
        await env.COMMU.put(k, sens, {expirationTtl: 400 * 86400}); await ecrireJ(env, "vtop:" + mois, T);
        return reponse(env, req, {ok: true, mois, h: v[0], b: v[1], moi: sens});
      }
      if (ch === "/plus/lecon" && req.method === "GET") {   // version 127 : le contenu réservé ne quitte le serveur que pour un abonné
        const s = await session(req, env); if (!s) return erreur(env, req, "Connecte-toi.", 401);
        if (!estPlus(s.u)) return erreur(env, req, "Réservé à Radar Bourse+.", 403);
        const id = String(url.searchParams.get("id") || "");
        if (!Object.prototype.hasOwnProperty.call(LECONS_PLUS, id)) return erreur(env, req, "Leçon inconnue.", 404);
        return reponse(env, req, {ok: true, html: LECONS_PLUS[id]});
      }
      if (ch === "/stats" && req.method === "GET")
        return reponse(env, req, {ok: true, membres: +(await env.COMMU.get("stats:membres") || 0)});
      if (ch === "/" ) return reponse(env, req, {ok: true, service: "Radar Bourse — communauté"});
      return erreur(env, req, "Adresse inconnue.", 404);
    } catch (e) {
      return erreur(env, req, "Erreur du serveur, réessaie dans un instant.", 500);
    }
  }
};
