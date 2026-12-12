# Mises à jour automatiques à l'heure (version 155)

## Le problème

GitHub devait mettre le site à jour toutes les heures, mais il **saute la plupart de ses lancements planifiés** : 3 à 5 par jour au lieu de 48 (par exemple rien entre 3 h 23 et 11 h 43 le 11 décembre, et le calcul du soir de 22 h 30 parti à 0 h 45). C'est une limite connue de GitHub pour les lancements planifiés, pas un bug du site.

## La solution

Le serveur de la communauté (sur Cloudflare) se réveille déjà toutes les 30 minutes, et son horloge est fiable. Il lance maintenant lui-même :

- la mise à jour du site **chaque heure** ;
- le **calcul du soir à 22 h 30 UTC** (celui qui scelle le registre).

Les lancements de GitHub restent en secours. Le registre ne peut jamais être scellé deux fois le même jour.

## À faire une seule fois (5 minutes)

### 1. Créer le jeton GitHub « Actions »

1. GitHub → photo de profil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Nom : `radar-maj-auto`. Expiration : 1 an (note la date dans ton agenda pour le renouveler).
3. **Repository access** → **Only select repositories** → choisis **radar-bourse**.
4. **Permissions** → **Repository permissions** → **Actions** → **Read and write**. Ne coche rien d'autre.
5. **Generate token**, puis copie-le.

⚠ Ce jeton est secret : tu le colles **uniquement dans l'installateur**, jamais dans un message, un e-mail ou une conversation (Claude compris).

### 2. Relancer l'installateur de la communauté

Double-clic sur `installer_communaute.bat`, puis :

- appuie sur Entrée pour garder les réponses déjà connues (site, dépôt, Google…) ;
- à la vente, réponds **N** (rien ne change) ;
- colle un **jeton API Cloudflare** (modèle « Edit Cloudflare Workers ») ;
- au « Jeton GitHub (droit Variables) », appuie juste sur Entrée (déjà réglé) ;
- au **« Jeton GitHub (droit Actions) »**, colle le jeton de l'étape 1 (rien ne s'affiche, c'est normal).

À la fin, tu dois voir : « ✓ Mises à jour automatiques lancées par Cloudflare : chaque heure, et le calcul du soir à 22h30 UTC ».

Tu peux ensuite supprimer le jeton Cloudflare sur Cloudflare (il ne sert qu'à l'installation). Garde le jeton GitHub « Actions » : c'est Cloudflare qui l'utilise, il est rangé dans ses secrets.

### 3. Vérifier

Dans l'heure qui suit, sur GitHub → **Actions** → « Mise à jour du Radar », une ligne **Manually run by …** apparaît (c'est Cloudflare qui l'a lancée) à chaque heure pile.

## Bon à savoir

- Le bouton « Run workflow » de GitHub propose maintenant 3 modes : **complet** (par défaut, comme avant), **horaire** (rapide) et **soir**.
- Coût : 0 €. Les lancements Cloudflare restent dans l'offre gratuite.
