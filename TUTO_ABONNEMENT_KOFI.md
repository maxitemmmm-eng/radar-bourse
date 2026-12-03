# Radar Bourse+ par Ko-fi (2 € par mois)

L'abonnement reste **invisible sur le site** tant que ces étapes ne sont pas faites. Rien à faire sur le site lui-même : tout est déjà prêt (paiement, déblocage des leçons, badge ★ Radar+).

## Avant de commencer

- Une **micro-entreprise** avec un SIRET (gratuite, sur formalites.entreprises.gouv.fr). La loi oblige à afficher sur le site le nom du vendeur, le SIRET, une adresse (une domiciliation suffit) et un e-mail de contact.
- Une **adresse e-mail de contact** pour les clients.
- La page Ko-fi existante : https://ko-fi.com/supporteradarbourse

## 1. Créer l'abonnement sur Ko-fi

1. Ko-fi → **Memberships** → **Membership tiers** → ajouter un niveau.
2. Nom : **Radar Bourse+**. Prix : **2 €** par mois.
3. Description : « Académie sans limite, parcours Analyste, badge ★ Radar+. Contenu pédagogique, pas de conseil en investissement. »
4. Enregistrer.

## 2. Récupérer le jeton de vérification Ko-fi

Ko-fi → **Settings** → **API** (ou **More → API**) : copie le **Verification Token**.

⚠ Ce jeton est secret : tu le colles **uniquement dans l'installateur**, jamais dans un message, un e-mail ou une conversation (Claude compris).

## 3. Relancer l'installateur

Double-clic sur `installer_communaute.bat`, puis :

- réponds aux questions habituelles (site, dépôt, jeton Cloudflare…) ;
- à « Activer ou mettre à jour la vente (o/N) ? », réponds **o** ;
- donne le nom du vendeur, le SIRET (14 chiffres), l'adresse affichée, l'e-mail de contact, l'adresse de la page Ko-fi, puis colle le Verification Token (rien ne s'affiche quand tu colles, c'est normal) ;
- le jeton GitHub (droit Variables) est demandé : il sert à enregistrer ces réglages pour le site.

À la fin, l'installateur affiche une adresse qui finit par `/kofi`.

## 4. Brancher Ko-fi sur le site

Ko-fi → **Settings** → **API** → **Webhook URL** : colle l'adresse en `/kofi` affichée par l'installateur, puis **Update**.

## 5. Vérifier

1. Attends la prochaine mise à jour du site (moins d'une heure) : la page « Radar Bourse+ » montre maintenant les 3 étapes et le bouton Ko-fi.
2. Crée un compte sur le site **avec ton e-mail**, puis abonne-toi sur Ko-fi **avec le même e-mail**.
3. Reviens sur le site : la page Radar Bourse+ affiche « actif », les leçons du parcours Analyste s'ouvrent, et le badge ★ Radar+ apparaît sur tes commentaires.

Si l'abonné paie avant de créer son compte, l'abonnement l'attend : il s'active dès qu'il crée son compte (ou ajoute son e-mail) avec la même adresse.

## Bon à savoir

- Chaque paiement Ko-fi donne 34 jours d'accès ; le renouvellement mensuel prolonge automatiquement.
- La résiliation se fait sur Ko-fi ; l'accès reste ouvert jusqu'à la fin de la période payée.
- Les conditions de vente (cgv.html) se remplissent toutes seules avec les informations données à l'installateur, y compris la renonciation au délai de rétractation de 14 jours que l'abonné coche avant de payer.
- Déclare le chiffre d'affaires à l'Urssaf chaque mois ou trimestre, même à 0 €.
