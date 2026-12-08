# 📈 Radar Bourse

Un site qui analyse les actions françaises, les actions américaines, les principales cryptos,
des ETF et les titres en tendance. Pour chaque titre : cours actuel, score technique sur 100,
signal, **probabilité de hausse à 20 séances (~1 mois)**, fourchette de prix probable,
graphique avec la prévision, raisons du signal, et résultat d'un backtest.

> ⚠️ **Outil éducatif, pas un conseil en investissement.** Aucun programme ne prédit la Bourse de façon
> fiable. Le site affiche lui-même sa précision pour que tu saches quand ne pas le croire.

## En bref : ce que tu as à faire

**Presque rien.** Une fois en ligne, tout tourne tout seul :
- **chaque heure**, le site se met à jour avec les derniers cours ;
- **chaque soir**, les IA sont réévaluées et l'historique des prévisions est sauvegardé ;
- **chaque nuit**, l'IA s'entraîne sur GitHub et retient tout ce qu'elle apprend ;
- **toutes les 6 heures**, une surveillance relance ce qui serait en panne, et t'envoie un e-mail si ça dure.

Pour tout le reste, il n'y a qu'**un seul fichier** : double-clique sur **`Radar Bourse.bat`**, puis tape un numéro dans le menu.

| N° | Choix du menu | Quand l'utiliser |
|---|---|---|
| 1 | Installer une nouvelle version reçue en zip | Quand tu reçois `radar_bourse_mise_a_jour.zip` (laisse-le dans Téléchargements) |
| 2 | Remettre le site en ligne | Après une modification faite à la main |
| 3 | Entraîner l'IA sur ce PC | Facultatif : en plus de l'entraînement automatique de chaque nuit |
| 4 | Mon bilan privé | Pour savoir combien de fois les IA ont vraiment eu raison |
| 5 | Voir le site sur ce PC | Pour regarder sans passer par Internet |
| 6 à 9 | Google, statistiques, nom de domaine, Telegram | Réglages facultatifs, à faire une fois |

Les anciens fichiers `.bat` marchent toujours ; le menu les regroupe.

## Installation (une seule fois)

1. Installe Python 3.10 ou plus récent depuis python.org (sur Windows, coche **« Add Python to PATH »**).
2. Double-clique sur **`lancer.bat`**. La première fois, il installe ce qu'il faut (1 à 2 minutes).

Le site s'ouvre tout seul dans ton navigateur (`site/index.html`). Il faut Internet pour les vrais cours.

## Commandes (dans un terminal ouvert dans ce dossier)

| Commande | Ce que ça fait |
|---|---|
| `python -m bourse_bot` | Génère le site complet (tous les marchés) et l'ouvre |
| `python -m bourse_bot site --marches crypto us` | Seulement certains marchés (`fr`, `us`, `crypto`, `etf`, `tendances`) |
| `python -m bourse_bot analyse NVDA` | Fiche d'un titre dans le terminal (`MC.PA`, `BTC-USD`…) |
| `python -m bourse_bot backtest BTC-USD --capital 500 --annees 3` | « Si j'avais suivi le radar, combien j'aurais ? » |
| `python -m bourse_bot --demo` | Données fictives, pour tester sans Internet |
| `python -m bourse_bot --sans-ml` | Plus rapide, sans le modèle de prédiction |

## Mettre à jour le site en ligne

- **Les données** (cours, prévisions, actus) se mettent à jour toutes seules, chaque heure en semaine.
- **Une nouvelle version du code** : extrais le nouveau zip **dans le même dossier** que l'ancien
  (accepte de remplacer les fichiers), puis double-clique sur `mettre_en_ligne.bat`. Il ne repose pas
  les questions et envoie la nouvelle version ; le site est à jour 3 à 6 minutes après.

## Ce qu'affiche le site

- **Signaux forts** : les titres où le modèle est confiant ET la tendance technique haussière,
  avec leur taux de réussite réellement mesuré sur l'historique.
- **Actualités** : derniers titres de presse par action et pour le marché, avec leur tonalité
  (positive, neutre, négative). La tonalité est informative : elle n'entre pas dans la probabilité.
- **Simulateur** dans chaque fiche : choisis un montant et une durée, le site rejoue 4 000 scénarios
  tirés du vrai historique du titre et montre l'éventail des résultats et le risque de perte.
- **Météo du marché** : part des titres en tendance haussière, probabilité moyenne, signaux d'achat
  et de vente, nombre de configurations de décollage.

- **Bandeau des marchés** : CAC 40, Euro Stoxx 50, S&P 500, Nasdaq, Bitcoin, avec la variation du jour.
- **Ce que le radar prévoit** : les plus fortes probabilités de hausse et les « configurations de décollage »
  (cours proche du plus haut annuel, volatilité comprimée, volumes en hausse, tendance haussière…).
- **Peut-on lui faire confiance ?** : précision du modèle testé sur des périodes qu'il n'a jamais vues,
  comparée à une réponse naïve, table de calibration (quand il dit 60 %, ça monte vraiment combien de fois ?)
  et **suivi réel** : chaque prédiction est enregistrée dans `historique/predictions.csv` puis vérifiée
  20 séances plus tard. Plus tu relances le bot, plus ce suivi devient parlant.
- **Tous les titres** : tableau filtrable et triable. Clique sur un titre pour ouvrir sa fiche :
  graphique en chandeliers, moyennes 50 et 200 jours, **cône de prévision** (médiane + fourchette
  2 chances sur 3), raisons du signal, stop-loss et objectif indicatifs, backtest sur 3 ans.

## Comment le modèle fonctionne

1. **Données** : 5 ans de cours quotidiens (Yahoo Finance, gratuit), téléchargés en un seul lot avec
   3 tentatives. Si Internet coupe, le dernier cache est réutilisé.
2. **19 indicateurs** par titre (tendance, RSI, MACD, ADX, Bollinger, volumes, force relative face à l'indice…)
   + des **classements entre titres** (ex : fait partie des 20 % qui ont le plus monté sur 3 mois).
3. **Deux modèles combinés** : gradient boosting + régression logistique, moyennés pour plus de stabilité,
   avec des variables de « régime » (l'indice du marché est-il haussier, agité ?).
4. **Probabilités calibrées** : elles sont recalées sur les fréquences réellement observées hors
   échantillon. « 60 % » veut dire « dans des cas semblables, ça a monté environ 6 fois sur 10 ».
5. **Validation walk-forward avec purge** : le modèle est entraîné sur le passé et testé sur la période
   suivante, sans jamais voir le futur. C'est ce chiffre que le site affiche.
6. **Cône de prévision** : le centre vient du rendement réellement observé dans l'historique quand le
   modèle donnait cette probabilité ; la largeur vient de la volatilité du titre.

### Comment lire la précision

Sur les vrais marchés, attends-toi à **50 à 55 % de bonnes directions**. C'est le niveau normal, même
pour des professionnels. Si l'AUC est proche de 0,50, les probabilités ne valent pas mieux qu'une pièce,
et le site le dit. S'il annonçait un jour 80 %, ce serait un bug, pas un trésor.

## Mettre le site en ligne, toujours actif

Suis le guide **`METTRE_EN_LIGNE.md`** : le site est hébergé gratuitement sur GitHub Pages et se
met à jour tout seul (cryptos en direct, prévisions chaque heure), même PC éteint.

## Cours en direct

Quand la page est ouverte, elle reçoit les prix en direct : cryptos via Binance (sans inscription),
actions US via Finnhub si une clé est configurée (`FINNHUB_KEY`). Les actions françaises n'ont pas de
source gratuite en temps réel : elles sont rafraîchies à chaque mise à jour du site.

## Espace simulation (à combien dans un mois ?)

Pour chaque action et crypto : un **scénario bas, central et haut** à 1 semaine, 2 semaines et
1 mois, sur une barre visuelle. Les fourchettes sont **apprises par l'IA** (modèles de quantiles),
puis **corrigées automatiquement** (méthode conformale) pour contenir le vrai prix 8 fois sur 10.
Le taux réellement obtenu sur des cas jamais vus est affiché en gros, avec un avertissement très
visible : environ 2 fois sur 10, le prix sort de la fourchette.
Le **défi pronostic** permet de parier (sans argent) contre le radar et de comparer les scores.

## Pour les visiteurs

- **Carte du marché** colorée (jour, mois, 3 mois), graphiques avec filigrane, curseur aimanté,
  zones en dégradé et **mode ligne** pour les débutants.
- **Dates de résultats** : un avertissement apparaît quand une entreprise publie ses résultats
  dans les 30 jours (forte volatilité possible).
- **Mise à jour automatique** : la page se recharge seule quand de nouvelles prévisions arrivent,
  si le visiteur n'est pas en train de lire une fiche.
- **Portefeuille virtuel** : 10 000 € fictifs pour s'entraîner sans risque (gardé dans le navigateur).
- **Favoris**, bouton **Partager**, installation sur téléphone.
- **Apprendre la Bourse** : 8 mini-cours illustrés avec un quiz (actions, cryptos, bougies, tendances,
  RSI/MACD, gestion du risque, pièges, long terme) + un glossaire.
- **Alertes Telegram** (facultatif) : chaque soir, le robot publie les signaux forts sur ta chaîne.
  Pour l'activer plus tard : double-clique sur `alertes_telegram.bat`.

# Historique des versions

## Version 36 : voir venir les baisses

Ton test a montré que, quand les méthodes disent souvent « baisse », elles ont raison moins d'une fois sur deux. Deux réponses honnêtes :

- **Risque de forte chute** (sur les fiches et dans une nouvelle page classement) : la probabilité de perdre plus de 10 % dans le mois, comparée à l'habitude pour une action ou une crypto.
  - C'est bien plus prévisible que le sens du prix, parce que c'est lié à l'agitation.
  - Elle est testée chaque soir sur des années jamais vues, et affichée seulement si elle bat le hasard de façon sûre (note de tri au-dessus de 0,55).
- **Le test sur 5000 cas a une nouvelle partie « 5. Prévoir les baisses »** :
  - A : un avis « baisse » donné seulement là où il a eu raison au moins 55 fois sur 100 les années d'avant, avec sa fréquence et sa vraie réussite ;
  - B : le risque de forte chute, mesuré sur tous les cas.
  - C : quand les avis très pessimistes sont suivis de hausses, le test vérifie année par année s'il s'agit d'un vrai effet « rebond » régulier, ou de quelques mois exceptionnels comme un krach suivi d'une remontée.
- **Le nom du site, pour Google** :
  - l'accueil s'appelle maintenant « Radar Bourse : prévisions bourse et crypto par IA… », avec le nom en premier ;
  - des données structurées disent à Google le nom du site, ses variantes (« Bourse Radar », « RadarBourse »…), son logo et son dépôt GitHub. C'est ce qui aide à sortir sur les recherches « radar bourse ».
- **Deux dernières méthodes pour le sens du prix** dans le test (partie 4) :
  - le risque de forte chute utilisé comme indice, puisque c'est la prévision la plus forte de l'IA ;
  - le choix automatique, chaque année, de la méthode qui a le mieux marché les années d'avant, sans regarder l'avenir.
- Résultat sur tes vrais cours (1 372 603 cas) : le risque de forte chute a une note de tri de 0,683. Une chute de plus de 10 % arrive 20,3 % du temps quand l'IA annonce un risque élevé, contre 8,4 % d'habitude et 4,5 % quand elle annonce un risque faible.

## Version 35 : la sélection IA du mois, le calculateur de risque et plus de pages utiles

D'après ton test précis (758 469 cas des années jamais vues), la prudence par marché fait 2801 sur 5000 et l'IA seule 2783. Les vraies forces de l'IA sont l'agitation (plus juste que la méthode simple 62,5 % du temps) et « mieux que son marché ». Cette version s'appuie sur elles.

- **Sélection IA du mois** (`portefeuille.html`) : au premier calcul du soir de chaque mois, les 10 actions auxquelles l'IA donne le plus de chances de battre leur indice sont enregistrées avec le prix du jour, et ce choix n'est plus jamais modifié. Le site suit ensuite, sur un mois, chaque titre face à son indice (CAC 40, Euro Stoxx 50, S&P 500), avec un bilan de tous les mois, ratés compris.
- **« Mieux que son marché » amélioré** : deux nouvelles versions sont testées chaque soir. L'une compare les indicateurs entre titres du jour, l'autre fait la même chose en apprenant à classer. Elles ne sont gardées que si elles font mieux. Ton test les mesure aussi, sur tous les cas.
- **Calculateur « Combien ça peut bouger ? »** sur chaque fiche : tu tapes un montant, et il affiche la variation habituelle sur un mois et la fourchette 8 fois sur 10, d'après l'agitation prévue par l'IA.
- **Une page par mot du glossaire** (25 pages) : définition, à quoi ça sert, le piège à éviter et, quand c'est possible, un exemple avec les chiffres du jour (VIX actuel, PER les plus bas, stop-loss de LVMH…).
- **La semaine en Bourse** (`semaines.html`) : un résumé automatique chaque semaine, avec les indices, les plus fortes hausses et baisses, et les titres les plus agités prévus.
- **Images pour Google Discover** : une grande image pour chacun des 7 derniers points du jour.
- **Hors connexion sur téléphone** : le site déjà ouvert une fois s'affiche même sans réseau. En ligne, il demande toujours d'abord les cours du jour, il ne montre jamais une vieille copie quand le réseau marche.
- **IndexNow** : chaque soir, toutes les pages du plan du site (plus de 500) sont envoyées d'un coup à Bing, DuckDuckGo, Yahoo, Yandex et Seznam, au lieu de 6. Google, lui, lit le sitemap.
- **Campagne** :
  - `campagne_google.bat` lit maintenant l'export « Performances » de Search Console. Il liste les pages souvent vues mais peu cliquées, et les recherches presque en première page.
  - Nouveau fichier `LISTES_A_PROPOSER.md`, avec les textes prêts à copier pour GitHub, awesome-quant, AlternativeTo et Product Hunt.

## Version 33 : 169 titres, filtre de recherche, prévisions honnêtes à un an

- **169 titres au lieu de 99** :
  - toutes les grandes valeurs de Paris (Engie, Michelin, Thales, Renault, Danone…) ;
  - 40 grandes actions américaines de plus (Coca-Cola, McDonald's, Boeing, Mastercard, Coinbase…) ;
  - 12 européennes de plus (BASF, Rheinmetall, Volkswagen…).
  La plupart servaient déjà à l'apprentissage de l'IA : le calcul ne s'alourdit presque pas.
- **Filtre « selon mes critères »** dans « Tous les titres » : agitation prévue, avis des IA, face à son marché, dividende, PER.
- **Chiffres d'entreprise mis en cache 24 h** et **actus mises en cache 2 h** : avec plus de titres, on reste poli avec Yahoo et Finnhub, et la mise à jour reste rapide.
- **Questions Google sur chaque fiche** :
  - « Quel est le dividende de X ? » et « Quel est le PER de X ? » ;
  - « Quelle est la prévision pour X en 2026 ? ». La réponse est honnête : personne ne sait à un an. On donne la prévision à un mois et l'écart habituel du prix sur un an, tiré de sa volatilité.
- **Nouvelle page « Prévisions 2026 »** : tous les titres avec leur agitation prévue, leurs chances à un mois et leur écart habituel sur un an.
- **16 comparaisons de plus** : Coca-Cola ou Pepsi, Visa ou Mastercard, Renault ou Stellantis, Boeing ou Airbus… Le dividende et le PER s'ajoutent dans les tableaux.
- **Savoir dire « baisse » (couche « climat du marché »)** : le calcul du soir teste une couche qui apprend quand dire « baisse » à partir de l'avis de l'IA et de l'état du marché (tendance de l'indice, VIX, taux, crédit, part des titres en hausse).
  - Elle est testée année par année, en n'apprenant que sur les années d'avant.
  - Elle n'est utilisée que si elle donne plus de bonnes directions de façon prouvée.
  - Le résultat s'affiche sur le site dans « Savoir dire « baisse » », adoptée ou non.
- **Campagne Google** (`campagne_google.bat`, ou le menu), à lancer une fois par semaine :
  - il vérifie les pages en ligne comme Google (titre, description, titre principal, page bloquée) ;
  - il rappelle les tâches de la semaine du plan ;
  - il ouvre Search Console, copie une par une les adresses des 10 pages du jour (il suffit de les coller dans la barre d'inspection) et se souvient de celles déjà envoyées.
  Son premier passage a trouvé des descriptions trop longues et un titre de 106 caractères : c'est corrigé.
- **Objectif 3000 sur 5000** : le test essaie aussi 4 autres façons de décider « hausse » ou « baisse » sur les mêmes cas, chacune apprise seulement sur les années d'avant. Il dit combien de fois chacune répond « baisse », et comment elle s'en sort les années de baisse (2008, 2011, 2015, 2018, 2020, 2022). Les 4 façons :
  - une règle de tendance du marché ;
  - un modèle du climat économique ;
  - deux combinaisons apprises.
  Une méthode n'ira sur le site que si elle fait nettement mieux sur les vrais cours.
- **Test plus précis** : 5000 cas tirés au hasard donnent une marge d'erreur d'environ ±70 (ton test a donné 2793 un jour, puis 2753 le lendemain pour la même méthode).
  - Toutes les méthodes sont maintenant notées sur **tous** les cas des années jamais vues (des dizaines de milliers, marge d'environ ±15). L'IA actuelle est elle aussi recalée année par année, sans tricher.
  - Pour chaque méthode, le test dit si l'écart avec l'IA actuelle est sûr ou non, et combien de fois elle a raison quand elle dit « baisse ».
  - Une nouvelle méthode s'ajoute : le vote des 3 meilleures.
- **Prudence par marché, sur le site** : ton test sur les vrais cours a donné 2793 sur 5000 avec cette méthode, contre 2733 pour l'IA seule et 2763 pour « toujours hausse ».
  - Sur un marché où l'avis des IA n'a pas fait mieux que la tendance habituelle de ce marché (sur des années jamais vues), le site publie cette tendance (« il a fini plus haut N mois sur 100 »). Il l'affiche clairement comme telle, avec l'avis brut des IA pour info.
  - Le choix des marchés est refait chaque soir.
  - Le test d'agitation est corrigé : les cours figés faussaient la moyenne (« 261612 % »). Il affiche maintenant l'erreur habituelle (médiane) et la part des cas où l'IA est plus proche que la méthode simple (62,5 % sur tes vrais cours).
  - Les avertissements techniques qui encombraient la fenêtre sont masqués.
- **Objectif 2800 sur 5000, et une IA qui ose dire « baisse »** (d'après ton test sur les vrais cours : 2766 sur 5000, mais seulement 49 % de justes sur les cryptos et environ 10 points perdus en 2018, 2022 et 2026) :
  - **Bug corrigé** : sur les versions récentes de scikit-learn, un indicateur vide sur une période (par exemple le « fear & greed », qui n'existe que depuis 2018) faisait planter les tests d'agitation et de méthodes. Il pouvait aussi faire retomber l'agitation du site sur la méthode simple sans prévenir. Ces colonnes vides sont maintenant écartées avant l'apprentissage.
  - **Le test compare maintenant 9 façons de décider**, dont :
    - une décision apprise par marché (l'avis de l'IA croisé avec le type de marché) ;
    - un seuil appris pour chaque marché, qui laisse l'IA dire « baisse » bien plus souvent ;
    - une « prudence » sur les marchés où l'IA n'a pas fait ses preuves ;
    - un repère honnête, qui répond ce qui arrivait le plus souvent.
    Chacune n'apprend que sur les années d'avant. Le test indique celles qui atteignent 2800.
  - **Sur le site**, la couche « climat du marché » testée chaque soir peut apprendre que l'IA vaut moins sur les cryptos. Elle n'est utilisée que si elle donne plus de bonnes directions de façon prouvée.
- **Plus de visibilité** :
  - **Classements du jour** (`classements/…`), pour les recherches très tapées : actions à fort dividende, actions les moins agitées prévues, cryptos les plus volatiles, actions qui pourraient battre leur indice, PER les plus bas. Une page « Classements » est ajoutée au menu.
  - **Flux RSS** (`flux.xml`) : le point du jour et les bilans du mois, repris par les lecteurs de flux et les agrégateurs.
  - **Encadré à intégrer** : chaque fiche donne un code à copier pour afficher le titre (cours, agitation, avis des IA) sur un autre site, avec un lien vers la fiche. Chaque site qui l'utilise crée un lien vers Radar Bourse, ce qui compte beaucoup pour Google. Les encadrés ne sont pas indexés, pour ne pas faire de doublons. Les conditions d'utilisation autorisent cet encadré.
- **Toncoin et cryptos à trous** : si Yahoo renvoie une série trop courte ou figée pour une crypto, le site prend maintenant l'historique de Binance, au lieu d'ignorer le titre. C'était pour ça que Toncoin manquait dans ton test.
- **Balises essentielles ajoutées** sur toutes les pages :
  - `author`, `application-name`, `apple-mobile-web-app-title` ;
  - `format-detection` : sur iPhone, les prix ne se transforment plus en numéros de téléphone ;
  - `og:image:alt` et `twitter:image:alt`, la description de l'image de partage ;
  - `robots` complété (`max-snippet:-1`, `max-video-preview:-1`).
  Les pages anglaises ont maintenant des données structurées (WebPage). Sur les fiches d'actions, l'entreprise est décrite comme une `Corporation` avec son symbole boursier. Vérifié : aucune balise en double, et les données structurées sont valides.
- **Titres Google retravaillés** pour coller à ce que les gens tapent : « Action LVMH (MC.PA) : cours, prévision et analyse IA », « Bitcoin (BTC) : cours, prévision et analyse IA ». L'accueil devient « Prévisions bourse et crypto par IA, gratuites et vérifiées ».
- **Test sur 5000 cas** (`tester_ia.bat`, ou choix 5 du menu) : l'IA s'entraîne sur le passé, prévoit des mois qu'elle n'a jamais vus, puis on tire 5000 cas au hasard et on compte ses bonnes réponses. Il mesure trois choses : le sens du prix, « mieux que son marché » et l'agitation, chaque fois comparées à une référence simple, avec la marge d'erreur, et détaillé par marché et par année. Il est calculé avec les vrais cours, sur ton PC, et le rapport reste dans « rapports ».
- **Correction du suivi** : un titre retiré de la cote (cours figé) avait été enregistré à la date de son dernier cours (février 2025). La page « Résultats réels » annonçait donc « premiers résultats vers mars 2025 ». Ces lignes fantômes sont maintenant ignorées, et une prévision n'est plus jamais enregistrée sur un cours de plus de 10 jours.
- **Corrections** :
  - les numéros internes de Yahoo n'apparaissent plus dans le tableau des titres, ni dans les dernières prévisions vérifiées ;
  - les pages Google (françaises et anglaises) ont maintenant une zone principale et un pied de page bien marqués, pour les lecteurs d'écran (vérifié avec axe : aucune erreur) ;
  - le filtre d'agitation s'adapte aux titres du jour (un tiers des titres dans chaque groupe), au lieu de seuils fixes qui pouvaient ne rien donner.

## Version 32 : deux nouvelles façons d'apprendre, et plus de contradictions

- **« Comparer les titres entre eux »** : l'IA peut voir chaque indicateur comme une place parmi les titres du jour (« RSI parmi les plus hauts ») au lieu d'un chiffre brut. Ça marche pareil en marché calme ou agité. Cette façon de prévoir est testée chaque soir, et l'entraînement de la nuit l'explore aussi.
- **« Ignorer les petits mouvements »** : à l'entraînement, l'IA peut laisser de côté les cas où le titre a fini presque pareil que les autres (du pur pile ou face). Seul l'entraînement de la nuit l'essaie, avec 20 %, 35 % ou 50 % des cas retirés.
- Comme toujours, ces options ne sont adoptées que si elles font mieux sur les vraies données.
- **Bilan du mois** : une page par mois (`bilan/2026-10.html`…) avec le score honnête, la comparaison avec la référence naïve, l'agitation prévue contre la réalité, les plus beaux coups ET les pires ratés. Les pages sont reliées depuis « Résultats réels ».
- **Pages « X ou Y ? »** : 31 comparaisons très recherchées sur Google (or ou bitcoin, MSCI World ou S&P 500, LVMH ou Hermès, Nvidia ou AMD…), mises à jour automatiquement. Elles sont reliées depuis les fiches, avec une page « Comparer » dans le menu.
- **Image de partage par titre** : partager la page d'un titre affiche maintenant sa propre carte (prix, variation, mini-courbe, agitation prévue, avis des IA).
- **Accueil** : « Ce que le radar prévoit » remonte juste après la météo du marché. Le texte d'accueil dit ce que les IA prévoient le mieux (l'agitation, et la comparaison avec son marché). Dans « Chances de hausse », les titres avec un avis net passent en premier.
- **Corrections** :
  - « le 1 septembre » devient « le 1er septembre » ;
  - quand les IA n'ont pas d'avis net, la fiche, le résumé en 3 points et les pages Google (français et anglais) n'affichent plus en même temps « 58 chances sur 100 de monter ». Le chiffre brut est présenté comme tel ;
  - dans les alertes Telegram, les cryptos n'affichent plus le numéro interne de Yahoo (TON-USD au lieu de TON11419-USD).

## Version 31 : de nouvelles façons de prévoir, testées chaque soir

- **IA « classement »** : au lieu de deviner « monte / baisse », elle apprend à classer les titres du plus prometteur au moins prometteur. C'est souvent plus stable en bourse.
- **IA « par ambiance »** : une IA pour les marchés calmes, une autre pour les marchés nerveux (selon le VIX).
- **Nouveaux indicateurs** :
  - l'élan ajusté au risque (hausse divisée par l'agitation) ;
  - le rang de chaque titre dans sa famille (actions ou cryptos).
- **IA n°2 plus sobre** : une version avec moins d'indicateurs est essayée, et gardée seulement si elle fait mieux.
- **Prévision « mieux que son marché »** : la version classement est essayée et gardée seulement si elle fait mieux.
- **Journal du ton des actus** : chaque jour, il est enregistré pour qu'on puisse vérifier plus tard s'il aide vraiment.
- **Entraînement de la nuit** : il explore aussi ces nouvelles options. Le dimanche, il teste en plus un univers d'apprentissage élargi (environ 80 titres de plus).
- **Site** : une carte « Les façons de prévoir testées » montre honnêtement le score de chaque recette.
- **Règle d'or inchangée** : une nouveauté n'est adoptée que si elle prouve qu'elle fait mieux sur les vraies données. Sinon, l'ancienne recette reste.

## Version 30 : finitions graphiques

- **Logo radar dans l'en-tête**, le même dessin que l'icône de l'onglet. Il est masqué sur les très petits écrans.
- **Mini-courbes plus lisibles** : une aire légère sous la courbe et un point final bien détaché.
- **Carte des chances et des risques** : les quatre coins sont expliqués en mots (« Plus de chances, et calme »…), une vraie légende dessinée montre point plein / rond vide, et le point survolé est mis en évidence.
- **Arène** : une ligne pointillée marque le prix du jour mystère, et une étiquette affiche le résultat final (« +9,0 % ») au bout de la courbe.
- **Fiche** : la ligne de confiance ne commence plus par un « · » orphelin.
- **Signal technique** : une bulle d'aide explique qu'il est indépendant de l'avis des IA.
- **Corrections** :
  - en mode simple, les prévisions prennent toute la largeur ;
  - dans l'agenda, les dates ne se coupent plus en deux ;
  - sur mobile, le nom du site ne passe plus à la ligne.

## Version 29 : l'IA apprend toute seule, chaque nuit

- **Entraînement automatique** (nouvelle tâche GitHub « Entraînement automatique de l'IA ») : chaque nuit à 2 h 40 UTC, un entraînement « rapide » tourne sur GitHub avec les vrais cours ; le dimanche, c'est un entraînement « normal », avec l'examen des crises et des horizons.
  - La recherche est guidée par la mémoire de tous les essais passés, et la mémoire grandit chaque nuit.
  - Une nouvelle recette n'est adoptée que si elle fait mieux de façon prouvée. Dans ce cas, le site est mis à jour tout de suite.
  - Tu n'as rien à faire. Tu peux toujours lancer `entrainement_ia.bat` sur ton PC en plus ; les deux mémoires sont fusionnées.
- **Plus aucune connaissance perdue.** La mise à jour du soir fusionne maintenant ce qu'elle enregistre avec ce que les entraînements ont appris entre-temps, au lieu de l'écraser.
- **Surveillance qui répare toute seule** (toutes les 6 h) :
  - si le site n'a pas été mis à jour depuis 6 h, la mise à jour est relancée ;
  - après 26 h, GitHub t'envoie aussi un e-mail ;
  - si l'IA n'a pas été entraînée depuis 3 jours, l'entraînement est relancé.
- **Robustesse.** Une mise à jour interrompue au milieu d'un envoi ne bloque plus les suivantes.

## Version 28 : revue complète du site

**Corrections**
- **Accueil.** Sous le graphique du jour, il n'y a plus qu'un résumé en 3 points et un lien vers la fiche, au lieu de tout répéter (3 500 px de moins sur mobile).
- **Fiche.** L'agitation prévue n'apparaît plus deux fois. Sa fiabilité est donnée dans le résumé en 3 points.
- **Mini-robots.** Les cartes sont plus compactes : un verdict clair, les signaux du jour, et « Comment il raisonne » qui se déplie. Une phrase trop affirmative sur les fonds professionnels a été corrigée.
- **Arène.** Une invitation remplace le grand cadre vide avant la première partie.
- **Pourcentages.** Ils ne passent plus à la ligne dans les listes sur mobile.

**Ajouts**
- **Page publique « Les mini-robots »** (robots.html). On y trouve leurs règles, leur vrai palmarès et leurs signaux du jour, avec des liens vers chaque titre. Elle est mise à jour chaque jour, ajoutée au plan du site et reliée depuis toutes les pages.
- **Bouton « haut de page »** quand on descend loin dans la page, surtout utile sur mobile.
- **Touche « / »** sur ordinateur, pour aller directement à la recherche.

## Version 27 : l'IA dit ce qu'elle sait vraiment faire

Cette version part des **vrais résultats** du site en ligne, qui montrent trois choses :
- Pour deviner si un prix va monter, les IA sont à peine meilleures que le hasard.
- Pour dire si un titre fera mieux que son marché, elles sont un peu meilleures.
- Pour prévoir l'agitation (de combien un prix va bouger), elles sont nettement meilleures.

Le site s'organise maintenant autour de ça :
- **Résumé en 3 points sur chaque fiche** : agitation prévue, face à son marché, sens du prix. Chaque point affiche sa fiabilité réelle (« juste X fois sur 100, hasard : Y »).
- **« Pas d'avis » par marché.** Si, sur un marché (par exemple les cryptos), même les avis tranchés n'ont pas fait mieux que « toujours la même réponse », le site ne donne plus d'avis de direction sur ce marché, et il explique pourquoi.
- **« Pas d'avis net » aussi pour la comparaison avec le marché**, calculé de la même façon.
- **Classement par défaut** : le site ouvre sur la compétence la plus fiable des IA.
- **Deux nouvelles recettes testées chaque soir** : indicateurs de base + avis des robots, et indicateurs de base + économie. Elles ne sont adoptées que si elles font mieux de façon prouvée.
- **Entraînement.** Le résultat est maintenant **toujours enregistré sur ton PC**, même si tu fermes la fenêtre ou choisis « Ne rien envoyer ». La prochaine mise en ligne l'envoie automatiquement. Avant, tes entraînements n'arrivaient jamais sur le site.
- **Corrections.**
  - Les numéros internes de Yahoo n'apparaissent plus (« TON-USD » au lieu de « TON11419-USD »).
  - La confiance affichée est toujours « faible » quand il n'y a pas d'avis net.
  - Les pages Google ont une question « va-t-il faire mieux que son marché ? ».

## Version 26 : l'Arène, les mini-robots, plus de cryptos

- **Avertissement d'entrée.** Une fenêtre claire au premier passage résume ce qu'il faut savoir : rien n'est sûr, ce ne sont pas des conseils, on peut perdre de l'argent.
- **L'Arène** (anciennement « Remonte le temps ») :
  - deux modes, partie libre et défi du jour (5 manches, le même pour tout le monde, score à copier et partager) ;
  - des points (+10 si tu as raison, +5 de bonus si tu bats l'IA, −3 si tu demandes son avis avant de répondre) ;
  - des séries, 6 badges et un tableau de bord.

  Il n'y a jamais d'argent en jeu. Le mode expert n'a volontairement pas été transformé en casino : mélanger Bourse et jeux d'argent pousse à parier.
- **Les mini-robots.** 9 stratégies classiques avec des règles fixes : suiveur de tendance, chasseur de rebonds (RSI), momentum 6 mois, cassure des « Turtle traders », MACD, Bollinger, le prudent, et pour les cryptos l'horloge du halving et le contrarien de la peur. Pour chacun, le site montre :
  - ses signaux du jour ;
  - son vrai palmarès sur tout l'historique, comparé à « toujours acheter ».

  Chaque fiche affiche aussi leurs votes. L'IA reçoit leur avis moyen comme indicateur, et ne s'en sert que s'il l'aide de façon prouvée.
- **31 cryptos au lieu de 16**, avec le prix en direct via Binance (Toncoin, Shiba Inu, Uniswap, Sui, Aptos, Pepe…).
- **Carte des chances et des risques.** C'est un nouveau graphique interactif : chaque titre placé selon ses chances de hausse et son agitation prévue, avec un filtre par marché, une info-bulle et un clic pour ouvrir la fiche. Il est utilisable au clavier.
- **État des marchés en direct** (Paris, Francfort, New York ouverts ou fermés, cryptos 24 h/24) et **agenda des résultats d'entreprises** des 30 prochains jours.
- **Corrections.**
  - Les titres aux cours figés (crypto abandonnée, homonyme sur Yahoo) ne reçoivent plus de prévision.
  - Les très petits prix (SHIB, PEPE) ne s'affichent plus en « 1.2e-05 » sur les pages Google.
  - Une phrase trop flatteuse de la FAQ a été corrigée.

## Version 25 : des pages plus riches pour Google

- **Pages de chaque titre plus complètes, avec un contenu propre à chacune** (environ 650 à 800 mots au lieu de 450). Elles contiennent maintenant :
  - les performances passées ;
  - l'entreprise en chiffres (capitalisation, PER, marges, dette, dividende) ;
  - le palmarès réel des IA sur ce titre ;
  - des questions fréquentes, celles que les gens tapent vraiment (« LVMH va-t-il monter ? », « Faut-il acheter… ? », « Quand LVMH publie-t-il ses résultats ? »), avec des réponses honnêtes tirées des chiffres du jour ;
  - des liens vers les titres du même marché.
- **5 pages par marché**, qui visent des recherches plus larges : actions françaises (CAC 40), actions européennes, actions américaines, cryptomonnaies, ETF et indices. Chacune a son tableau du jour (cours, chances de hausse, agitation prévue).
- **Fil d'Ariane et données structurées** (BreadcrumbList, FAQPage) : Google comprend mieux l'organisation du site.
- Les nouvelles pages sont ajoutées automatiquement au plan du site (sitemap) et reliées depuis l'accueil.

## Être trouvé sur Google : `google.bat`

Double-clique sur `google.bat` : il te guide pas à pas pour inscrire le site sur Google Search Console. Il ouvre la page, tu colles le code, il l'ajoute au site et republie, puis il te dit quoi valider. Compte 5 minutes.

## Mettre à jour en un clic (version 24)

1. Télécharge le nouveau `radar_bourse_mise_a_jour.zip`. Laisse-le dans Téléchargements, inutile de le dézipper.
2. Double-clique sur `mettre_a_jour.bat`, dans ton dossier Radar Bourse habituel.

Le script trouve le zip, remplace le code par la nouvelle version, puis met le site en ligne avec tes réponses habituelles. Il ne touche jamais :
- à l'historique ;
- aux connaissances de l'IA ;
- à tes réglages.

Il renomme ensuite le zip en « …_installe_… », pour ne pas le réinstaller par erreur.

## Version 24 : l'IA garde tout ce qu'elle apprend, crises et jeu

- **Les connaissances de l'IA ne se perdent plus.** Avant, `mettre_en_ligne` remplaçait le dossier `historique/` de ton PC par la version en ligne. La mémoire des essais d'entraînement (et une recette non envoyée) pouvaient être écrasées. Maintenant les deux versions sont **fusionnées** : on garde l'évaluation la plus récente du site ET les connaissances les plus récentes de l'IA. Pareil quand l'entraînement envoie son résultat : plus de conflit possible avec la mise à jour du soir.
- **Examen des crises** (entraînement Normal et Expert). L'IA rejoue le krach de 2008, la crise de l'euro, la Chine 2015, le krach crypto 2018, le Covid et la hausse des taux 2022. Elle rejoue aussi des périodes **tirées au hasard**, différentes à chaque fois. Pour chacune, elle n'apprend que sur ce qui précède. Le site montre la comparaison « en crise / en temps ordinaire ». Quand la peur des marchés est forte (VIX ≥ 30), le résumé du jour prévient.
- **Jeu « Remonte le temps ».** Un moment du passé est tiré au hasard. Le graphique s'arrête ce jour-là, tu devines la suite face à l'IA, puis on révèle le titre, la date et le résultat. L'IA n'avait jamais vu ces périodes. Le score se garde dans ton navigateur.
- **Plus de pourcentages par IA sur le site.** Seule la décision commune des deux IA est affichée.
- **Pages Google** : les titres contiennent maintenant « cours, analyse et prévision », comme les recherches des gens.

## Version 23 : confiance claire, nouveaux classements, corrections

- **Une seule échelle de confiance** (faible / moyenne / forte), avec pour chaque niveau ce qu'il a vraiment donné sur des années jamais vues. Elle apparaît dans le tableau (petites barres) et sur chaque fiche.
- **Palmarès sur chaque fiche.** « Sur ce titre, les IA ont vu juste X fois sur Y », dès que 5 prévisions ont été vérifiées.
- **Trois classements** dans « Ce que le radar prévoit » : chances de hausse, mieux que leur marché, les plus calmes.
- **Agitation prévue dans le tableau**, colonne Risque (triable).
- **Résumé du jour plus honnête.** Il parle aussi des titres sans avis net et des titres plus agités que d'habitude.
- **Pages Google et version anglaise** : elles affichent aussi « pas d'avis net », l'agitation et les raisons de l'avis. Les titres hésitants ne sont plus mis en avant dans les tops ni dans les alertes Telegram.
- **Entraînement.** Il est impossible de lancer deux entraînements en même temps (message clair). Le nouvel « examen des horizons » (modes Normal et Expert) dit à quelle échéance l'IA est la plus fiable : 1 semaine, 1 mois ou 3 mois.
- **Bilan privé** (`mon_bilan_ia.bat`). Il donne le taux de réussite par niveau de confiance, et vérifie si l'agitation prévue a été tenue.
- **Corrections.**
  - Un « signal fort » ne peut plus apparaître sur un avis jugé non fiable.
  - En mode simple, la liste des prévisions n'est plus coincée dans une demi-largeur.
  - Le nom et le code des titres ne sont plus collés dans la liste.
  - Une variable inutilisée a été retirée du script de mise en ligne.

## Version 22 : une IA plus juste et plus lisible

- **Agitation prévue.** Une IA prévoit de combien chaque titre risque de bouger le mois prochain (par exemple « ±9 %, comme d'habitude »). C'est beaucoup plus prévisible que la direction. Elle n'est utilisée que si elle bat la méthode naïve de façon prouvée ; sinon le site prend la méthode naïve et le dit.
- **Pourquoi cet avis ?** Chaque fiche montre les 3 éléments qui ont le plus pesé dans l'avis des deux IA (tendance de fond, nervosité du marché, règle du manuel…), dans quel sens et de combien. Ce sont les raisons du calcul, mesurées, pas inventées.
- **Savoir dire « je ne sais pas ».** Chaque soir, on mesure à partir de quel écart à 50 % les avis ont vraiment été plus justes que le hasard. En dessous, le site affiche « pas d'avis net » au lieu de faire semblant.
- Deux nouvelles cartes dans « Fiabilité » montrent ces mesures, avec leurs marges d'erreur.

## Entraînement intelligent (version 21)

- **Recherche guidée.** L'entraînement dessine une « carte » à partir de tous ses essais, passés et présents, pour prévoir quels réglages ont le plus de chances de faire mieux. Il teste ceux-là en priorité. Un essai sur quatre reste une idée neuve tirée au hasard, pour ne pas tourner en rond.
- **Pas de questions en double.** Les réglages identiques ou trop proches d'un essai déjà fait sont écartés.
- **Notes remises à jour.** Les meilleurs essais des séances passées sont rejoués sur les données du jour. Une vieille note n'est jamais comparée telle quelle à une note d'aujourd'hui.
- **Bilan de chaque séance.** Même quand l'IA du site ne change pas, l'entraînement dit ce qu'il a appris : réglages mémorisés, anciens réglages revérifiés, familles de réglages qui marchent le mieux. Le rapport contient une section « Recherche intelligente ».

## Ton bilan privé : combien de fois les IA ont eu raison

Double-clique sur `mon_bilan_ia.bat`. Le script récupère les prévisions que le site enregistre chaque soir sur GitHub.
Il télécharge ensuite les cours pour vérifier chacune d'elles un mois plus tard, puis ouvre une page dans ton navigateur :
- Le nombre de fois où les IA ont eu raison (« X fois sur Y »), avec sa marge d'erreur et un verdict honnête.
- La comparaison avec la stratégie paresseuse, qui parie toujours sur le sens le plus fréquent.
- L'évolution : 7 derniers jours, 30 derniers jours, mois par mois.
- Les cas où on peut lui faire confiance : IA sûre d'elle ou hésitante, deux IA d'accord ou non, signaux forts, achats et ventes.
- Les résultats par marché, les titres où elle réussit et ceux où elle rate, ses plus beaux coups et ses pires erreurs.
- L'évolution de tes bilans successifs.

Ce rapport est **privé**. Il est créé dans le dossier `rapports/` de ton PC, qui n'est jamais envoyé sur GitHub ni sur le site.
Les premiers résultats arrivent environ un mois après la mise en ligne, le temps que les premières prévisions puissent être vérifiées.

## Nouveautés de la version 20 : un site plus soigné

- Nouvelle typographie : titres en Newsreader (police éditoriale), textes en IBM Plex. Fini les petites étiquettes en MAJUSCULES.
- En haut de la page, « Aujourd'hui en bref » : un court texte écrit automatiquement à partir des chiffres du jour (humeur des indices, avis des deux IA, rappel de leur taux de réussite réel).
- Nouvelle section « Nos engagements » : on montre nos erreurs, rien à vendre, on explique tout, contact par la page GitHub du projet (aucune identité publiée).
- Pied de page rangé en colonnes : pages du site, informations légales, avertissement.

## Nouveautés de la version 19 : les techniques des professionnels

Personne n'est « imbattable » en Bourse (les meilleurs fonds ont raison autour de 52 à 55 % du temps), mais
voici ce que les gérants quantitatifs utilisent vraiment pour être plus précis, et que les IA ont appris :
- **Classements entre titres** : chaque règle du manuel est aussi utilisée en rang du jour (« ce titre fait
  partie des 10 % au meilleur momentum »), comparable d'une époque à l'autre.
- **Santé du marché entier** : part des titres en tendance haussière (« largeur ») et écart entre gagnants
  et perdants (« dispersion »), recalculés chaque jour.
- **Structure de la peur** : VIX comparé au VIX à 3 mois (panique immédiate ou pas).
- **Mémoire qui s'estompe** : l'entraînement teste si les années récentes doivent compter davantage.
- **Comité des meilleures recettes** : à l'examen final, la moyenne des 3 meilleures recettes est jugée
  aussi ; si elle gagne de façon prouvée, le site l'utilise.

## Nouveautés de la version 18 : deux IA expertes qui décident ensemble

- **Les deux IA connaissent toutes les techniques** : l'IA n°1 est une spécialiste (les indicateurs qui ont
  fait leurs preuves), l'IA n°2 utilise TOUT : indicateurs techniques, économie et les 23 règles du manuel.
- **Décision commune apprise** : chaque soir, le radar teste si une décision « apprise » (combien faire
  confiance à chacune, comment réagir quand elles se contredisent) fait mieux qu'une simple moyenne, sur des
  années jamais vues. Elle n'est utilisée que si c'est le cas. La fiche de chaque titre montre l'avis de
  chaque IA et la décision commune.
- **Tous les cours depuis le début** : jusqu'à 25 ans d'historique, relus à chaque mise à jour (toutes les
  heures). Grâce à la **mise à jour express**, seul le dernier mois est téléchargé puis collé à l'historique
  en mémoire (tout est retéléchargé si un dividende ou une division d'actions a modifié les anciens prix).
- **Apprendre de ses erreurs** : quand au moins 300 prévisions publiées ont été vérifiées, les vraies erreurs
  recalent la confiance des IA (seulement pour les rendre plus prudentes, jamais plus sûres d'elles).
  L'entraînement sur PC analyse aussi où l'IA se trompe le plus (par marché, par niveau de confiance).
- **Plus rapide** : tests sur un jour sur deux, forêt d'arbres 2 à 3 fois plus rapide, entraînement sur PC
  avec choix de durée et mémoire de ses essais.

## Le manuel de Bourse de l'IA (bourse_bot/connaissances.py)

L'IA a reçu 23 règles de Bourse étudiées par des chercheurs en finance, chacune avec sa source :
momentum (3, 6, 12 mois), retournement à court et à long terme, proximité du plus haut sur un an, cassure
du plus haut, croisements de moyennes mobiles, faible volatilité, volatilité propre au titre, pari contre le
bêta, bêta de baisse, effet « ticket de loterie », asymétrie des rendements, prime d'illiquidité, régularité
de la hausse (« frog in the pan »), momentum des nuits, suivi de tendance, prime des volumes, « Sell in May »,
effet janvier, retour vers la moyenne, momentum face au marché, momentum des cryptos, et le cycle du halving
Bitcoin (croyance populaire, testée elle aussi). Chaque règle a
une ou plusieurs versions (ex : momentum sur 3, 6 ou 12 mois) et sa source.

L'IA ne les croit pas sur parole : à chaque entraînement, elle vérifie chaque règle sur deux périodes
jamais vues, garde la meilleure version de celles qui aident vraiment, et construit une IA « indicateurs
de base + connaissances prouvées » qui doit ensuite gagner l'examen final. Le verdict est publié sur la
page **« Ce que sait l'IA »** du site (`connaissances.html`).

**Ajouter une connaissance** : ouvre `bourse_bot/connaissances.py`, copie un bloc de la liste `REGLES`,
change la clé, le nom, l'idée, la source et le calcul. Au prochain entraînement, l'IA la testera seule.

## Entraînement approfondi de l'IA (sur ton PC)

Double-clique sur **`entrainement_ia.bat`** : une fenêtre te demande la durée, **Rapide** (≈ 20 min),
**Normal** (≈ 50 min) ou **Expert** (≈ 2 h 30). `entrainement_ia_complet.bat` lance directement le mode
Expert. Pendant la recherche, l'IA garde 1 jour sur 2 ou 3 (deux jours voisins ont presque le même
résultat à un mois) : chaque essai va deux à trois fois plus vite, et l'examen final utilise tous les jours.
Elle **se souvient de ses essais** d'un entraînement à l'autre (`historique/essais_ia.json`) : la moitié
de ses essais améliore ses meilleures idées passées, l'autre moitié explore des idées nouvelles.
La fenêtre affiche ensuite :
- la **progression** en % et le temps restant ;
- une **jauge « ce que l'IA a appris »**, de « hasard » à « exceptionnel », avec l'IA du site et le
  résultat de l'examen final ;
- le **journal** de tout ce que fait l'IA ;
- un bouton **Arrêter** (ou la croix de la fenêtre) : l'IA passe alors l'examen final avec ce
  qu'elle a déjà appris, puis te propose de **mettre à jour le site**, suit la publication sur GitHub
  et **analyse le site en ligne** pour vérifier qu'il fonctionne.

Ce qu'elle étudie : jusqu'à 20 ans d'historique sur près de 300 actions, ETF et cryptos, plus des
données économiques (VIX, taux, courbe des taux, dollar, or, pétrole, cuivre, prime de risque du crédit,
tension financière, chômage), chaque chiffre décalé de son délai de publication.

**Protections contre la chance** (pour qu'elle apprenne des choses vraies, pas des coïncidences) :
1. les années les plus récentes sont **mises sous clé** : toute la recherche se fait sans elles, elles ne
   servent qu'une fois, pour l'examen final ;
2. chaque réglage est testé sur des années **jamais vues**, avec un mois de pause entre apprentissage et
   test pour que rien du futur ne fuite ;
3. un indicateur n'est gardé que s'il aide sur **deux périodes différentes** ;
4. l'IA du site n'est remplacée que si la nouvelle fait mieux **de façon prouvée (95 %)** ET **sur chaque
   moitié** de l'examen final ;
5. le rapport affiche l'« écart d'optimisme » entre la recherche et l'examen final.

Si l'entraînement n'apporte pas de progrès prouvé, l'IA du site est simplement confirmée : c'est le
résultat le plus fréquent, et c'est normal.

## Nouveautés de la version 14 (fiabilité et clarté)

- **Deux IA qui se vérifient** : IA n°1 (gradient boosting + régression) et IA n°2 (forêt d'arbres),
  construites différemment. Le site affiche si elles sont d'accord ; un signal fort exige leur accord.
  Sur l'historique, leurs désaccords ne font pas mieux que le hasard : le radar le dit au lieu de trancher.
- **Champion / challenger** : chaque soir, plusieurs méthodes sont comparées, mais la méthode en place
  n'est remplacée que si une autre fait mieux de façon prouvée (bootstrap par mois, 95 %).
- **Contrôles avant chaque publication** (probabilités valides et variées, fourchettes cohérentes, pas de
  saut brutal) : si un contrôle important échoue, rien n'est publié et l'ancienne version reste en ligne.
- **Statistiques honnêtes** : marges d'erreur calculées en tirant des mois entiers (sinon on se croit plus
  précis qu'on ne l'est), score de Brier, verdict « prouvé / possible / aucun ».
- **Actualités en garde-fou** : un signal fort est suspendu si les actus récentes sont nettement négatives,
  et une contradiction entre l'IA et l'actu est signalée (elles n'entrent pas dans la probabilité, faute
  d'historique pour mesurer leur effet).
- **Pour les débutants** : « Par où commencer », boutons « ? » qui expliquent chaque mot, grille de
  100 points (« sur 100 situations comme celle-ci, 56 ont monté »), langage simple partout.
- **Accessibilité** : taille du texte, contraste renforcé, texte aéré, sans animation (bouton « AA »).
- **Mode scénarios extrêmes** : montre les cas à 1 chance sur 20 dans les deux sens, après une
  confirmation explicite (3 cases) à chaque activation.
- **Mises à jour toutes les heures, 7 jours sur 7**, et les fourchettes suivent le prix en direct.

## Nouveautés de la version 13

- **Menu fixe** en haut (Prévisions, Simulation, Portefeuille, Fiabilité…) et **recherche** : tape
  « Apple » ou « BTC » et la fiche s'ouvre. Sur téléphone, l'en-tête se replie quand on descend.
- **Mode Simple / Expert** : le mode simple (par défaut) cache les indicateurs techniques et montre une
  courbe au lieu des bougies ; le mode expert affiche tout.
- **« Mieux que son marché ? »** : un second modèle estime la probabilité qu'un titre fasse mieux que
  son indice (CAC 40, Euro Stoxx 50, S&P 500 ou Bitcoin). Sa fiabilité est mesurée et affichée à part.
- **Fourchettes élargies de 30 %** (règle de prudence) quand une entreprise publie ses résultats avant
  l'échéance.
- **Plus de titres** : 16 grandes actions européennes (SAP, ASML, Ferrari…), 6 cryptos de plus,
  des ETF thématiques (or, semi-conducteurs, énergie propre, robotique et IA, pétrole) et l'Euro Stoxx 50.
- **Page « Résultats réels »** (`resultats.html`) : chaque prévision vérifiée après coup, mois par mois,
  par type de titre, fourchettes, signaux forts, avec un verdict honnête.
- **Image du jour** (`image-du-jour.png`, format portrait) prête à poster sur Instagram, TikTok, X.
- **Version anglaise** (`en/`) : une page par titre pour le référencement international.
- **Comparer deux titres** : courbes base 100 et tableau côte à côte.
- **Sauvegarde dans un fichier** du portefeuille virtuel, des favoris et des paris (pour changer d'appareil).
- **Alertes favoris** : en revenant, le visiteur voit ce qui a changé sur ses favoris.
- **Accessibilité** : contrastes conformes WCAG AA (thème clair et sombre), navigation au clavier,
  lien « Aller au contenu », fenêtres qui gardent le focus.
- **Nom de domaine** (facultatif) : double-clique sur `nom_de_domaine.bat`.

## Statistiques de visites (visibles par toi seule)

Le site peut compter ses visiteurs avec **GoatCounter** : gratuit pour un usage non commercial,
sans cookie, sans pistage. Le script `mettre_en_ligne.bat` (étape 9) ou `statistiques.bat` te guide.
Ton tableau de bord privé montre : visiteurs par jour, pages et fiches les plus vues, provenance
(Google, Reddit…), pays et type d'appareil. Le site n'a pas de comptes utilisateurs : on compte des
**visites**, pas des personnes « connectées ».

## Visibilité

- **Le point du jour** : chaque soir, une page « Bourse du 21 octobre : ce qu'il faut retenir » est
  rédigée automatiquement et archivée (`point.html`). Du contenu frais tous les jours, idéal pour Google.
- **FAQ** sur la page d'accueil, avec les données structurées que Google affiche dans ses résultats.
- **IndexNow** : chaque soir, les nouvelles pages sont signalées à Bing et Yandex.
- Voir **`PROMOTION.md`** pour les textes prêts à publier (Reddit, TikTok, Discord).

## Fiabilité et surveillance

- L'IA apprend sur **10 ans d'historique** et sur **~110 titres** (dont une cinquantaine utilisés
  uniquement pour l'apprentissage) : plus de situations vues, moins de pièges du hasard.
- **Contrôle qualité** de chaque titre à chaque mise à jour (fraîcheur, trous, sauts anormaux,
  comparaison Yahoo / Binance pour les cryptos). Un titre douteux est exclu des signaux forts.
- Le soir, le radar **teste 3 façons de prévoir** (modèle unique avec tous les
  indicateurs, modèle unique avec les indicateurs de base, un modèle par marché) sur des périodes
  jamais vues, et garde la meilleure. Le résultat est affiché dans « Peut-on lui faire confiance ? ».
- **Sources de secours** si Yahoo ne répond pas : Binance pour les cryptos, Stooq pour le reste.
- **Surveillance** : chaque matin, une tâche vérifie que le site a été mis à jour ; sinon GitHub
  t'envoie un e-mail.
- Les titres « en tendance » sont filtrés (pas de petites valeurs ni de micro-cryptos, souvent manipulées).

## Indicateurs utilisés (et ceux volontairement écartés)

**Utilisés par le modèle** (leur effet est mesuré par la validation walk-forward) : moyennes mobiles
simples et exponentielles (EMA 9/20/50/200), RSI et ses divergences, MACD, ADX, Bollinger (et squeeze),
ATR, stochastique, Ichimoku, Supertrend, Aroon, canal de Donchian, MFI, Chaikin Money Flow, OBV,
VWAP 20 séances, force relative, supports et résistances, figures de chandeliers japonais (affichées),
et le contexte : VIX, taux 10 ans US, dollar, or, Fear & Greed crypto.

**Affichés mais hors du modèle** (pas d'historique gratuit pour mesurer leur effet) : actualités et
leur tonalité, données fondamentales (PER, PEG, marges, ROE, dette, dividende, free cash-flow).

**Écartés** : données on-chain avancées (MVRV, SOPR…), options (gamma, max pain), futures
(funding, liquidations), carnet d'ordres et flux institutionnels (payants ou réservés aux pros) ;
Smart Money Concepts et Wyckoff (interprétations subjectives, impossibles à tester proprement) ;
les « 100 indicateurs » : la plupart se recoupent, et en empiler davantage rend un modèle moins
fiable, pas plus (il apprend le bruit du passé).

## Être trouvé sur Google et partagé

Le site génère automatiquement tout ce qu'il faut pour le référencement :
- **une page par titre** (`titres/lvmh…`), lisible par Google sans JavaScript, avec un titre et une
  description qui changent chaque jour (« LVMH (MC.PA) : analyse et prévision à un mois ») ;
- **un glossaire** des indicateurs (RSI, MACD, PER…), des pages très recherchées ;
- `sitemap.xml`, `robots.txt`, balises Open Graph / Twitter, données structurées, adresse canonique ;
- **une image de partage** : quand quelqu'un colle le lien dans WhatsApp, Discord, X ou Snapchat,
  une jolie carte s'affiche ;
- un **manifeste** : sur téléphone, « Ajouter à l'écran d'accueil » installe le site comme une appli.

**Pour accélérer l'arrivée sur Google (10 minutes, une seule fois) :**
1. Va sur https://search.google.com/search-console et ajoute ta propriété « Préfixe de l'URL » avec
   l'adresse de ton site.
2. Choisis la méthode « Balise HTML » et copie uniquement le code entre `content="` et `"`.
3. Sur GitHub : Settings → Secrets and variables → Actions → onglet **Variables** → New variable,
   nom `GOOGLE_SITE_VERIFICATION`, valeur : ce code. Relance la mise à jour (onglet Actions).
4. Dans Search Console, clique « Valider », puis menu « Sitemaps » : ajoute `sitemap.xml`.

## Sécurité

- **Politique de sécurité du contenu (CSP)** : la page ne peut charger des scripts que depuis le site
  lui-même et ne peut se connecter qu'aux services de cours (Binance, Finnhub). Un script injecté
  depuis ailleurs serait bloqué par le navigateur.
- **Bibliothèque graphique hébergée sur le site** (plus de dépendance à un CDN externe).
- **Toutes les données affichées sont échappées** (titres d'actus, noms…) et seuls les liens
  `http(s)` sont acceptés, ouverts sans transmettre d'informations au site visé.
- **Anti-cadre** : le site refuse de s'afficher à l'intérieur d'un autre site.
- **Robot GitHub à droits minimaux** : aucun droit par défaut, chaque tâche reçoit uniquement ce
  dont elle a besoin. **Dependabot** propose chaque mois les mises à jour de sécurité des outils.
- **Clé Finnhub** : elle reste visible dans la page (inévitable pour du direct sans serveur). Elle ne
  donne accès qu'à des données publiques gratuites ; utilise un compte Finnhub dédié au projet et
  régénère la clé sur finnhub.io si tu vois un usage anormal.

## Mentions légales

Avant toute mise en ligne, renseigne ton nom ou pseudo et un e-mail de contact à la fin de
`bourse_bot/config.py`. Le site affiche un avertissement au premier passage, et propose les pages
Avertissement sur les risques, Conditions d'utilisation, Mentions légales et Confidentialité.

## Personnaliser

Tout se règle dans `bourse_bot/config.py` : listes de titres, horizon de prédiction, frais.

## Un problème ?

- **« python n'est pas reconnu »** : réinstalle Python en cochant « Add Python to PATH ».
- **Beaucoup de titres ignorés** : Yahoo bloque parfois temporairement. Attends quelques minutes et relance.
- **Autre erreur** : copie le message rouge complet, il indique le fichier et la ligne en cause.

- **Version 37** : le site n'affiche plus « Plutôt à la baisse » si les avis « baisse » de l'IA n'ont pas été justes plus d'une fois sur deux sur les années testées (ton test : 45,8 %). À la place : « Pas d'avis net ».
- **Version 38** : 101 guides (débuter en bourse, petit budget, argent facile, arnaques, trading, crypto, ETF, dividendes, PER…) avec une page « Guides », un lien dans le menu, et les chiffres du jour (agitation, risque de chute) quand c'est utile. Ils sont ajoutés automatiquement au sitemap.
- **Version 39** : jusqu'à 450 duels « X ou Y ? » (avant : 47), créés automatiquement entre actions du même marché et du même secteur, et entre les 14 plus grosses cryptos. Chaque duel affiche les vrais chiffres du jour.
- **Version 39 (suite)** : 20 classements par marché (actions françaises, européennes ou américaines à fort dividende, calmes, agitées, à risque de chute, PER bas, mieux que leur indice) + cryptos calmes et à risque de chute + une page par secteur (santé, énergie, technologie…).
- **Version 40** : la Sélection IA du mois écarte le quart des candidats au plus fort risque de chute prévu (la prévision la plus fiable du radar).
- **Version 41 (corrections)** : liens « Comparer » des fiches réparés (plus de 400 liens cassés depuis les duels automatiques), liens du glossaire PER réparés, lien « La semaine en Bourse » affiché seulement s'il existe, page Sélection IA toujours présente, titres et descriptions trop longs raccourcis pour Google, phrase « le radar voit X non disponible » corrigée, guides sans lien vers un classement absent.
- **Kit de campagne** : KIT_CAMPAGNE.md (calendrier de 14 jours, posts Reddit/Discord/Show HN prêts à copier, 4 scripts de vidéos courtes, réponses aux commentaires).
- **Version 42 (balises)** : données structurées ItemList + fil d'Ariane sur les classements, les pages secteurs, la page Guides et le hub des classements ; fil d'Ariane sur les 450 duels ; description anglaise raccourcie. 946 blocs de données structurées vérifiés sans erreur.
- **Version 43 (test de l'IA plus dur)** : nouvel « examen final » dans tester_ia : une méthode ne réussit que si elle bat « toujours hausse » 1) de façon sûre même en comptant toutes les méthodes essayées, 2) sur la majorité des années, 3) sur les 24 derniers mois ; et le test montre de combien le score sur 5000 varie d'un tirage à l'autre (30 tirages).
- **Version 44** : l'avertissement d'ouverture a un 4e point « Nous ne sommes pas responsables » (pertes, erreurs ou retards de données, décisions ; réservé aux majeurs) et renvoie à l'article 10 des conditions. Il réapparaît une fois chez tous les visiteurs.
- **Version 45** : Toncoin réparé à la source (Yahoo ne renvoie plus que le jour même : nouveau secours CryptoCompare après Binance, téléchargement via « requests » pour éviter les erreurs de certificats sur Windows, et un fichier en cache presque vide n'est plus gardé). Test de l'IA : noms des méthodes complets dans l'examen final. Expérience sur ~200 000 cas réels (2005–2026) : aucune nouvelle méthode pour le sens du prix ne réussit l'examen final, la prévision n'est donc pas modifiée.
- **Version 46** : nouvel onglet « Risque de forte chute » dans les prévisions de l'accueil (la prévision la plus fiable du radar ; affiché seulement si elle a fait ses preuves) ; chiffres des listes de l'accueil qui ne se coupent plus en deux sur téléphone.
- **Version 47 (grande mise à jour)** : le site dans 14 langues (français, anglais, espagnol, allemand, italien, portugais, néerlandais, russe, turc, arabe, hindi, chinois, japonais, coréen) avec balises hreflang partout ; 95 guides traduits en anglais ; 15 nouvelles cryptos (Monero, Kaspa, Render, Bittensor, Quant, Tezos, EOS, Zcash, Dash, Ondo, Ethena, The Sandbox, Decentraland, Theta, Pudgy Penguins) ; suivi public du risque de chute (10 titres les plus et 10 les moins à risque chaque mois, résultat publié) ; calendrier des résultats des entreprises ; duels enrichis (risque de chute, « lequel va bouger le plus ? »). Environ 3 500 pages, vérifiées sans lien cassé.
- **Version 48** : agitation prévue sur une semaine (5 séances) — testée sur les vrais cours : plus proche de la réalité que « comme la semaine dernière » dans 57,7 % des 328 000 cas, et meilleure 24 années sur 24 ; affichée sur les fiches, dans un onglet « Agités cette semaine » de l'accueil, sur les pages de chaque langue, et vérifiable dans tester_ia (section 3 bis). 20 nouvelles cryptos (Optimism, Polygon, Stacks, Immutable, Lido, Fetch.ai, The Graph, Sei, Celestia, Jupiter, dogwifhat, Bonk, Floki, Worldcoin, Pyth, Starknet, Gala, Axie Infinity, Curve, THORChain), dont les cours viennent directement de Binance puis CryptoCompare (pas de Yahoo : symboles ambigus) — 66 cryptos en tout. Cours en direct : les cryptos absentes de Binance (Monero, Kaspa…) passent par CryptoCompare toutes les 30 s.
- **Version 49 (IA « pro » et surveillance)** : tester_ia affiche les notes des professionnels (score de Brier, écart entre probabilités annoncées et réelles) et garde l'historique de chaque test (rapports/historique_tests.csv) avec une alerte si une note baisse nettement. Le site prévient les visiteurs par un bandeau si les prévisions sont en retard ou si une source de données n'a pas répondu. Tests sur 515 000 cas réels : fourchettes (78,7 % tenues pour 80 % promis), risque de chute (écart 2,4 points) et agitation sont déjà calibrés au mieux — aucune des 9 variantes testées ne fait mieux, donc rien n'est changé. Audit : accessibilité sans défaut, affichage en moins d'une seconde sur téléphone en 4G lente, prix identiques sur 1 030 pages.
- **Version 50** : page « Fiche technique de l'IA » (résultats mesurés, données, méthode de test, limites, surveillance), mise à jour chaque soir avec les vrais chiffres ; chaque fiche de titre affiche si la promesse de la fourchette est tenue (années testées et conditions réelles) ; lien dans le menu et le pied de page ; affichage plus robuste si un chiffre du modèle manque.
- **Version 50 (balises)** : données structurées ajoutées — jeu de données (Dataset) pour le suivi du risque de chute, liste pour le calendrier des résultats, fil d'Ariane sur la fiche technique, les guides anglais et les pages des 12 autres langues. 3 694 blocs vérifiés sans erreur.
- **Version 51** : toutes les pages (fiches, guides, classements, comparaisons, 13 langues) ont la même identité que l'appli : en-tête avec logo, menu en pastilles (la rubrique en cours est marquée), mêmes polices, bouton clair/sombre ; le thème et les réglages de lecture choisis dans l'appli sont repris partout (plus de page blanche en mode sombre). Vraie page 404 au design du site. Balises : couleur de barre en clair et en sombre, color-scheme, og:locale:alternate ; titres trop longs raccourcis.
- **Version 51 (IA)** : le risque de forte chute regarde aussi le risque propre à chaque titre (volatilité hors marché, bêta, à-coups, liquidité). Testé sur des périodes jamais vues : meilleur sur les 5 marchés (note 0,754 contre 0,747 ; dans chaque marché 0,647 contre 0,637 ; les 10 % jugés les plus risqués chutent 2,1× plus souvent que d'habitude contre 1,9×). Des IA séparées cryptos / actions ont été testées : moins bonnes, écartées. Même ajout pour l'agitation à un mois (erreur médiane 23,9 % contre 24,2 %, mieux sur les 5 marchés) ; les autres variantes (IA séparées, cible relative, modèle plus fin) faisaient moins bien.
- **Version 52 (outils pour attirer du monde)** : section « Outils gratuits » — simulateur « Si j'avais investi… » sur les vrais cours (en une fois ou chaque mois), convertisseur crypto/actions ↔ euros/dollars (prix crypto en direct), calculateur d'intérêts composés (avec mode objectif), calcul de plus-value et flat tax 2026 (31,4 %). Versions anglaises du simulateur et du convertisseur. Chaque résultat a son lien à partager (WhatsApp, X…). Chaque fiche de titre affiche « 100 investis il y a un an vaudraient… » (vrais cours) avec la question dans la FAQ Google. Liens de partage sur toutes les pages (sans pisteur). Guide fiscalité mis à jour (31,4 % en 2026).
- **Version 52 (IA, tests honnêtes)** : fourchettes calées sur l'agitation prévue → pas mieux (plus larges, moins régulières), écarté ; agitation à une semaine par une vraie IA → 57,9 % contre 57,4 % mais une année perdue sur 18, gain trop faible : formule actuelle gardée. mettre_a_jour refuse un zip plus ancien que la version installée.
- **Version 53 (clarté et téléphone)** : accueil beaucoup plus court — les grandes sections sont repliées (titre + une phrase, bouton « Voir »), le choix est mémorisé, et un lien du menu ouvre la section visée ; « Tous les titres » affiche les 25 premiers puis « Afficher les N titres ». Fiche sur téléphone : boutons compacts sur une ligne (« Fermer » en premier), onglets avec repère de défilement, glisser vers la droite sur l'en-tête pour fermer, zones tactiles d'au moins 40 px. Texte d'accueil raccourci. « Face à le CAC 40 » corrigé en « Face au CAC 40 ».
- **Version 53 (référencement)** : images de partage dessinées pour chaque type de page (outils, guides, comparaisons, classements…) ; nouvelles pages Fonctionnalités, Simulateur boursier (10 000 € virtuels), À propos et Contact, avec données structurées (AboutPage, ContactPage, WebApplication, FAQ) ; liens dans le menu et le pied de page ; titre, description et mots-clés de l'accueil plus précis ; le pseudo n'apparaît plus dans les balises ni les mentions (éditeur : « Radar Bourse »).
- **Version 53 (test de l'IA)** : le rapport indique les marchés où le site n'affiche pas l'avis brut de l'IA (prudence par marché) et juge la calibration en tenant compte du hasard attendu sur 5000 cas.
- **Version 53 (suite)** : illustration en haut de l'accueil (radar, cours passés, fourchette prévue), dessinée en SVG aux couleurs du thème ; sur téléphone, le bandeau des marchés devient un carrousel qu'on fait glisser, qui défile seul toutes les 4 s (pause 10 s après un toucher, désactivé en mode « sans animation ») ; téléphone à l'horizontale : en-tête de fiche sur une seule ligne (110 → 58 px). IA : recalage du risque de chute par marché testé sur des périodes jamais vues — cryptos exactes mais actions sous-estimées (écart moyen par marché 1,35 pt contre 1,12 pt) : écarté, le modèle actuel est déjà bien calé.
- **Version 54 (l'appli en anglais)** : toute l'appli interactive existe en anglais (`app-en.html`) — fiches, simulateur, Arène, portefeuille, fiabilité, comparaison. Elle est produite chaque fois à partir du même gabarit : seuls les morceaux de texte sont remplacés (1 245 textes de l'interface + les libellés venant des données : raisons, mini-robots, alertes, contrôles), jamais le code, donc la traduction ne peut pas casser l'appli ; un texte oublié reste simplement en français. Les pages `en/` ouvrent l'appli anglaise ; elle est dans le plan du site avec hreflang FR ↔ EN. Nouveaux outils anglais : intérêts composés et plus-values.
- **Version 54 (IA, tests honnêtes)** : deux pistes testées sur des périodes jamais vues, aucune adoptée. Donner plus de poids aux années récentes (demi-vie 2, 4 ou 8 ans) : moins bien partout (risque de chute 0,730 à 0,748 contre 0,754). Moyenne de 3 IA entraînées différemment : risque de chute 0,752 contre 0,754, agitation 23,86 % contre 23,92 % d'erreur (gain négligeable pour 3 fois plus de calcul). Le modèle actuel reste le meilleur mesuré.
- **Version 55** : vraie icône du site (favicon.ico, favicon.svg, PNG 48 à 512 px) : Google peut enfin l'afficher à côté du site dans ses résultats, à la place du globe gris ; barre des onglets « tournante » (flèches aux bords qui bouclent, glisser au doigt, défilement automatique d'un onglet toutes les 3,5 s en haut de page, pause dès qu'on la touche, coupé en mode « sans animation ») ; données structurées ajoutées aux 7 pages qui n'en avaient pas (Résultats, Comparer, Apprendre…). Vérifié : le pseudo n'apparaît plus dans aucune balise, seulement dans l'adresse du site.
- **Version 55 (Google)** : le plan du site (sitemap.xml) donne la vraie date de dernière modification de chaque page (empreinte du contenu gardée dans `historique/dates_pages.json`) au lieu de la date du jour partout : Google repère mieux les pages nouvelles ou changées et perd moins de temps sur les guides qui ne bougent pas. L'appli anglaise ne déclare plus de liens de langue contradictoires avec l'accueil. Rappel : IndexNow prévient déjà Bing, DuckDuckGo, Yandex… chaque soir.
- **Version 56 (une IA qui se règle toute seule)** : les deux IA qui marchent vraiment, l'agitation à un mois et le risque de forte chute, cherchent elles aussi de meilleurs réglages chaque nuit (avant, seule l'IA du sens du prix le faisait). Nouveau module `bourse_bot/autoreglage.py` : une dizaine d'essais par nuit, la moitié autour des meilleures pistes déjà trouvées (mémoire de tous les essais), l'autre moitié au hasard ; chaque essai est comparé à l'IA en place sur les mêmes périodes jamais vues ; le meilleur passe un examen final sur les années sous clé et n'est adopté que si le gain est prouvé (marge d'erreur à 95 %) et régulier (les deux moitiés de l'examen) ; un gain minimum est exigé dès le premier examen, et ce seuil monte avec le nombre d'examens déjà passés, pour que la chance ne finisse pas par faire adopter un mauvais réglage. Tout est gardé dans `historique/reglages_risque.json` et affiché sur la nouvelle page **Journal de l'IA** (`journal-ia.html`). Les IA du site sont réentraînées dès qu'un réglage est adopté.
- **Version 56 (faire revenir les visiteurs)** : nouveau **pronostic du jour** en haut de l'accueil — trois marchés (CAC 40, Bitcoin et un titre connu qui change chaque jour), « plus haut ou plus bas demain ? » ; le lendemain, le site montre le résultat, les points, le taux de bonnes réponses (comparé honnêtement à « toujours dire plus haut ») et la série de jours. Bouton « Me le rappeler chaque jour » (rappel dans l'agenda du téléphone, sans compte ni notification). Pastille 🔥 avec la série dans l'en-tête (ordinateur et tablette) ; bouton « Ton pronostic du jour » dans l'accueil ; lien dans la barre des onglets. Traduit dans l'appli anglaise.
- **Version 56 (corrections)** : un titre « en tendance » déjà suivi n'apparaît plus deux fois (ex. « Pepe ») ; noms Yahoo coupés nettoyés (« BrightSpring Health Services, I » → « BrightSpring Health Services », « Nokia Corporation Sponsored » → « Nokia Corporation ») ; pages Fonctionnalités et liens de pied de page mis à jour.
- **Version 56 (accueil et Google)** : tant que Google ne connaît que l'accueil, c'est lui qui doit répondre au plus de recherches possible. Ajout d'un bloc visible « Radar Bourse en bref » en bas de l'accueil (prévisions par titre avec exemples LVMH, Apple, Nvidia, Bitcoin…, simulateur boursier, convertisseur bitcoin euro, si j'avais investi, intérêts composés, plus-value et flat tax, résultats réels, journal de l'IA), chacun avec son lien ; mots-clés de l'accueil complétés (utiles pour Bing, ignorés par Google) ; données structurées de l'accueil enrichies (application web gratuite + liste des rubriques).
- **Version 57 (krach et actualités)** : trois nouvelles pages mises à jour chaque heure, qui répondent à des recherches très fréquentes avec du vrai contenu : **Krach boursier : le radar du risque** (`krach-boursier.html` : tension du marché calme / normale / élevée / très élevée à partir de la peur des marchés et du risque de forte chute moyen calculé par l'IA, titres les plus exposés, articles qui parlent de krach ou de bulle, 14 derniers jours, FAQ honnête « un krach est-il prévu ? »), **Actu bourse** (`actu-bourse.html`) et **Actu bitcoin** (`actu-bitcoin.html`) (derniers titres d'actualité et leur tonalité, indices du jour, ce que dit le radar). Liens dans l'accueil, le menu des pages et le plan du site ; mots-clés complétés (krach boursier, actu bourse, actu bitcoin, bulle IA…). **Mémoire des actualités** : chaque jour, `historique/marche_jour.csv` garde la tonalité des actualités, les articles « krach », la peur des marchés et le risque de chute moyen ; affichée dans le Journal de l'IA (test honnête prévu à partir de 250 jours : les actualités n'entreront dans les prévisions que si elles aident de façon prouvée).
- **Version 58 (IA : nouvelles méthodes inventées et testées)** : trois idées testées sur 514 838 cas jamais vus (2014-2026). ✅ **Adoptée : la « mémoire du titre »** pour le risque de forte chute — pour chaque titre, sa fréquence passée de fortes chutes et son agitation passée, calculées seulement avec des mois déjà terminés (aucune information du futur) : note 0,7518 → 0,7554 (marge +0,0016 à +0,0052), mieux sur les deux moitiés de la période, score de Brier meilleur dans les 5 marchés. ➖ Rejetées : la même mémoire pour l'agitation (un peu moins bien, de façon sûre) et le risque de chute « en deux étages » (gain non prouvé). Le Journal de l'IA liste toutes les idées testées depuis la v51, adoptées ou rejetées, avec leurs chiffres.
- **Version 58 (Google)** : titres des fiches pensés pour les recherches et pour donner envie de cliquer : « Prévision action LVMH novembre 2026 : fourchette ±8 % à 1 mois » (avant : « Action LVMH (MC.PA) : cours, prévision et analyse IA ») ; description qui commence par une question (« Jusqu'où peut aller LVMH d'ici décembre ? ») avec la fourchette et le risque de chute.
- **Version 58 (fidélité)** : badges du pronostic du jour (3 jours de suite, une semaine, un mois, 100 et 500 points, plus de 60 % de bonnes réponses) et bouton « Partager mon score » (partage du téléphone, ou copie du texte et du lien).
- **Version 58 (corrections)** : le stop-loss indicatif n'est plus placé juste au-dessus du support (plus bas des 20 séances) : quand le support est proche (moins de 3 ATR), le stop passe juste en dessous, et l'objectif garde un rapport gain/risque de 2 pour 1 ; secteurs des entreprises affichés en français (« Consumer Cyclical » → consommation) ; contraste des badges corrigé (accessibilité).
- **Version 59 (idée testée : « IA juge »)** : deux IA bout à bout — la 1re donne son avis sur le sens du prix, la 2e (le juge) a appris sur le passé dans quelles situations la 1re a raison, et ne la laisse parler que là. Testé en deux étages sans fuite sur 228 443 avis jamais vus (2016-2026) : 56,14 % de bonnes réponses contre 56,01 % pour la tendance habituelle ; quand le juge laisse parler l'IA contre l'habitude (2,5 % du temps), elle a raison 52,7 % du temps contre 47,3 %. Gain total non prouvé (marge −0,3 à +0,5 point, 5 années gagnées sur 11) : pas adopté, noté dans le Journal de l'IA.
- **Version 59 (une question où l'IA dépasse 60 %)** : le sens du prix à un mois reste proche du hasard pour toutes les méthodes testées, mais l'IA sait très bien répondre à une autre question utile : **« le mois prochain, ce titre bougera-t-il plus ou moins que ces dernières semaines ? »** — 70,9 % de bonnes réponses sur 514 838 cas jamais vus (2014-2026, marge 69,9 % à 72,0 %), contre 51 % pour la réponse la plus fréquente, et au-dessus de 60 % les 13 années sur 13 (pire année 67,8 %). Le taux est recalculé à chaque évaluation de l'IA (`sens_recent` dans le modèle) ; chaque fiche affiche « Le mois prochain : plus agité / plus calme que ces dernières semaines », avec ce taux, seulement s'il reste au-dessus de 60 %. `tester_ia` mesure aussi cette question.
- **Version 60 (graphiques et navigation)** : **la carte des risques** remplace « la carte des chances et des risques » — avant, là où l'IA n'a pas fait ses preuves, le site affiche la même tendance habituelle pour tous les titres d'un marché, et les points s'empilaient en colonnes (le graphique avait l'air faux) ; maintenant les deux axes sont les deux prévisions où l'IA est vraiment bonne, propres à chaque titre (agitation prévue × risque de perdre plus de 10 %), échelle logarithmique, une couleur par marché, repères du jour en pointillés, noms des titres les plus exposés écrits sur la carte sans chevauchement. **Carte du marché** : la taille de chaque case suit la capitalisation de l'entreprise (comme les cartes des sites de Bourse), la dernière ligne ne s'étire plus. **Navigation** : menu court identique partout (Prévisions, Pronostic du jour, Carte des risques, Simulation, Arène, Portefeuille, Tous les titres), le reste rangé dans « Plus ▾ » (se ferme en cliquant ailleurs ou avec Échap) ; sur les pages secondaires, le même menu ramène directement aux parties de l'accueil, et la page en cours reste toujours visible. Accueil simplifié : 4 boutons au lieu de 8.
- **Version 61** : **thème sombre par défaut** sur toutes les pages (appli, pages secondaires, anglais, 13 langues), appliqué dès la première image sans éclair blanc ; le bouton permet toujours de passer en clair, et ce choix reste mémorisé. **Accueil** : trois chiffres-preuves sous les boutons du haut, calculés à chaque évaluation de l'IA (taux de réussite « plus agité / plus calme le mois prochain », combien de fois plus de fortes chutes chez les titres jugés les plus à risque, nombre de titres suivis avec lien vers les résultats réels) ; ils ne s'affichent que si les chiffres mesurés existent. **IA** : le taux de réussite « plus agité / plus calme » est aussi mesuré marché par marché (sur les vrais cours : de 69,7 % pour les cryptos à 72,0 % pour les actions américaines) ; chaque fiche affiche celui de son marché, seulement s'il dépasse 60 %. **Google** : la description de l'accueil annonce ce taux mesuré (« 71 % de réussite sur l'agitation du mois suivant… »).
- **Version 62 (assistant et défi)** : **Ton assistant**, en haut de l'accueil : 11 questions toutes prêtes (la crypto la moins risquée ce mois-ci, les actions françaises / américaines les plus calmes, les titres qui risquent le plus de chuter, les plus gros dividendes, le marché est-il nerveux, le Bitcoin va-t-il beaucoup bouger, l'IA a-t-elle souvent raison, « quelle crypto va le plus monter ? » avec une réponse honnête, est-ce un conseil…) ; chaque réponse est calculée avec les vrais chiffres de l'heure, avec des liens vers les fiches. **Le défi 5 jours de l'IA** (`bourse_bot/defi.py`, `historique/defi_5j.json`) : chaque semaine, l'IA choisit publiquement ses 3 cryptos préférées ; 5 jours plus tard, leur résultat est comparé à la moyenne de toutes les cryptos suivies ; le bilan (défis gagnés sur N) est affiché, ratés compris. Le défi n'avance que lors du calcul du soir (ou sur le PC), pour que le fichier enregistré fasse foi.
- **Version 67.5 (un avis pour chaque titre)** : l'IA donne toujours un avis ↑ ou ↓ avec ses chances et son niveau de confiance (faible / moyenne / forte), jamais « impossible à dire » ; la confiance faible est signalée clairement. Les 2 241 actions des fiches simples reçoivent aussi l'avis de l'IA du site (`model.predire_autres`, calculé une fois par jour, sans changer l'avis des titres suivis) : flèche dans la recherche et dans « Toutes les actions ». L'accueil compte les fiches simples (« 2 537 titres suivis »).
- **Version 67.3** : correction — le téléchargement des 2 241 actions des fiches simples échouait en ligne (mauvais appel pour couper les messages de yfinance) : la page « Toutes les actions » n'apparaissait pas. Testé avec un faux Yahoo aux mêmes formats.
- **Version 67.2** : l'entraînement long du dimanche (et celui lancé sur le PC) teste aussi l'apprentissage sur 300 des actions des fiches simples (150 américaines, 100 européennes, 50 asiatiques) : gardées seulement si le gain est prouvé sur les titres du site et régulier (« examen n°1 »). Pastille ↑ / ↓ / ↔ à côté du nom dans chaque fiche et dans la recherche.
- **Version 67.1 (corrections des points faibles)** : réponse courte (flèche, jauge, chiffres) et éventail coloré sur les pages des 26 autres langues, sans texte à traduire ; une agitation « ± » n'est plus colorée en vert ; graphique de la fiche sur téléphone ouvert sur 1 mois pour bien voir la prévision ; « Le contexte économique » réservé au mode Expert (accueil plus simple) ; fiches simples : comparaison avec les autres actions du même pays ; téléchargement des fiches simples limité à 15 min, avec reprise de l'ancien calcul si Yahoo répond mal ; tuto guidé pour une vraie adresse (`nom_de_domaine.bat`, `TUTO_NOM_DE_DOMAINE.md`).
- **Version 67 (2 000+ actions, clarté, vitesse)** : **2 241 actions de plus** parmi les plus connues (S&P 500, Nasdaq 100, Nikkei 225, FTSE 100, DAX, grandes valeurs européennes, Hong Kong, Inde, Corée, Taïwan, Canada, Australie…) en **fiches simples** FR + EN (`etendu.py`, liste `etendu_liste.json`) : cours, graphique, évolution, tendance de fond (un fait, pas une prévision), agitation habituelle, fourchette observée sur deux ans, chiffres clés, FAQ ; page « Toutes les actions », recherche de l'appli étendue. Ces titres ne passent pas par l'IA principale (ses performances ne changent pas) ; cours téléchargés une fois par jour (`.cache_etendu`). **La réponse courte** en haut de chaque fiche (appli + pages) : ↑ plutôt à la hausse / ↓ plutôt à la baisse / ↔ impossible à dire, jauge, chances sur 100, fiabilité réelle, de combien ça peut bouger ; flèches dans le tableau des titres. **Mots-clés automatiques** par fiche (chaque crypto ou action a les siens). **Vitesse** : indicateurs calculés sur plusieurs cœurs (résultats identiques), backtests gardés une fois par jour, empreintes du plan du site 2 à 3 fois plus rapides, temps de chaque étape affiché. Graphique de prévision redessiné (appli + pages) : un éventail d'une seule couleur, celle du verdict (vert, rouge ou gris), zone foncée 1 fois sur 2, zone claire 8 fois sur 10, ligne du plus probable et verdict écrit au bout. **Contrôle automatique de toutes les prévisions** avant publication (`controle.py`) : une prévision incohérente est retirée plutôt que publiée. Idées testées et rejetées : moyenne de deux IA d'agitation ; « avis sûrs » pour le sens du prix (ne tiennent pas sur les années suivantes).
- **Version 66.1** : chaque fiche (FR + EN) montre **les avis passés de l'IA sur ce titre** (justes, faux, en cours). Accueil plus rapide : les sections loin sous l'écran ne sont mises en page qu'à l'approche (tâche la plus longue 1,5 s → 1,0 s sur téléphone ralenti, page prête 2,2 s → 1,7 s). Idée testée et rejetée : la règle d'accord au niveau « avis sûr ». Petites corrections de textes.
- **Version 66 (droits d'auteur, données ouvertes, agitation)** : page **Droits d'auteur et crédits** (`credits.py`, FR + EN) : ce qui appartient au site, ce qui est permis, sources de données, logiciels et polices avec leur licence, marques, signalement ; « © Radar Bourse » et lien vers les crédits en bas de chaque page ; propriété déclarée à Google (données structurées). **Données ouvertes** : tous les avis de l'IA en CSV et JSON (`donnees-ouvertes.html`). **Nouveau graphique sur chaque fiche** : l'agitation sur un an, sa normale et la prévision du mois prochain. Animations douces des graphiques (désactivées si l'appareil demande moins de mouvement). Accueil : rangée « À découvrir » (avis vérifiés, semaine, thèmes, données ouvertes). **IA** : l'avis très sûr exige en plus l'accord avec la règle « retour vers sa normale » : +9,7 % d'avis très sûrs pour la même justesse (89,0 %), testé sur les vrais cours 2017-2026. Correction : le code n'est pas sous licence MIT (tous droits réservés) ; les textes de visibilité sont corrigés.
- **Version 65 (visibilité)** : **les avis sûrs vérifiés en public** (`hebdo.py`, page `avis-surs-verifies.html` et `en/verified-calls.html`) : chaque soir les avis sûrs sont archivés dans `historique/points/`, puis vérifiés 20 séances plus tard avec la même règle que le test sur les années passées ; rien n'est effacé. **11 pages par thème** (luxe, IA et puces, GAFAM, défense, banques, pétrole, énergies vertes, santé, automobile, Chine et émergents, consommation), en français et en anglais. **La Bourse cette semaine** : adresse fixe `bourse-cette-semaine.html`, résumé rédigé, graphiques en barres, avis très sûrs et verdicts de la semaine, dans le flux RSS. Fiches : titres proches du même secteur et lien vers le thème. Plan du site découpé en un index et des fichiers de 2 000 adresses. Idée testée et rejetée : un seuil d'avis sûr par marché (aucun gain). Textes prêts pour se faire connaître : `VISIBILITE_V65.md`.
- **Version 63 (avis sûrs, monde, 28 langues)** : **les « avis sûrs » de l'IA** (`comprendre._avis_surs`) : sur la question « le mois prochain, plus ou moins agité que ces dernières semaines ? », l'IA ne donne un avis sûr que quand sa prévision s'écarte nettement des dernières semaines ; le seuil de chaque année est appris uniquement sur les années d'avant. Testé sur les vrais cours (2016-2026) : **80,8 %** de bonnes réponses sur 119 493 avis (marge 79,3 % à 82,4 %), au moins 77 % dix années sur onze, pour environ la moitié des cas ; repère honnête publié : la règle simple « l'agitation revient vers sa normale » fait environ 78 % dans les mêmes cas. Nouvelles variables « écart à sa normale » (gain prouvé). Le sens du prix reste impossible à prévoir de façon fiable : le site continue de le dire. **Près de 300 titres** : nouveau marché « Monde » (36 géants cotés à New York : TSMC, Toyota, Sony, Novo Nordisk, Alibaba, Shopify…), +12 actions françaises, +15 européennes, +20 américaines, +10 ETF. **28 langues** (14 nouvelles : polonais, suédois, danois, norvégien, finnois, tchèque, roumain, hongrois, grec, ukrainien, indonésien, vietnamien, thaï, hébreu), avec FAQ balisée pour Google. Assistant : question libre et fiche express d'un titre cité. Nouveau logo, graphique en éventail (pages statiques en SVG et appli), transitions douces, préchargement des pages, impression propre, IndexNow par paquets de 10 000.
- **Version 54 (divers)** : Toncoin récupéré via Binance / CryptoCompare (Yahoo ne le fournit plus correctement) ; nouvelle image de partage de l'accueil ; textes prêts pour Reddit, Hacker News, Product Hunt et dev.to dans `PROMOTION.md`.
- **Version 68 (radarbourse.fr et pages « prédiction »)** : le site a sa vraie adresse, https://radarbourse.fr (variable GitHub `RADAR_DOMAINE`) ; radarbourse.eu et l'ancienne adresse github.io y renvoient. Deux nouvelles pages pour Google : **Prédiction crypto** (`prediction-crypto.html` : Bitcoin, Ethereum… hausse ou baisse selon l'IA, graphique et questions fréquentes) et **Prédiction bourse** (`prediction-bourse.html` : les actions que l'IA voit le plus monter ou baisser, les grands indices). Les fiches crypto s'appellent « Prédiction Bitcoin (BTC) novembre 2026 : hausse ou baisse ? » (en anglais « Bitcoin price prediction… »), et chaque fiche répond à « X va-t-il monter ? » et « Quelle est la prédiction X pour <mois> ? » avec toujours un sens et sa confiance. Les tableaux des thèmes ont une colonne « Avis de l'IA ». Les images de partage affichent « radarbourse.fr ». Vérification Search Console : plusieurs codes possibles et fichier `google8f6129c3af3e0660.html`. IA : deux recalibrages des chances testés sur 195 124 avis réels, aucun ne fait mieux, l'IA actuelle est gardée.
- **Version 68.1** : pages anglaises **Crypto price prediction** (`en/crypto-prediction.html`) et **Stock market prediction** (`en/stock-market-prediction.html`), reliées aux pages françaises (hreflang) ; liens « Prédiction crypto / bourse » dans l'appli (FR et EN). Plus aucun « pas d'avis net » nulle part : l'appli, l'assistant, les fiches anglaises et la comparaison avec l'indice donnent toujours un sens, avec « confiance faible » quand l'IA hésite. IA : « pousser l'avis vers le sens habituel du marché » testé, rejeté (perd 2 points en 2022).
- **Version 69 (accueil pour les nouveaux)** : nouvel accueil « Hausse ou baisse ? L'avis de l'IA, action par action » avec une grande barre de recherche, les titres les plus recherchés et leur avis (↑/↓ et chances, animés), liens directs vers Prédiction crypto / bourse ; « Par où commencer » en 4 étapes (chercher, lire l'avis, vérifier, s'entraîner) ; fenêtre de bienvenue plus courte et plus claire (comment ça marche en 3 étapes + les 4 points à savoir). Accueil plus fluide sur téléphone : blocage au chargement ~1,1 s → ~0,8 s (mesures de la page repoussées après l'affichage, graphique du jour dessiné seulement quand il est visible, correction typographique par paquets, données lues en JSON). Mots-clés dans leur langue sur les 7 800 pages étrangères (« Nvidia Prognose », « previsión Bitcoin »…). Noms d'entreprises nettoyés (« (publ) », « Co.,Ltd »…). Date de mise à jour traduite dans l'appli anglaise. IA : « suivre le marché quand l'IA hésite » testé, rejeté.
- **Version 69.1 (menu refait)** : menu de l'appli et de toutes les pages refait. En haut, les vraies pages d'abord (Prédiction crypto et Prédiction bourse mises en avant, Toutes les actions, Par thème, Pronostic, Simulation, Résultats vérifiés) ; plus de barre d'onglets qui défile avec des flèches. « Plus ▾ » devient un grand menu rangé par thème (Prédictions de l'IA, Jouer et s'entraîner, L'IA est-elle fiable ?, Marchés et actualités, Apprendre). Sur téléphone et tablette, un seul bouton « ☰ Menu » qui ouvre tout le menu (Simple / Expert y passe aussi), la recherche prend toute la largeur. Pages anglaises et étrangères : un menu sur téléphone aussi (avant, rien). Compteurs de l'accueil corrigés (« 2 537 » ne s'affiche plus « 0449 » pendant l'animation).
- **Version 69.2 (publication plus rapide et plus sûre)** : la feuille de style commune est maintenant un seul fichier partagé (`style-<code>.css`) au lieu d'être recopiée dans chacune des 13 000 pages : le site passe de 571 Mo à 358 Mo (−37 %), la publication sur GitHub est bien plus rapide et les pages se chargent plus vite d'une page à l'autre (le style est gardé par le navigateur). Si GitHub met plus de 10 minutes à publier, la publication est relancée une fois toute seule.
- **Version 70 (l'Académie et l'écran d'accueil)** : nouvel écran d'accueil façon menu de jeu (une fois par visite) pour choisir entre **le Radar** (avis de l'IA) et **l'Académie** (centre de formation). L'Académie : 26 chapitres en 5 niveaux (les bases → passer à l'action → analyser une entreprise → lire le marché → investir comme un pro), chacun avec cours, « à retenir », quiz corrigé, exercice avec correction et sources ; chiffres réglementaires vérifiés le 11/11/2026 (PFU 31,4 %, prélèvements sociaux 18,6 % / 17,2 %, PEA 150 000 €, garantie FGDR 70 000 €…) ; progression gardée dans le navigateur, points, badges par niveau, examen final de 20 questions tirées au hasard et certificat imprimable. Données structurées Course / LearningResource / Quiz et mots-clés débutant (« bourse pour débutant », « apprendre la bourse », « formation bourse gratuite »…). Site plus humain : page « À propos » réécrite (histoire du projet, ce que le site ne fera jamais), bloc « Pourquoi tu peux te fier à ce site » sur l'accueil, moins d'émojis. Le ton des actus de chaque titre est archivé chaque soir pour pouvoir tester honnêtement son utilité plus tard. Le script de mise en ligne relance tout seul la publication si GitHub cale, et retient le nom de domaine réglé sur GitHub. IA : fourchettes « conformes » testées, non adoptées.
- **Version 71 (le site en 3 parties)** : barre « Menu · Pronos · Apprendre » sur toutes les pages (en haut sur ordinateur, en bas de l'écran sur téléphone, comme une appli) ; raccourcis sur l'écran d'accueil. Académie : 30 chapitres en 6 niveaux, dont un niveau entier sur la crypto (blockchain et bitcoin, altcoins et stablecoins, acheter et conserver sans se faire voler, fiscalité crypto 2026 : PFU 31,4 %, seuil de 305 €, formulaires 2086 et 3916-bis, MiCA) ; **test de niveau** (12 questions qui disent par où commencer) ; **révisions express** (238 fiches avec répétition espacée) ; définitions au survol des mots techniques dans les chapitres. 45 cryptos en plus suivies (111 au total), prises sur Binance puis CryptoCompare ; celles qui n'ont pas assez d'historique sont ignorées automatiquement. IA : lissage des avis sur plusieurs jours testé honnêtement, non adopté (aucun gain réel, certaines années reculent).
- **Version 72 (l'Académie pas à pas)** : chaque chapitre est découpé en mini-leçons, chacune suivie d'un exercice corrigé tout de suite (choix, vrai ou faux, ou petit calcul), comme un cours de programmation : 120 mini-leçons et 120 exercices, puis récap, cas concret et quiz de bilan. On ne passe à la suite qu'après avoir répondu ; la progression est retenue étape par étape et affichée sur la page de l'Académie. Chaque partie a son thème : bleu nuit pour les pronos, prune et ambre pour l'Académie, l'écran de jeu pour le menu. Ton plus humain : auteur et date de relecture sur chaque chapitre, moins d'émojis dans les informations, pied de page réécrit. IA : mélange des deux avis testé, aucun gain, non adopté.
- **Version 73 (l'Académie devient une appli de cours)** : l'Académie a sa propre coque, séparée du site des pronos : menu latéral (Parcours, Révisions, Test de niveau, Examen final, Lexique, Mon profil) sur ordinateur, onglets en bas sur téléphone, et liens de sortie vers les pronos et le menu principal. Parcours en chemin, inspiré des applis de langues : une unité par niveau, un rond par chapitre (fait, en cours, verrouillé ; le test de niveau débloque les premières unités), un badge à la fin de chaque unité, puis l'examen. Leçons plein écran : une carte à la fois, bouton Vérifier, bandeau vert ou rouge avec l'explication, les erreurs reviennent en fin de leçon, écran de fin avec points, précision et série. Points (XP), série de jours, objectif du jour, page Mon profil avec badges. 12 exercices sur graphiques dessinés par le site (bougie, tendances, support, moyenne mobile, RSI, volatilité, drawdown, intérêts composés, fourchette, krach, investissement régulier, diversification). Thème propre à l'Académie (clair par défaut, sombre au choix), police Nunito. IA : garder l'avis de la veille quand l'IA hésite, testé, non adopté.
- **Version 74 (une Académie sérieuse)** : nouvelle présentation sobre et professionnelle, sans effets de jeu. Barre latérale sombre avec le sélecteur des 3 parties (Menu, Pronos, Académie) et un menu en rubriques (Apprendre : Programme, Lexique ; S'entraîner : Révisions, Test de niveau, Examen final ; Mon suivi : Ma progression), suivi de la série (flamme) et de l'objectif du jour. Programme en modules avec progression, chapitres numérotés (1.1, 1.2…), statut À faire / Commencé / Validé, carte « Reprendre où tu en étais », attestation par module. Leçons avec plan du chapitre à gauche, une étape à la fois, bouton Vérifier, retour clair (bonne réponse ou réponse attendue, avec explication), erreurs reprises en fin de chapitre, bilan chiffré. Page Ma progression avec calendrier des 4 dernières semaines. Polices et sérieux du site (Newsreader et IBM Plex Sans), couleur bleu pétrole propre à l'Académie, mode sombre au choix. IA : inversion des avis sur les titres où l'IA s'est souvent trompée, testée, nettement moins bonne, non adoptée.
- **Version 75 (transitions douces et module 7)** : les changements de page se font en fondu (transitions de page des navigateurs récents, simple apparition douce sinon, rien si l'animation est désactivée sur l'appareil) ; le logo reste en place d'une page à l'autre. Un seul réglage clair / sombre pour tout le site : l'Académie suit désormais le thème choisi ailleurs (fini le passage brutal du sombre au clair). Académie : nouveau module 7 « Aller plus loin » (obligations en détail, devises et risque de change, secteurs cycliques et défensifs, IPO / rachats / divisions d'actions, effet de levier, options et CFD, lire un DIC), soit 36 chapitres, 144 mini-leçons et 144 exercices, plus 2 exercices sur graphiques (taux et prix des obligations, levier). IA : classement relatif des titres testé, nettement moins bon, non adopté.
- **Version 76 (mise en ligne fiable et Académie à débloquer)** : le script de mise en ligne ne s'arrête plus sur une erreur passagère de GitHub (« failed to get jobs: HTTP 502 ») : il suit lui-même la publication, réessaie en cas d'erreur, affiche l'avancement et ne conclut à l'échec que si la publication a vraiment échoué. Académie : chapitres à débloquer dans l'ordre (le test de niveau débloque les modules maîtrisés, un lien permet d'ouvrir quand même), 7 études de cas à débloquer en terminant chaque module (le record du CAC 40 de 2000 dépassé en 2021, le premier investissement de Sami, l'analyse de l'entreprise fictive Atelier Lumen, GameStop 2021, le portefeuille de Léa, la chute de FTX, une publicité de trading décortiquée), écran de fin qui annonce ce qui est débloqué, reprise d'un chapitre à l'étape où on s'était arrêté. 43 chapitres, 172 mini-leçons et exercices. IA : avis de rebond en période de forte peur testé, prometteur mais une année recule, non adopté.
- **Version 77 (une Académie plus complète, plus fiable, plus agréable)** : **contenu** — 93 encadrés ajoutés sous les mini-leçons (exemple concret chiffré, l'erreur classique, le bon réflexe, bon à savoir : `formation_plus.py`), nouveau **module 8 « Élargir son horizon »** (l'or et les matières premières, foncières cotées et SCPI, ISR / ESG et greenwashing, ton plan d'action en 7 étapes : `formation_cours_6.py`), soit 40 chapitres + 7 études de cas, 188 mini-leçons. **13 simulateurs dans les leçons** (`academie_labo.py`) : offre et demande, pertes et gains nécessaires, intérêts composés, poids des frais, versements mensuels ou d'un coup, PER et rendement, diversification, compte-titres ou PEA, prix d'une obligation selon les taux, action + devise, effet de levier. **Confort** — bouton « Relire la leçon » pendant un exercice, bouton « Écouter » (lecture à voix haute par le navigateur), notes du cas concret gardées, recherche dans le programme, 5 parcours par objectif (« Aller droit au but »), nouvel **entraînement du jour** (6 questions en 3 minutes tirées des chapitres validés, les questions ratées reviennent en premier), animations (bonne réponse, points, confettis à la validation, respectent « réduire les animations »). **Fiabilité** — `verif_academie.py` contrôle tout le cours à chaque génération (structure, bonnes réponses, 43 calculs rejoués en Python) et **bloque la publication** en cas d'erreur ; **sauvegarde et restauration de la progression** (fichier ou code à copier, pour changer d'appareil) ; alerte si le navigateur bloque l'enregistrement ; fiches de révision avec clés stables (ajouter un chapitre ne mélange plus ce qui était mémorisé, l'ancien suivi est repris) et filtre « chapitres validés » ; examen final réparti sur tous les modules (au moins 2 questions par module) avec résultat par module et chapitres à revoir. **Corrections** — libellés cachés qui s'affichaient (« Ta réponse »), reprise d'un chapitre mieux contrôlée, nombres écrits en dur qui se contredisaient (« 27 chapitres », « 14 questions », « près de 300 titres », « 14 langues ») désormais calculés. Fiscalité relue le 12/11/2026 (PFU 31,4 %, PEA 18,6 %, assurance-vie 17,2 % ; budget 2027 encore en discussion, signalé dans le chapitre). **IA** : aucune modification dans cette version — une amélioration ne s'adopte qu'après un test sur de vraies données, ce qui n'a pas été fait ici.
- **Version 78 (menu par recherches et « Vos questions »)** : relecture et adoption de la version 77 (Fable 5). Menu « Plus » rangé selon ce que les gens cherchent : Prédictions et IA (dont avis IA LVMH, Nvidia, Tesla, TotalEnergies, Airbus, prédiction bitcoin), Académie (entraînement du jour, test de niveau, premier ETF, PEA ou compte-titres, simulateur d'intérêts composés, calcul flat tax), Outils et entraînement (portefeuille virtuel, simulateur sans argent réel, si j'avais investi, comparateur, calendrier des résultats), Vos questions. Nouvelle page `questions-bourse.html` : 14 questions que les gens tapent (la Bourse va-t-elle baisser, faut-il acheter du bitcoin, combien rapportent 100 € par mois, arnaques…) avec réponses honnêtes et données FAQ. Mots-clés ajoutés sur l'accueil, les prédictions, l'Académie et chaque fiche (« avis IA … »). Programme des prochains jours dans `PROGRAMME_PROCHAINS_JOURS.md`. IA : aucune modification.
- **Version 79 (suivi de la mise en ligne plus clair)** : après chaque nouvelle version, le robot refait toujours la sélection complète de l'IA (environ 1 heure) : la qualité passe avant la vitesse. Le script de mise en ligne affiche maintenant l'étape en cours en mots simples, le temps écoulé et un signe de vie toutes les 10 minutes, et ne s'arrête plus sur une erreur passagère de GitHub.
- **Version 80 (Lexique intégré à l'Académie et passe qualité)** : le Lexique (`glossaire.html` et les pages de chaque mot) utilise maintenant la coque et la présentation de l'Académie (menu latéral, thème, police) au lieu de celles du site des pronos. Il réunit 57 mots : les bases vues dans les chapitres (avec un lien vers le chapitre qui les explique) et les termes d'analyse et d'IA (avec leur page complète), classés de A à Z, avec recherche, filtres « Les bases » / « Analyse et IA » et index des lettres. Passe qualité sur 148 pages de tous les types et des 28 langues : aucune erreur JavaScript, aucun débordement sur téléphone, aucune image cassée, accessibilité sans violation sur 75 pages, orthographe relue, faits du module 8 revérifiés.
- **Version 81 (graphiques professionnels et menu plus riche)** : sur chaque fiche (actions, ETF, cryptos), nouveau graphique interactif (`graphique_pro.py`, un seul fichier `graphique-pro.js` partagé) : périodes 1M à Tout, courbe ou bougies, volumes, moyennes 50 / 200 jours, réticule avec date, prix et variation (souris, doigt ou flèches du clavier), éventail de la prévision du mois prochain avec infobulle jour par jour, et surtout les **prévisions passées de l'IA posées sur la courbe** (fourchette annoncée + prix réel un mois après, vert si tenue, rouge sinon) avec le décompte « k sur n » et le taux global. Sans JavaScript, l'ancien graphique fixe reste affiché. Écran Menu : troisième carte « Le Défi du jour », bandeau « Aujourd'hui » (climat du jour, bitcoin, agitation prévue, fiabilité vérifiée, ta série à l'Académie) et une question du jour (vrai ou faux, corrigée). IA : deux nouvelles méthodes testées honnêtement (correcteur appris par-dessus l'IA, tendance quand l'IA hésite), aucune ne fait mieux chaque année, non adoptées.
- **Version 82 (moins de lag, mots-clés tirés des vraies recherches)** : l'accueil charge environ 40 % de données en moins (chiffres arrondis à 5 chiffres utiles, champs internes retirés de l'appli, mini-courbes réduites à 40 points), sans rien changer à ce qui s'affiche. Mots-clés : ajoutés à partir des 800 recherches réelles de Search Console — codes de place (« EPA: SGO », « HKG 9988 », « TPE 2330 »), « l'action X va-t-elle remonter », « faut-il acheter l'action X », « cours X aujourd'hui », en anglais « X share price », « X stock forecast », « forecast and analysis », et pour les cryptos « X va-t-il remonter ». Deux nouvelles questions sur chaque fiche d'action (« L'action X va-t-elle remonter ? », « Faut-il acheter l'action X ? ») avec une réponse honnête tirée de l'avis du jour. IA : test honnête du seuil hausse/baisse déplacé (par marché, unique, ou meilleur seuil passé) : aucune version ne fait mieux chaque année, non adopté.
- **Version 83 (Défi sérieux, Académie exigeante, graphiques crédibles)** : Prévision de l'appli : devise juste sur toutes les places (Nokia, AB InBev… s'affichaient en $), bandeau de chiffres clés au-dessus du graphique (1 jour, 1 mois, 6 mois, plus bas / plus haut sur un an, écart à la moyenne 200 jours, RSI, volatilité, volume), plus haut et plus bas d'un an tracés, prévisions passées de l'IA posées sur la courbe (rond vert : tenue, rouge : ratée), tableau des 5 scénarios à un mois et tableau « fiabilité vérifiée » (k sur n sur ce titre, liste des derniers avis, taux global, méthode et date des cours). Défi du jour (`defi_dossier.py`) : un vrai dossier d'analyse quotidien, le même pour tous (période réelle masquée, graphique avec moyennes 20 et 50 jours et RSI, 4 questions de méthode corrigées, pronostic avec niveau de confiance noté au score de Brier, fourchette de prix), comparé à l'IA. Académie : questionnaire de départ (profil, diagnostic une question à la fois, plan personnel avec date de fin), 27 schémas et graphiques dans les leçons (`academie_figures.py`), un exercice d'application en plusieurs étapes dans 22 chapitres (`academie_application.py`), examen final de niveau expert à la fin du parcours (`academie_examen.py` : 30 questions, graphiques et chiffres tirés au hasard, réponses chiffrées, 24 / 30 et la moitié de chaque épreuve). Même architecture pour les Pronos que pour l'Académie (barre latérale sur grand écran, `pronos_coque.py`), et de vraies mini-animations au changement de page (ouverture en cercle quand on change de partie, barre de chargement, sections qui entrent).
- **Version 84 (Académie dans l'ordre, Défi plus clair)** : à la première ouverture de l'Académie, une fenêtre propose tout de suite le questionnaire de départ (ou de commencer au module 1). Les leçons se font obligatoirement dans l'ordre : un chapitre verrouillé affiche « Leçon verrouillée » et renvoie vers la leçon à faire ; seul le questionnaire peut débloquer les modules déjà maîtrisés. Menu de l'Académie avec « Commencer la leçon » en tête. Défi du jour : explication « Comment lire ce graphique », lignes nommées sur le graphique, graphique fixe à gauche et questions à droite sur grand écran, on choisit puis on valide sa réponse (plus de clic qui corrige tout de suite), question sur la tendance plus claire. IA : 4 nouvelles idées testées honnêtement (avis très nets, IA par marché, santé du marché, recalibrage), aucune ne fait mieux chaque année, non adoptées.
- **Version 85 (mini mise à jour)** : « Vos questions » passe à 20 réponses avec 6 questions tirées des vraies recherches Google (action qui a beaucoup baissé, bulle et krach de l'IA, la Bourse aujourd'hui, prévisions crypto à 2030, codes EPA / NYSE / HKG, fiabilité des prévisions) ; chaque question s'ouvre avec une petite animation, bouton « Tout ouvrir », lien direct vers une question qui l'ouvre automatiquement. IA : effet calendrier testé honnêtement, non adopté.
- **Version 86** : « Vos questions » en anglais (`questions_en.py`, page `en/questions.html`) : 19 réponses honnêtes adaptées à un public international (la fiscalité française est présentée comme telle), données FAQ pour Google, liens de langue avec la page française dans les deux sens, lien dans le menu des pages anglaises, même accordéon animé (CSS et script partagés). IA : effet « valeurs calmes » testé honnêtement, non adopté.
- **Version 87 (tests IA)** : deux nouvelles pistes testées honnêtement (fourchettes réglées par marché, dosage des deux IA par marché), aucune ne fait mieux chaque année : l'IA ne change pas, les résultats sont publiés dans « Idées testées ».
- **Version 88 (Prediction Engine 2.0)** : comité de 5 experts spécialisés (analyse technique, analyse statistique, sentiment du marché, économie et événements, techniques maison) et un juge qui pèse chaque expert selon sa réussite sur la période la plus récente, que les experts n'ont pas vue (juge prudent : jamais de poids négatif, un juge « libre » testé était instable). Le comité est une nouvelle recette du choix du soir : il ne remplace l'IA en place que s'il fait mieux avec 95 % de certitude. 5 techniques maison (propreté de la tendance, excès par rapport à ses habitudes, pression acheteuse, choc récent, régularité des gains), réservées au comité. Sur les fiches : panneau « Prediction Engine 2.0 » avec 3 horizons (7, 30, 90 jours ; seul 30 jours est un avis de l'IA, les autres sont des statistiques signalées comme telles), chances hausse / stable / baisse qui font 100, l'avis et le poids de chaque expert, et un détecteur de situations où l'IA est moins fiable (mesuré : 52,5 % de bons sens contre 57,4 % ailleurs, 9 années sur 11). Experts « entreprise » et « actualités » : affichés, et leurs chiffres enregistrés chaque soir dans historique/journal_experts.csv pour être testés quand il y aura assez d'historique.
- **Version 89** : « avis sûrs » (agitation du mois prochain) plus exigeants, `CIBLE_SURS` 0,80 → 0,82 : 82,3 % de bonnes réponses sur des années jamais vues (marge 80,8 % à 84,1 %), mieux chaque année, sur 44 % des cas au lieu de 52 %.
- **Version 91 (petite mise à jour)** : en haut de chaque fiche d'action ou de crypto, un encadré « L'avis de l'IA en une phrase » (sens, chances, confiance, barre hausse / stable / baisse à 30 jours, alerte du détecteur de situations risquées) : la réponse que cherche le visiteur venu de Google, visible tout de suite.
- **Version 92 (audit, chiffres cohérents, registre public, scanner)** : audit du site en ligne (rapport complet : `RAPPORT_V92.md`). Nouvelle source unique de vérité `chiffres.py` : tous les chiffres publics (titres suivis, fiches, réussite de l'IA, fourchette) sont calculés à un seul endroit, avec définition et source publiées sur `chiffres-du-site.html` et `chiffres.json` ; les textes fixes utilisent des jetons `__NB_…__` et un contrôle signale toute ancienne formulation écrite à la main. Nouveau registre public `registre.py` : les prévisions du soir sont scellées (SHA-256 enchaînés, fichiers jamais réécrits, corrections tracées à part), page `registre-previsions.html` avec vérification dans le navigateur et performance par modèle. Scanner de l'appli : 6 critères de plus, exemples, scanners enregistrés sur l'appareil, lien partageable, export CSV. Corrections : faux « Model unavailable » sur l'accueil anglais, description Google trompeuse (81 % portait sur l'agitation), « 2 517 actions » d'À propos, avertissement sur la taille réelle de l'échantillon des résultats réels.
- **Version 93** : « Mon espace » (`mon_espace.py`, page `mon-espace.html`) : l'équivalent d'un compte sans inscription — profil (pseudo, couleur, objectif), tableau de bord (portefeuille virtuel, favoris, scanners, pronostics, Académie, paris), transfert vers un autre appareil par fichier ou code compressé, tout effacer ; rien n'est envoyé sur Internet. Logo dans Google : icône PNG 192 px déclarée en premier. Fiche technique : la phrase « ne fait pas mieux que des règles simples » contredisait le tableau, elle suit maintenant les chiffres. Grand bilan de l'IA : `BILAN_IA.md`.
- **Version 94 (réparation importante + cryptos + visuels)** : réparation d'une régression de la v88 : `model.py` et `data.py` avaient été repris d'une ancienne base, si bien que le site n'affichait plus aucun avis « sûr » ni « très sûr », que la mémoire du titre (risque de chute) et l'écart à sa normale (agitation) avaient disparu, que les fiches simples n'avaient plus d'avis de l'IA et que les cryptos « sans Yahoo » pouvaient prendre un homonyme. Tout est remis, ajouts de la v88 gardés. 119 cryptos de plus (230), vérifiées chez Binance le 18/11/2026, avec mots-clés d'anciens noms (`ALIAS_CRYPTO`). Deux idées IA testées et rejetées (juge de confiance, erreur passée). Nouveaux visuels (`visuels_pro.py`) inspirés des concurrents : bulles du marché, thermomètre du marché, saison des altcoins, profil du titre, résumé technique en jauge, saisonnalité ; détail dans `CONCURRENTS_V94.md`.
- **Version 95 (premières impressions)** : d'après GoatCounter (2 semaines : 1 537 visites, entrées surtout par « Si j'avais investi… » et l'accueil, 90 % sur ordinateur), l'accueil de l'appli n'est plus une fenêtre bloquante mais une carte en bas qui laisse voir le site ; visite guidée en 7 étapes (`visite_guidee.py`), jamais imposée (bouton « Découvrir le site », carte d'accueil, lien `index.html#visite`) ; bloc « Et maintenant ? » en bas des fiches et de « Si j'avais investi… » ; fiches : graphique et visuels remontés juste sous l'avis de l'IA ; leçons de l'Académie avec une couverture illustrée et des pastilles (durée, mini-leçons, questions), idée vue chez XTB et dessinée à notre façon ; crédits, sources et liste des pages repliés et plus discrets ; accueil allégé (nombres arrondis).
- **Version 96** : vérification complète (25 pages clés sur ordinateur et téléphone : aucune erreur JavaScript, aucun débordement ; 18 780 pages : aucun lien interne cassé). Correction : les anciennes feuilles de style ne sont plus effacées (des pages non regénérées, comme les fiches simples si leur téléchargement échoue, restaient sinon sans mise en forme). Accueil : « Le radar du jour », un vrai radar animé dont chaque point est l'un des avis les plus nets de l'IA, rangé par marché (survol : détail ; clic : la fiche), avec 3 chiffres du jour ; le résumé écrit est replié.
- **Version 97 (référencement)** : après la mise à jour de Google de novembre (position moyenne passée de 40 à 73), les ~12 000 fiches traduites automatiquement dans 26 langues restent en ligne mais passent en « noindex » et sortent du plan du site (risque de « contenu fabriqué en masse ») ; les fiches française et anglaise et les accueils de chaque langue restent indexés ; les liens de langue (hreflang) des fiches ne pointent plus que vers le français et l'anglais.
- **Version 98 (mini mise à jour)** : la page « introuvable » (404) devient utile : elle devine le titre le plus proche de l'ancienne adresse (« Tu cherchais peut-être : LVMH ? ») et propose une recherche parmi tous les titres suivis ; contrôle complet de la génération du site (bugs).
- **Version 99 (mise à jour Google de novembre)** : pour un sujet « argent », Google vérifie qui publie et si c'est vérifiable. Chaque fiche (FR et EN) se termine par un encadré « Qui a fait cette analyse ? » (projet indépendant, méthode, registre scellé, résultats réels, à propos) et les données structurées indiquent l'éditeur (lien vers À propos). Rien d'inventé : même texte que la page À propos.
- **Version 100 (sources de visites)** : GoatCounter montre que ChatGPT est devenu la 1re source de visites venues d'un autre site (Google en recul pendant sa mise à jour). Ajout de llms.txt : un sommaire en texte simple pour les assistants IA (pages clés, méthode, limites honnêtes de l'IA). Note : le pic du 18/11 (1 041 visites) venait de robots (99 % ordinateurs, pays lointains, pages au hasard), pas de vrais visiteurs. En plus : (1) les navigateurs pilotés par un programme (navigator.webdriver) ne sont plus comptés dans GoatCounter, pour des chiffres plus vrais (les robots mieux déguisés peuvent encore passer) ; (2) une carte de bienvenue, une fois par visite et refermable, pour les visiteurs venus de ChatGPT, Perplexity, Claude, Copilot, Gemini ou Mistral : visite guidée d'une minute et résultats réels (pas affichée si la carte d'accueil de l'appli est déjà ouverte).
- **Version 101 (taux de clic Google)** : Search Console (28 jours) : 12 000 affichages pour 37 clics (0,3 %). Sous chaque fiche dans Google, la description donne maintenant l'avis de l'IA (« Avis de l'IA : hausse, 56 chances sur 100 »), exactement le même chiffre que le haut de la fiche (contrôlé sur les 463 fiches), puis le cours et la fourchette ; 160 caractères maximum.
- **Version 102 (marketing)** : boutons « Partager cet avis » en haut de chaque fiche (partage du téléphone, WhatsApp, X, copier le lien) ; le message reprend l'avis affiché sur la fiche ; chaque partage est compté dans GoatCounter (partage/…) et les visites amenées apparaissent dans « Campaigns » (utm_campaign=partage-fiche). Nouveau fichier PLAN_MARKETING.md : diagnostic chiffré, calendrier de 14 jours, textes prêts à poster avec liens mesurables. Adresse radarbourse.fr mise à jour dans PROMOTION.md et KIT_CAMPAGNE.md.
- **Version 103 (grosse mise à jour)** :
  - *Bugs* : le bandeau « données fictives » (caché mais lu par Google et ChatGPT) n'existe plus hors mode démo ; menu « Plus » sur téléphone : il ne passe plus sous la barre du bas ni sous le bouton « ? », la page ne défile plus derrière, fond assombri ; « Toutes les actions (2 000+) » sans chiffre figé.
  - *Honnêteté des chiffres* : sur chaque fiche, à côté du « tenu 81 fois sur 100 sur les années testées », le vrai taux en conditions réelles (dès 100 prévisions vérifiées) ; la description Google dit « fourchette probable » au lieu de promettre « 8 fois sur 10 ».
  - *Nouveau* : l'or en direct (GC=F) ; 7 grandes Bourses ajoutées (Chine CSI 300, Hong Kong, Londres, Toronto, Francfort, Taïwan, Corée) ; pages top-10-actions.html (top 10 de l'IA, plus fortes hausses et baisses du mois, avis très sûrs), grandes-bourses.html (les 10 grandes Bourses analysées), prevision-or.html, defi-du-jour.html (le Défi a sa propre page dans le menu), discussions.html (si Giscus est activé, voir TUTO_DISCUSSIONS.md).
  - *Outils et cours* : simulateur de stop-loss (fixe ou suiveur, glissement à l'ouverture, test sur tous les points de départ) ; mini-cours « Le stop-loss » et « Les fonds propres » ; fonds propres, price-to-book, trésorerie et dette totale dans « L'entreprise en chiffres ».
  - *Graphique des fiches* : nouvelles façons de le lire : bandes de Bollinger, RSI, plus haut / plus bas, échelle en % ou logarithmique.
  - *Mode simple* : quatre chemins clairs en haut de l'accueil (prévisions, vérifier l'IA, apprendre, défi) ; cartes, bulles, jauges, signaux et simulation repliés (un clic ou un lien les affiche).
  - *Fils de discussion* (Giscus, facultatif) sur chaque fiche, avec charte (pas de liens, pas de signaux) ; dossier ABONNEMENT_VIP.md (ce qui est possible légalement pour un abonnement à 2 €).
- **Version 104 (Radar Bourse+)** : abonnement à 2 €/mois avec 1 mois gratuit, sur Stripe (Lemon Squeezy ferme le 31/03/2027) et un petit serveur Cloudflare (serveur_abonnement/worker.js) : paiement uniquement sur la page Stripe, codes d'accès « RBP-… » signés et revérifiés chez Stripe, contenu réservé jamais écrit dans le site, résiliation en un clic (portail Stripe). Pages radar-bourse-plus.html, merci-plus.html, academie-plus.html, plus/*.html (parcours « Analyste » : lire un bilan, DCF, pièges statistiques), cgv.html. Académie gratuite : 3 grandes leçons par jour (compteur sur l'appareil). Rien n'est vendu tant que RADAR_PLUS_API et l'identité du vendeur (VENDEUR_NOM, VENDEUR_SIRET, VENDEUR_ADRESSE, VENDEUR_EMAIL) ne sont pas réglés : voir TUTO_ABONNEMENT.md.
- **Version 105 (étape 1 : nettoyage)** : la grille de 100 points de l'analyse devient une barre simple avec le chiffre en grand ; en mode simple, Défi, pronostic et portefeuille sont repliés (un clic les ouvre, les liens du menu les ouvrent tout seuls) : accueil mobile de 13 400 à 11 800 px ; audit de sécurité des pages (textes externes échappés, liens d'actus filtrés, codes d'abonnement signés) : rien à corriger.
- **Version 106 (tout d'un coup)** :
  - *Analyse approfondie à la demande* (analyse-approfondie.html, bourse_bot/analyse_profonde.py, .github/workflows/analyse.yml) : le visiteur choisit n'importe quel titre ; le serveur Radar Bourse+ lance le calcul sur GitHub Actions (rien ne tourne sur le PC) ; rapport : situation, fourchettes 1 semaine / 1 mois / 3 mois avec leur réussite passée sur ce titre (walk-forward), 3 000 simulations Monte-Carlo par blocs, modèle de direction testé année par année contre la réponse naïve (pas de « sens » affiché s'il ne la bat pas assez), pires chutes et récupérations, bêta, saisonnalité, chiffres de l'entreprise. Quotas : 1 gratuite par appareil (et 3 par connexion internet et par an, IP jamais gardée en clair), illimité pour les abonnés (garde-fou 10 par jour). Bouton sur chaque fiche.
  - *Installation en un script* : installer_abonnement.bat (Stripe : produit 2 €/mois + portail de résiliation ; Cloudflare : serveur, mémoire des quotas, secrets ; GitHub : variables et secret chiffré), idempotent, aucune clé gardée sur le disque.
  - *Comptes* : « Mon statut » dans Mon espace (classique ou Radar Bourse+, essai, ce qui est inclus) ; le code d'abonnement et les analyses suivent le transfert d'appareil.
  - *Séance d'amélioration de l'IA* : l'entraînement GitHub accepte maintenant « expert » (≈ 2 h 30, 120 essais) depuis le bouton Run workflow ; adoption seulement si prouvé sur des années jamais vues (comme avant).
- **Version 107 (tout gratuit)** : la vente (Radar Bourse+, qui demande un SIRET) est mise de côté, rien n'est supprimé : elle ne revient que si la variable GitHub RADAR_VENTE vaut 1 (et l'identité du vendeur est réglée). En attendant : plus aucune limite (Académie illimitée, plus de « 3 leçons par jour »), le parcours Analyste est publié en entier et gratuitement (bon pour Google : 3 vrais cours avancés indexables, liés depuis l'Académie et llms.txt), pas de page d'offre ni de liens vers la vente. L'analyse approfondie passe en mode gratuit (3 par jour et par personne, sans compte) ; elle n'apparaît sur le site (page, menu, bouton des fiches) qu'une fois son serveur installé avec installer_abonnement.bat (choix 1 = GRATUIT, sans Stripe ni SIRET).
- **Version 108 (soutien discret)** : lien « Soutenir le projet » facultatif, sans contrepartie (dons libres, pas d'entreprise nécessaire ; revenus à déclarer aux impôts), affiché en petit dans le pied de page, la ligne des crédits de l'appli et une phrase de la page À propos. Il n'apparaît que si la variable GitHub RADAR_SOUTIEN contient un lien Ko-fi, Tipeee, Buy Me a Coffee, Liberapay ou paypal.me (tout autre lien est refusé).
- **Version 109 (correctif)** : rendement du dividende faux sur certaines fiches (Apple affichait 31 % au lieu d'environ 0,3 %) : recalculé à partir du dividende annuel et du cours ; un rendement incohérent n'est plus affiché. Nouveau cache des chiffres d'entreprise, pour que les fonds propres et le price-to-book apparaissent dès la prochaine mise à jour.
- **Version 110 (réanalyse à la demande, tout de suite)** : l'analyse approfondie marche maintenant SANS serveur, directement dans le navigateur du visiteur, en 2 secondes, gratuite et sans limite, sur tous les titres suivis (actions, ETF, cryptos, or) : fourchettes 1 semaine / 1 mois / 3 mois testées sur le passé du titre (walk-forward), 3 000 simulations Monte-Carlo par blocs, avis de l'IA du radar avec sa fiabilité réelle, pires chutes, bêta, saisonnalité, chiffres de l'entreprise. Page analyse-approfondie.html, bouton « 🔬 Analyse approfondie » sur chaque fiche (le rapport se lance tout seul), lien dans le menu. Si le serveur (installer_abonnement.bat) est installé un jour, la page bascule sur la version serveur (20 ans d'historique, n'importe quel symbole).
- **Version 111 (visites et dons)** : dons plus clairs mais sans pop-up : encart « ☕ Radar Bourse est gratuit… Soutenir le projet » en bas de chaque fiche, à la fin de chaque analyse approfondie et sur l'Académie, ligne sous les chemins de l'accueil, ☕ dans le pied de page ; chaque clic est compté dans GoatCounter (soutien/clic). Pour les visites : pages « La Bourse en <mois> » (mois en cours et mois suivant, ex. bourse-en-decembre.html : part des hausses et variation moyenne de ce mois sur tous les titres, CAC 40 / S&P 500 / bitcoin / or année par année, avec mise en garde sur le petit échantillon), lien du mois suivant dans le menu ; bouton « Partager ce rapport » sur l'analyse approfondie (compté, lien ?t=… qui relance l'analyse) ; 5e chemin « Analyser un titre » sur l'accueil.
- **Version 112 (analyse approfondie maximisée)** : 3 ans de cours au lieu d'un an et demi (rendements quotidiens du site raccordés au cours exact) ; fourchettes avec un plancher d'agitation (0,8 × l'agitation habituelle) et des seuils par horizon (semaine 10/90, mois 9/91, trimestre 6/94) choisis sur la période la plus ancienne puis vérifiés sur la plus récente. Test sur les vrais cours de 471 titres (walk-forward) : fourchette tenue, avant → après — semaine 77,8/77,6/79,5/78,2 → 78,7/81,0/80,2/80,8 % ; mois 73,7/75,2/76,2/65,7 → 76,9/81,5/80,0/71,2 % ; trimestre 65,5/74,1/72,8/50,2 → 74,4/85,5/86,3/63,1 % (actions puis cryptos, période ancienne puis récente) : mieux partout, aucune case ne recule. Nouveau : phrase-verdict en haut, alerte « résultats dans N jours », vraies prévisions vérifiées du titre (direction et fourchette, dès 5 cas), comparaison avec 3 titres proches (même secteur), détail replié ; l'analyse marche aussi sur les ~2 000 fiches simples (2 ans de cours compacts dans donnees-e/, bouton sur chaque fiche simple, recherche par nom). Testé honnêtement et NON adopté : faire voter 7 méthodes (tendance, momentum, RSI…) pour la direction, avec ou sans « ne répondre que quand c'est sûr » — jamais mieux que la réponse naïve (ex. actions dernière année : naïf 53,2 %, vote 51,4 à 53,2 %).
- **Version 113 (après la mise à jour Google de novembre 2026)** : diagnostic dans la Search Console — avant la mise à jour (3-14/11), les ~2 000 fiches simples en anglais (en/stocks) faisaient 73 % des impressions (7 209) pour 2 clics, en positions 40 à 70 ; après le 15/11, impressions du site ÷ 5, pages toujours indexées (4 480) mais plus montrées : signe d'un site jugé « contenu fabriqué en masse ». Corrections : fiches simples anglaises et 450 pages « X ou Y » (comparer/) en noindex, follow et retirées du sitemap (toujours en ligne pour les visiteurs) ; fiches simples françaises enrichies de chiffres propres à chaque titre, calculés sur ses 2 ans de cours (fourchette à un mois testée sur son passé, pire chute et rattrapage, risque de chute de 10 %, mois en hausse) + une question fréquente de plus ; plus de lien hreflang vers les pages anglaises non indexées. Une remontée après une mise à jour principale prend en général des semaines, souvent jusqu'à la suivante : rien n'est garanti.
- **Version 114 (menus, cryptos, mises à jour plus régulières)** : menu de gauche des Pronos : « Réanalyser un titre », « Les grandes Bourses » et « Soutenir le projet ☕ » ; menu de l'Académie : « Soutenir le projet ☕ » et « Réanalyser un titre ». Prédiction crypto : les 10 grandes cryptos en cartes (mini-graphique, avis, agitation, bouton 🔬 Réanalyser) + 🔬 à côté de chaque crypto du tableau ; bouton 🔬 Réanalyser sur chaque carte des grandes Bourses, du top 10 et de l'or. 125 cryptos de plus (357 au total), vérifiées le 27/11/2026 chez Binance (paire USDT active, plus d'un an d'historique, au moins 50 000 $ échangés par jour). Bug corrigé : API3 et C98 étaient cherchées sous « API » et « C » (une autre crypto) ; seuls les numéros de Yahoo (4 chiffres et plus) sont retirés. L'entraînement de l'IA a sa propre file d'attente : il ne bloque plus les mises à jour horaires du site (cause du bandeau « les prévisions datent de 7 heures »). Mots-clés : surnoms des nouvelles cryptos (jeton PSG, Barça, BitTorrent, Nano, Baby Doge…), mots-clés propres à l'analyse approfondie, aux grandes Bourses et à la prédiction crypto (graphique crypto, top 10 crypto…), fiche « WebApplication » gratuite pour Google sur l'analyse approfondie, llms.txt à jour (analyse sur 2 000 titres, grandes Bourses).
- **Version 115 (contrôle des données plus juste)** : le bandeau « 60 titres ont des données à vérifier » venait surtout de fausses alertes. Un seul gros saut sur un an suffisait (vraies envolées de petites cryptos, d'Abivax…) : maintenant on ne signale que la signature d'une erreur de données, l'aller-retour (saut énorme effacé le lendemain), ou 4 gros sauts et plus. Comparaison avec Binance seulement sur les paires qui s'échangent vraiment (XMR et EOS sont suspendues chez Binance : vieux prix figé, « écart de 1103 % »). Les cours minuscules (BTTC) ne sont plus « figés ». Vraie erreur trouvée : Yahoo donnait pour Coin98 (C98) le cours d'un homonyme (0,064 $ au lieu de 0,009 $) : C98 est maintenant pris chez Binance.
- **Version 116 (plus de 10 000 cryptos dans la réanalyse)** : toute crypto connue de CoinGecko (plus de 10 000) s'analyse dans la page d'analyse approfondie : on tape son nom, le navigateur du visiteur demande un an de cours quotidiens à CoinGecko (pas de calcul ni de page en plus côté site, aucun risque avec Google), même rapport (fourchettes testées, 3 000 simulations, pires chutes, lien avec le bitcoin, comparaison avec Bitcoin, Ethereum, Solana), alerte « petite crypto » sous 1 M$ échangés par jour ou 20 M$ de capitalisation, liste « ce n'est pas la bonne crypto ? » pour les homonymes, message clair si CoinGecko est saturé. Nouvelle page « Analyser une crypto » (analyser-une-crypto.html) : les ~1 000 plus grandes cryptos (CoinGecko, une fois par jour, copie de secours dans historique/coingecko_top.json), chacune analysable en un clic, recherche dans la liste, mots-clés ; liens depuis le menu, la prédiction crypto et llms.txt. 20 cryptos célèbres de plus dans le radar avec avis de l'IA (377 au total) : Hyperliquid, LEO, OKB, Cronos, Mantle, Bitget Token, KuCoin Token, GateToken, XDC, Flare, Pi Network, Aerodrome, Fartcoin, Brett, Popcat, Helium, Bitcoin SV, Akash, MEW, SPX6900 (cours CryptoCompare ; écartées automatiquement si moins d'un an d'historique fiable), avec leurs surnoms en mots-clés.
- **Version 117 (lenteurs et bugs du menu)** : mesures sur l'accueil, téléphone moyen simulé (processeur 4× plus lent) — avant : 26 000 éléments dans la page, 1,2 s de blocage d'un coup (les appuis sur le menu ne répondaient pas pendant ce temps), chargement 3,0 s, page qui « saute » (CLS 0,93) ; après : 6 100 éléments, 0,47 s de blocage au plus, chargement 1,5 s, plus de saut. Corrections : le tableau « Tous les titres » ne construit que 25 lignes tant qu'on n'a pas demandé la liste complète (avant : ~19 000 éléments cachés à chaque chargement) ; la carte du marché n'est dessinée que quand on l'ouvre ; mode simple et thème posés avant le premier affichage ; place réservée sous « Radar Bourse » pour la date de mise à jour (l'en-tête grandissait et tout descendait). Bug du bouton « Menu » : chaque ouverture de l'écran d'accueil ajoutait une nouvelle série d'écouteurs (flèches qui sautaient plusieurs cartes, clics traités plusieurs fois, menu de plus en plus lent) : posés une seule fois. Symboles API3, C98, BROCCOLI714 affichés correctement.
- **Version 118 (visibilité)** : d'après les vraies recherches de la Search Console (28 jours) : sur les fiches, le titre Google donne maintenant le chiffre de l'IA (« Action LVMH (MC) : prévision décembre 2026 (IA ↑ 56 %) », « Prédiction Bitcoin (BTC) décembre 2026 : IA ↑ 51 % ») et, à partir du 20, le mois suivant (c'est lui que les gens cherchent en fin de mois) ; nouvelle page « Mettre l'avis de l'IA sur ton site » (integrer.html) : aperçu et code à copier des encadrés (n'importe quel titre suivi), chaque intégration étant un lien vers le site ; lien dans le menu « Le site ». Constat honnête : la plupart des recherches françaises nous placent entre la 40e et la 70e position (page 5 à 7 de Google) : le titre ne suffit pas, il faut surtout des liens et des mentions venant d'autres sites (annuaires d'outils IA, encadrés, réseaux).
- **Version 119 (communauté : comptes et commentaires)** : constat GoatCounter (14-28/11) : 1 790 visites, mais 36 % seulement de France (le reste : Bangladesh, Argentine, Inde, Pakistan, Brésil, presque tout sur ordinateur Windows : probablement des robots) ; ce qui retient : « Si j'avais investi », le simulateur, l'Académie. Nouveau (s'active seulement une fois installé avec installer_communaute.bat, voir TUTO_COMMUNAUTE.md) : serveur Cloudflare gratuit (serveur_communaute/worker.js) ; comptes pseudo + mot de passe sans e-mail (empreinte PBKDF2-SHA256 100 000 tours, sel par compte, code de secours affiché une fois, 5 comptes par jour et par connexion, essais limités) ; commentaires en bas de chaque fiche et page « Discussions » (4 salons) : liens, adresses, Telegram et insultes refusés automatiquement (mots entiers : « réputé » passe), 30 s entre deux messages, 20 par jour, signalement (caché après 3), suppression par l'auteur ; « Mon compte » : sauvegarder / récupérer sa progression (Académie, portefeuille, favoris…) sur tous ses appareils, déconnexion, suppression totale du compte (RGPD) ; règles de la communauté et données enregistrées (regles-communaute.html) ; modération (moderation.html, non indexée) avec ta clé : signalés, récents, supprimer, rétablir, suspendre. Liens dans le menu de gauche, le menu Plus, l'Académie et Mon espace. Testé : 35 vérifications du serveur et un parcours complet dans le navigateur (inscription, commentaire, lien refusé, signalement, sauvegarde puis récupération sur un autre appareil, modération).
- **Version 120 (Académie qui fait revenir)** : constat GoatCounter (30 jours) : accueil de l'Académie 78 visites → test de niveau 33 → chapitre 1 : 21 → chapitre 2 : 8 seulement. Nouveau : fin de chapitre avec la carte du chapitre suivant (titre, résumé, durée, « Commencer maintenant ») ; « Une question sur ce chapitre ? » (commentaires) sous chaque leçon ; rappel de série (« Ta série de N jours s'arrête ce soir ») sur l'Académie et, flottant (sans faire bouger la page), sur l'accueil ; classement de la semaine (points gagnés depuis lundi, avec un compte ; envoyés au plus toutes les 5 min, plafonnés à 5 000 ; nouvelles adresses /xp et /classement du serveur) sur l'accueil de l'Académie et le profil ; certificat de l'examen en image 1 200 × 630 (pseudo pré-rempli) à télécharger ou partager (partage natif, sinon LinkedIn), compté dans GoatCounter ; parcours par objectif (formation/objectifs.html : premier PEA, premier ETF, bitcoin sans arnaque ; chapitres validés cochés tout seuls) ; cas pratiques réels (formation/cas-reel-mc-pa / btc-usd / cw8-pa : vrais chiffres du jour et 5 questions corrigées, différentes chaque jour). Mise à jour du serveur : relancer installer_communaute.bat avec un nouveau jeton Cloudflare (le jeton GitHub n'est plus demandé). Testé : 41 vérifications du serveur, parcours navigateur (série, classement, objectifs, cas réel, leçon, accueil).
- **Version 121 (connexion avec Google)** : bouton « Continuer avec Google » sur Mon compte (Google Identity Services, fenêtre Google) ; le serveur vérifie lui-même le jeton d'identité (signature RS256 avec les clés publiques de Google, destinataire = ton ID client, émetteur Google, date d'expiration) ; à la première connexion on choisit un pseudo et on accepte les règles ; ni l'e-mail ni le nom ni l'identifiant Google ne sont gardés (seulement une empreinte salée) ; un compte Google n'a ni mot de passe ni code de secours ; la suppression du compte efface aussi le lien Google. S'active quand config.GOOGLE_CLIENT_ID est rempli (ID client public) et que le serveur est réinstallé avec cet ID (installer_communaute.bat le demande). Testé : 14 vérifications (fausse signature, jeton modifié ou expiré, mauvais destinataire ou émetteur refusés) + parcours navigateur.
- **Version 122 (compte en haut à droite, nombre de membres)** : comme dans les jeux en ligne, le compte est en haut à droite de chaque page (accueil, fiches, Académie) : avatar rond à l'initiale et couleur propres au pseudo + pseudo (icône seule sur téléphone), ou « Se connecter » ; lu dans le navigateur, sans appel au serveur (aucun ralentissement). Modération : nombre exact de comptes (recompté), inscrits en 24 h et en 7 jours, inscrits via Google, liste des 30 derniers inscrits. Discussions : « 👥 N membres dans la communauté ». Serveur : compteur de membres, adresse publique /stats. Nécessite de relancer installer_communaute.bat (même relance que pour le classement et Google).
- **Version 123 (connexion par e-mail)** : on peut créer son compte avec une adresse e-mail (facultative) et se connecter avec « pseudo ou e-mail » ; ajout/changement de l'e-mail depuis Mon compte. L'e-mail n'est jamais gardé en clair (empreinte salée seulement) : le site ne peut ni l'afficher ni écrire aux membres. Mot de passe oublié : toujours le code de secours (aussi avec l'e-mail). Google reste prêt (il faut l'ID client). Nécessite de relancer installer_communaute.bat.
- **Version 124 (mises à jour vraiment horaires, sondage des membres)** : bug corrigé : GitHub sautait la plupart des lancements horaires (3 ou 4 par jour au lieu de 24, site parfois vieux de 6 h). Deux créneaux par heure (:17 et :47) dans une file à part, qui ne peut plus annuler le calcul du soir ni celui d'une nouvelle version. Fiches : « Et toi, tu vois X monter ou baisser ? » (vote des membres, compte requis, changeable), résultat affiché à côté de l'avis de l'IA ; page Discussions : les titres les plus votés du mois. Nécessite de relancer installer_communaute.bat pour le vote.
- **Version 125 (se faire réévaluer par Google)** : chute du 15/11/2026 (position moyenne 40 → 72 sur tout le site, aucune action manuelle, aucun blocage technique), probablement la mise à jour de Google de novembre + la panne d'avis de la v88 (14 → 19/11). Les ~2 200 fiches simples françaises (648 impressions, 0 clic en 28 jours ; 2 463 pages « découvertes, non indexées ») passent en noindex et sortent du plan du site : Google ne juge plus que les vraies fiches, les guides et l'Académie. Fiches complètes : carte d'identité réelle de l'entreprise (siège, effectif, site officiel), FAQ moins répétitive (une seule question « Faut-il acheter », réponses génériques raccourcies). Pages trop courtes (guides FR et EN de ~200 mots, lexique, mini-leçons : 0 impression en 28 jours) en noindex tant qu'elles ne sont pas enrichies ; le plan du site ne propose plus jamais une page en noindex (≈ 1 150 adresses au lieu de 3 874). Préparation de la mise à jour de Google de décembre 2026 (annoncée, date non fixée).
- **Version 126 (finitions d'interface)** : en-tête de l'accueil corrigé sur les petits téléphones (360-375 px : le titre passait sous les boutons ; 320 px : recherche sur sa propre ligne) ; sur ordinateur, « Plus ▾ » ne prend plus une ligne entière ; barre de liens des fiches au style unique (fini les liens bleus et dorés) ; bouton « Découvrir le site » visible seulement en haut de page (il cachait du texte) ; carte de bienvenue plus compacte sur téléphone ; fiche : la barre hausse/stable/baisse est présentée comme un 2e calcul (« 54 chances » puis « 47 % hausse » ne se contredisent plus) ; « Analyser une crypto » sans « (10 000+) » qui cassait la ligne ; pages « La Bourse en <mois> » : réponse détaillée « Faut-il investir en <mois> ? » calculée sur les données (comparaison avec les autres mois, actions contre cryptos), pour la mise à jour Google de décembre qui vise les questions longues.
- **Version 127 (Radar Bourse+ par Ko-fi, et maillage pour Google)** : abonnement à 2 € par mois vendu par Ko-fi (voir TUTO_ABONNEMENT_KOFI.md), invisible tant que la vente n'est pas activée avec une micro-entreprise (nom, SIRET, adresse, e-mail : installer_communaute.bat). Le serveur reçoit le paiement de Ko-fi (jeton vérifié, chaque paiement compté une seule fois), relie l'abonné à son compte par l'e-mail (l'abonnement attend si le compte n'existe pas encore) et donne 34 jours d'accès. Gratuit : 5 grandes leçons par jour à l’Académie (au lieu de 3). Radar Bourse+ : Académie sans limite, parcours Analyste (lire un bilan, valoriser une entreprise, pièges statistiques ; le contenu reste dans le serveur, jamais dans les pages publiques), badge ★ Radar+ dans les commentaires, statut dans Mon espace. Google : titres trop longs raccourcis (88 → 10 pages au-delà de 65 caractères), descriptions coupées proprement, bloc « Autres classements » sur les 28 classements et « La Bourse, mois par mois » sur les pages de prévisions (pages presque sans liens internes), plus jamais de page pour le secteur de démonstration.
- **Version 128 (Google se concentre sur les vraies pages)** : la Search Console montrait 1 511 pages « découvertes, non indexées », dont des pages clés (Nvidia, Tesla, Apple, LVMH, BNP, les classements, les guides), pendant qu'environ un tiers des pages indexées étaient des fiches traduites automatiquement (26 langues, en noindex depuis la v97, quasiment zéro visite). Ces ~12 000 fiches traduites ne sont plus générées (le site passe d'environ 14 600 à 2 400 pages) : Google les verra disparaître et passera son temps d'exploration sur les fiches françaises et anglaises. Les pages d'accueil par langue restent et renvoient vers les fiches françaises ; balises hreflang et sélecteur de langue limités aux pages qui existent ; robots.txt : les vignettes à intégrer (widget/, en noindex) ne sont plus explorées.
- **Version 128 bis (alertes : faire revenir les visiteurs)** : notifications sur téléphone et ordinateur, sans compte, sans e-mail et sans service extérieur payant. Sur chaque fiche, « M'alerter pour <action> » (l'ajoute aux favoris) ; dans Mon espace, « Mes alertes » (activer / couper). Le serveur de la communauté crée lui-même ses clés de notification (la clé privée ne quitte jamais Cloudflare), garde les abonnements (adresse technique du navigateur + favoris, rien d'autre) et, toutes les 30 minutes, lit notifs.json publié par le site : le point de la semaine (à tous) et, le soir après la clôture, un seul message par personne pour ses favoris qui ont bougé de plus de 4 % (8 % pour une crypto). Jamais deux fois le même message, jamais d'ancien message à un nouvel abonné, au plus 40 envois par passage (limite gratuite de Cloudflare), abonnements expirés supprimés. Sur iPhone, il faut d'abord ajouter le site à l'écran d'accueil (expliqué sur la page). Chiffrement vérifié par une implémentation indépendante (travail/test_push.mjs, 21 tests) ; parcours testé dans le navigateur (travail/t128.mjs). S'active en relançant installer_communaute.bat.
- **Version 129 (accessibilité, bugs, marketing)** : audit automatique (axe-core, normes WCAG 2.1 AA) de 40 pages types sur ordinateur et téléphone, puis corrections : textes blancs sur bleu clair illisibles en mode sombre (boutons, onglets : texte foncé sur l'accent), pieds de page trop pâles, lien-icône « Réanalyser » distinguable, points du graphique de l'accueil nommés comme leur étiquette visible, deux zones de recherche de l'accueil nommées, titre principal de l'accueil gardé pour les lecteurs d'écran sur ordinateur, bloc « Partager » dans un repère, cases d'en-tête de tableau vides remplies, calendrier mensuel défilable au clavier, menus de l'Académie aux noms distincts (restent 0 problème sur les pages du build). Bugs : texte de confidentialité devenu faux (« aucun compte ») réécrit pour dire exactement ce que garde le serveur (compte facultatif, alertes), « Rien n'est envoyé » de Mon espace corrigé, traductions anglaises à jour ; aucun lien interne cassé sur les 2 300 pages. Marketing : « 🔔 Alertes sur ton téléphone » sur l'accueil, raccourci « M'alerter si … bouge fort » en haut de chaque fiche, bouton « 📲 Installer Radar Bourse » (Chrome, Edge, Android) dans Mon espace et sur les fiches : une icône sur l'écran d'accueil fait revenir.
- **Version 130 (tout en une fois)** : mettre_a_jour.bat propose aussi, une seule fois, la mise à jour du serveur de la communauté (installer_communaute) juste avant la mise en ligne : connexion Google et par e-mail, vote, alertes. Réussie, elle n'est plus jamais redemandée (fichier communaute_v130.ok) ; refusée ou en échec, la mise en ligne du site continue normalement et l'étape est reproposée la fois suivante.
- **Version 131 (Bing)** : radarbourse.fr ajouté à Bing Webmaster Tools (importé depuis la Search Console : il n'y avait que l'ancienne adresse GitHub, d'où zéro impression sur Bing), plan du site importé, 83 pages clés soumises. IndexNow : au lieu d'envoyer chaque soir les 1 150 pages (Bing le déconseille), seulement les pages modifiées du jour : les pages principales chaque soir, les fiches une fois par semaine chacune (≈ 200 par jour). Installateurs : un collage raté avec Ctrl+V dans un champ caché (caractère invisible) est détecté et redemandé, au lieu d'être refusé par Cloudflare.
- **Version 132 (IA : fourchettes selon la nervosité du marché ; alertes de prix)** : IA : nouvelle candidate (piste n° 2 du grand bilan) — un élargissement des fourchettes appris à part pour les jours où tout le marché du titre est agité (cryptos et actions séparément), mesuré chaque soir sur la moitié jamais vue. Adoptée automatiquement SEULEMENT si les fourchettes tiennent mieux leurs 80 % jours calmes et jours nerveux comptés à part ET qu'aucune année ne recule ; sinon rien ne change. Résultat affiché sur la fiche technique de l'IA. Testée sur des données fictives (adoptée quand l'effet existe, refusée quand il n'existe pas ou qu'une année recule) : le vrai verdict viendra du calcul du soir sur les vraies données. Nouveauté : alertes de prix (« préviens-moi si Renault passe sous 25 € »), réglées sur chaque fiche, listées et supprimables dans Mon espace, envoyées une seule fois par le serveur (cours publiés dans notifs.json, 31 tests serveur, parcours testé dans le navigateur).
- **Version 133 (bugs d'indexation)** : la Search Console listait des adresses impossibles comme « titres/${t.s}.html » : Google lisait les modèles d'adresses écrits dans le code des pages (simulateurs, Mon espace, analyse approfondie, page 404) et les explorait pour rien. Ces adresses sont maintenant construites autrement, invisibles pour les robots (aucune n'est plus présente dans les pages générées). Vérifié en ligne : serveur de la communauté à jour (alertes, vote, connexion Google et e-mail répondent), bouton Google affiché, aucune erreur sur l'accueil ni sur les fiches. Search Console : Nvidia et Microsoft désormais indexées après les demandes, nouvelles demandes d'indexation.
- **Version 134 (IA : fourchettes v2, réglées marché par marché)** : diagnostic sur les vraies prévisions (20 octobre → 14 novembre 2026, ~3 300 vérifiées) : la fourchette « 8 fois sur 10 » a tenu 79 % du temps pour les actions (promesse tenue) mais seulement 56 % pour les cryptos, et quand elle rate, le prix finit presque toujours en dessous (baisse générale des cryptos). Nouvelle candidate testée chaque soir : un élargissement par case (cryptos ou actions × jour calme ou nerveux), avec le bas et le haut réglés séparément si cela fait mieux sur une période de choix à part. Adoptée seulement si, sur la moitié jamais vue : plus juste dans les 4 cases, pas de recul au total, aucune année qui recule, et ni les actions ni les cryptos ne s'éloignent de 80 % (sinon on garde la méthode actuelle, ou celle de la version 132 si elle a gagné). Test sur données fictives : cryptos 61 % → 81 %, actions 91 % → 78 % ; refusée quand il n'y a rien à corriger. Affichage : la page Résultats et la fiche technique donnent la fourchette réelle marché par marché et de quel côté elle rate ; chaque fiche donne le chiffre réel de son propre marché (actions ou cryptos) au lieu de la moyenne des deux.
- **Version 135 (moins de pages, mais meilleures)** : la Search Console montre que les impressions sont passées d'environ 2 000 par jour (10-14 novembre) à 20-50 par jour à partir du 15 novembre, en même temps que la mise à jour principale de Google de novembre 2026 (10 → 24 novembre). Réponse : (1) seules les fiches du « noyau » restent proposées à Google — actions françaises, européennes, américaines, du monde, ETF et les 30 plus grosses cryptos ; les ~200 fiches de petites cryptos, presque identiques, restent en ligne mais en « noindex » (en français comme en anglais) : 750 adresses dans le plan du site au lieu de 1 150 ; (2) chaque fiche montre maintenant « Les dernières prévisions sur X, vérifiées » : une prévision par semaine, l'avis de l'IA, la variation réelle 20 séances plus tard, juste ou raté, fourchette tenue ou non (contenu que personne d'autre n'a) ; (3) à partir de novembre, la question « Quelle est la prévision pour X en 2027 ? » (ce que les gens tapent en fin d'année) et la page Prévisions titrée 2027 ; (4) bugs : texte du bandeau de consentement trop pâle (contraste), transitions de page interrompues qui laissaient une erreur dans la console.
- **Version 136 (plus de 1 000 cryptos, interface, animations)** : (1) nouveau module `cryptos_plus.py` : le classement CoinGecko (API gratuite sans clé, relu une fois par semaine, 6 pages de 250) moins les stablecoins et les jetons « emballés » ; cours Yahoo sur deux ans (au moins un an d'historique), avec un garde-fou : si le prix de Yahoo ne colle pas à celui de CoinGecko (moins de la moitié ou plus du double), la crypto est écartée (même symbole, autre crypto). Chaque crypto a une fiche simple FR + EN (cours, graphique, variations 24 h / 7 j / 30 j / 1 an, rang, capitalisation, agitation, fourchette observée, FAQ, cryptos voisines du classement), en « noindex » comme les autres fiches simples ; elles sont aussi dans la recherche du site. (2) Nouvelle page « Toutes les cryptos » (et en/all-cryptos.html), proposée à Google : un tableau de toutes les cryptos (celles suivies par l'IA avec leur flèche ↑/↓, puis les autres), triable par colonne et filtrable, dans le menu. (3) Sur toutes les pages, un petit fichier `plus-<empreinte>.js` (chargé en différé) : barre collante sur les fiches (nom, cours, variation, avis de l'IA, ☆ Suivre, 🔔 Alerte), bouton « ☆ Suivre » sous le titre (mêmes favoris que l'appli), « Tu as regardé récemment » en bas des fiches et sur l'accueil (gardé sur l'appareil seulement, bouton Effacer), et des animations : la courbe se trace, les barres se remplissent, les grands chiffres défilent — coupées si l'appareil demande moins d'animations ou avec « Sans animation ». Tests : `travail/t136ui.mjs` (16 vérifications), `travail/t136_cryptos.py`, accessibilité sans nouvelle erreur.
- **Version 137 (fidélisation, images pro, graphiques)** : diagnostic Search Console du 6 décembre : aucune action manuelle, mais **0 lien externe** vers le site (Google ne voit aucun autre site qui le recommande) — sur un sujet financier, c'est le premier frein ; les impressions restent vers 50 par jour, les clics remontent un peu. Changements : (1) accueil : trois portes d'entrée claires (Explorer les marchés, Apprendre la Bourse, S'entraîner sans risque) ; « Ton radar du jour » pour qui revient (pronostic à jouer et série, Académie à continuer, favoris, paris contre l'IA, défi du jour) ; les chiffres du site expliqués (titres analysés par l'IA chaque heure / fiches simples) ; (2) images de partage refaites : police du site (IBM Plex Sans, licence libre OFL, livrée dans `vendor/polices`), fond en dégradé avec halo, graphique dessiné en haute définition avec plus haut / plus bas, jauge des chances de hausse ; (3) Prédiction crypto : les barres de chances partent du milieu (50/50) au lieu de remplir toute la ligne ; mini-graphiques avec aire en dégradé, point du dernier cours, plus haut et plus bas ; (4) Défi du jour : « Défier un ami » (partage du score, WhatsApp, lien suivi) ; (5) Résultats réels : « Ce bilan est-il solide ? » avec une jauge selon la durée couverte (les prévisions d'un même jour ne sont pas indépendantes) ; (6) le compte des fiches inclut les cryptos en fiche simple.
- **Version 138 (listes en tableau de bord)** : la page « Tous les titres suivis » (titres.html) devient un tableau de bord : 4 chiffres clés (titres suivis, part vue en hausse par l'IA, part qui a monté sur un mois, variation médiane), graphique « ce que l'IA voit, marché par marché » (axe au milieu), filtres par marché, recherche, tri (nom, avis de l'IA, variation, agitation), et pour chaque titre une ligne visuelle : mini-graphique de 3 mois, cours, variation sur un mois en couleur, avis de l'IA en pastille (contour seul = confiance faible). La même ligne (`seo.liste_titres`) sert aux pages des marchés (marches/*.html, avec les mêmes chiffres clés). La page des thèmes passe en cartes vivantes : nombre de titres, part vue en hausse par l'IA (barre), variation médiane du mois, et les 4 avis les plus nets. Boutons enfoncés lisibles dans les deux thèmes (couleur --on-accent).
- **Version 139 (faire venir et revenir)** : (1) « Le radar du lundi » (`radar_lundi.py`) : la lettre de la semaine, en page (le-radar-du-lundi.html : 4 repères de la semaine, plus fortes hausses et baisses, ce que voit l'IA, le bilan honnête, le défi et le chapitre de la semaine) et en flux RSS radar-du-lundi.xml (un numéro par semaine) qu'un service « RSS vers e-mail » peut envoyer chaque lundi ; bouton d'inscription si la variable GitHub RADAR_NEWSLETTER contient l'adresse de la page d'inscription (services connus seulement) ; (2) Défi du jour : image du score 1 200 × 630 (« J'ai battu l'IA ! », justesse comparée) jointe au partage ou téléchargeable ; (3) « Teste-toi » sous 20 guides de débutants (`guides_quiz.py`, 2 questions vérifiées chacun, réponse expliquée) et « Passe à la pratique » vers l'outil ou le chapitre de l'Académie ; (4) pied de page : liens vers la lettre et vers « Mettre Radar Bourse sur ton site » (widgets) ; (5) accessibilité : ordre des titres de la page Défi du jour, contraste du lien « Les 4 choses à savoir ». Mesure de vitesse (téléphone moyen, 4G lente) : fiches et listes affichées en moins d'une seconde ; l'accueil (appli avec toutes les données) reste lourd (~400 ko compressés), à alléger plus tard en chargeant les détails à la demande.
- **Version 140 (accueil allégé, Bing, corrections)** : (1) l'accueil passe de 1,8 Mo à environ 140 ko (Bing signalait « Html size is too long ») : le code de l'appli, sa feuille de style et les données du jour vont dans `app.js`, `app.css` et `app-donnees.js` (même chose pour l'appli anglaise : `app-en.*`), appelés avec `?v=<empreinte>` (noms fixes : une page gardée quelques minutes en cache trouve toujours ses fichiers) ; la liste des titres est écrite en colonnes (les noms des champs ne sont plus répétés 470 fois), les listes du suivi inutiles à l'appli sont retirées et seules les alertes du détail arrivent avec la fiche : données de l'accueil ≈ 2 fois plus légères ; (2) IndexNow (Bing) : on n'envoie plus que les pages dont le texte a vraiment changé (`historique/dates_fond.json`, chiffres et cours exclus, au plus une fois par semaine par page, pages nouvelles tout de suite), comme Bing le recommande (« Avoid IndexNow Batch Mode ») ; (3) « Toutes les cryptos » : lecture des 2 500 premières de CoinGecko au lieu de 1 500 (seulement 727 avaient un an de cours chez Yahoo) ; (4) corrections : Coin98 s'affichait « C-USD » (symbole d'une autre crypto) et API3 « API » sur les pages fixes ; « En résumé » d'une fiche pouvait dire « légèrement à la hausse » sous un avis de l'IA « à la baisse » (même probabilité partout maintenant, en français et en anglais) ; le radar du lundi n'affiche plus deux listes vides les semaines sans avis net ; décimales à la française dans la saisonnalité ; le mode hors connexion garde aussi les nouveaux fichiers de l'appli.
- **Version 141 (les pages de l'année)** : `annee.py`. (1) « Bourse 2026 : le palmarès » (bourse-2026-palmares.html) et en anglais (en/stock-market-2026-winners-losers.html) : les titres suivis qui ont le plus monté et le plus baissé depuis le 1er janvier, marché par marché (graphique + tableaux), les repères CAC 40, S&P 500, bitcoin et or, part des titres en hausse, questions fréquentes (FAQPage) et une image de partage 1 200 × 630 (partage/palmares-2026.png) ; le résultat est gardé chaque jour dans historique/palmares_<année>.json, donc la page de l'année écoulée reste en ligne avec ses chiffres définitifs ; (2) « Bourse 2027 : que peut-on attendre ? » (bourse-2027.html, l'année suivante à partir d'octobre) : sur des dizaines d'années réelles (historiques Yahoo, cache d'une semaine .cache_etendu/annees_indices.json), part des années en hausse, médiane, meilleure et pire année, nombre d'années avec une baisse d'au moins 10 % en route, les 10 dernières années en graphique, et l'avis à un mois de l'IA sur le CAC 40 ; aucune prévision à un an ; (3) lien dans le menu et dans le radar du lundi.
