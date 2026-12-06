"""Version 139 : « Teste-toi » et « Pratique avec un outil » sous les guides les plus lus par les débutants.

Chaque guide se termine par 2 questions (réponse et explication au clic) et un lien vers l'outil ou le chapitre de
l'Académie qui permet de pratiquer tout de suite. Les réponses ont été vérifiées une par une ; aucune ne dépend d'un chiffre
qui change (cours, taux du moment).
Format : id du guide → (outil, [ (question, [choix], index de la bonne réponse, explication) ]).
"""

QUIZ = {
    "debuter-en-bourse": (
        ("Teste-toi sur un vrai graphique avec le Défi du jour", "defi-du-jour.html"),
        [("Avant d'investir en Bourse, que faut-il avoir en premier ?",
          ["Un compte chez plusieurs courtiers", "Une épargne de secours disponible", "Au moins 10 000 €"], 1,
          "Une épargne de secours (souvent 3 à 6 mois de dépenses) évite de devoir vendre au pire moment en cas de coup dur."),
         ("Quelle est l'erreur la plus fréquente des débutants ?",
          ["Investir petit et régulièrement", "Diversifier avec un ETF", "Vendre dans la panique après une baisse"], 2,
          "Vendre après une chute transforme une perte temporaire en perte définitive. Investir petit et régulièrement, c'est au contraire une bonne habitude.")]),
    "comment-choisir-action": (
        ("Apprendre à lire les comptes d'une entreprise (Académie)", "formation/lire-les-comptes.html"),
        [("Une action est « chère » quand…",
          ["son prix dépasse 100 €", "son prix est élevé par rapport aux bénéfices de l'entreprise", "elle a beaucoup monté cette semaine"], 1,
          "Le prix seul ne dit rien : une action à 500 € peut être bon marché et une action à 5 € très chère. On compare le prix aux bénéfices (le PER)."),
         ("Pourquoi éviter de tout miser sur une seule action ?",
          ["Parce que c'est interdit", "Parce qu'une seule mauvaise nouvelle peut faire perdre beaucoup", "Parce que les frais sont plus élevés"], 1,
          "Une entreprise peut chuter de 50 % sur une seule mauvaise nouvelle. Répartir sur plusieurs titres limite ce risque.")]),
    "etf-debutant": (
        ("Comprendre les ETF pas à pas (Académie)", "formation/etf-debutant.html"),
        [("Un ETF « MSCI World », c'est…",
          ["une seule grande entreprise américaine", "un panier de plusieurs centaines d'entreprises de pays développés", "un livret garanti"], 1,
          "Il réplique un indice qui contient environ 1 400 entreprises de pays développés : on achète tout le panier d'un coup."),
         ("Un ETF peut-il perdre de la valeur ?",
          ["Non, il est garanti", "Oui, il suit son indice à la hausse comme à la baisse", "Seulement s'il est en crypto"], 1,
          "Un ETF n'est pas garanti : s'il suit un indice qui baisse de 20 %, il baisse d'environ 20 %.")]),
    "interets-composes": (
        ("Calcule tes intérêts composés", "outils/interets-composes.html"),
        [("Les intérêts composés, c'est…",
          ["des intérêts qui rapportent à leur tour des intérêts", "des intérêts payés en plusieurs fois", "une taxe sur les gains"], 0,
          "Les gains de l'année s'ajoutent au capital et produisent eux-mêmes des gains l'année suivante : l'effet « boule de neige »."),
         ("Qu'est-ce qui renforce le plus l'effet des intérêts composés ?",
          ["Le temps", "Changer souvent de placement", "Regarder les cours chaque jour"], 0,
          "Plus l'argent reste placé longtemps, plus l'effet boule de neige est fort : 30 ans font bien plus que 3 fois 10 ans.")]),
    "rendement-dividende": (
        ("Le chapitre sur les dividendes (Académie)", "formation/dividendes.html"),
        [("Une action à 50 € verse 2 € de dividende par an. Son rendement est de…",
          ["2 %", "4 %", "25 %"], 1, "Rendement = dividende ÷ prix = 2 ÷ 50 = 0,04, soit 4 % par an."),
         ("Un rendement de dividende très élevé (15 %) est souvent…",
          ["une affaire en or garantie", "un signal d'alerte : le prix a chuté ou le dividende risque d'être coupé", "imposé à 0 %"], 1,
          "Un rendement énorme vient souvent d'un prix qui s'est effondré. Le dividende peut ensuite être réduit ou supprimé.")]),
    "per-action-chere": (
        ("Les ratios PER et rendement (Académie)", "formation/ratios-per-rendement.html"),
        [("Une entreprise vaut 200 € par action et gagne 10 € par action. Son PER est de…",
          ["10", "20", "200"], 1, "PER = prix ÷ bénéfice par action = 200 ÷ 10 = 20 : on paie 20 années de bénéfices actuels."),
         ("Un PER élevé signifie surtout que…",
          ["l'action va forcément baisser", "le marché attend une forte croissance des bénéfices", "l'entreprise est en faillite"], 1,
          "Un PER élevé reflète des attentes de croissance. Si elles ne se réalisent pas, la baisse peut être rude, mais rien n'est automatique.")]),
    "cac40-c-est-quoi": (
        ("Les indices CAC 40 et S&P 500 (Académie)", "formation/indices-cac40-sp500.html"),
        [("Le CAC 40, c'est…",
          ["les 40 plus grandes entreprises du monde", "un indice de 40 grandes entreprises cotées à Paris", "une banque française"], 1,
          "Le CAC 40 regroupe 40 grandes valeurs cotées à la Bourse de Paris (LVMH, TotalEnergies, Airbus…)."),
         ("Peut-on « acheter le CAC 40 » directement ?",
          ["Oui, avec un ETF qui le réplique", "Non, c'est impossible", "Seulement si on est une banque"], 0,
          "Un indice ne s'achète pas tel quel, mais un ETF qui le réplique permet d'acheter les 40 entreprises d'un coup.")]),
    "obligations-c-est-quoi": (
        ("Action, obligation, ETF, crypto : les différences (Académie)", "formation/action-obligation-etf-crypto.html"),
        [("Acheter une obligation, c'est…",
          ["devenir propriétaire d'une part de l'entreprise", "prêter de l'argent à une entreprise ou un État", "acheter une crypto"], 1,
          "L'obligation est un prêt : on reçoit des intérêts puis le capital à l'échéance, si l'emprunteur ne fait pas défaut."),
         ("Quand les taux d'intérêt montent, le prix des obligations déjà émises…",
          ["monte", "baisse", "ne bouge pas"], 1,
          "Les nouvelles obligations rapportent plus : les anciennes, moins intéressantes, perdent de la valeur sur le marché.")]),
    "analyse-technique-marche": (
        ("Les bougies et les tendances (Académie)", "formation/bougies-tendances.html"),
        [("Sur un graphique en bougies, une bougie verte (ou blanche) signifie que…",
          ["le prix a fini plus haut qu'il n'a commencé sur la période", "le volume a été élevé", "l'IA voit une hausse"], 0,
          "La bougie est verte quand la clôture est au-dessus de l'ouverture, rouge dans le cas inverse."),
         ("Une moyenne mobile 200 jours sert surtout à…",
          ["prédire le prix exact de demain", "voir la tendance de fond en lissant les à-coups", "calculer les impôts"], 1,
          "Elle lisse le bruit quotidien : un cours au-dessus de sa moyenne 200 jours indique une tendance de fond plutôt haussière.")]),
    "volatilite-crypto": (
        ("Volatilité et IA : ce que la machine prévoit vraiment (Académie)", "formation/volatilite-et-ia.html"),
        [("La volatilité mesure…",
          ["si le prix va monter", "l'ampleur des mouvements du prix, dans un sens ou dans l'autre", "le nombre d'acheteurs"], 1,
          "La volatilité dit de combien le prix bouge habituellement, pas dans quel sens."),
         ("Une crypto très volatile est…",
          ["plus sûre", "plus risquée : elle peut perdre beaucoup en peu de temps", "garantie de monter"], 1,
          "Plus un actif est volatil, plus ses chutes peuvent être brutales. C'est aussi ce que l'IA du radar prévoit le mieux.")]),
    "diversification": (
        ("Construire son portefeuille (Académie)", "formation/construire-son-portefeuille.html"),
        [("Diversifier, c'est…",
          ["acheter plusieurs fois la même action", "répartir son argent sur des placements qui ne bougent pas tous ensemble", "changer de courtier"], 1,
          "Des titres de secteurs ou de pays différents ne chutent pas tous en même temps : le portefeuille est moins secoué."),
         ("Dix actions de banques françaises, c'est un portefeuille…",
          ["bien diversifié", "peu diversifié : elles réagissent aux mêmes nouvelles", "sans risque"], 1,
          "Même secteur, même pays : une crise bancaire les toucherait toutes. La vraie diversification mélange secteurs et régions.")]),
    "dca-investissement-programme": (
        ("Simule « Si j'avais investi… »", "outils/si-javais-investi.html"),
        [("L'investissement programmé (DCA), c'est…",
          ["investir la même somme à intervalles réguliers", "tout investir le jour où le marché baisse", "emprunter pour investir"], 0,
          "On investit par exemple 50 € chaque mois, quel que soit le prix : on achète plus de parts quand c'est bas, moins quand c'est haut."),
         ("Le principal avantage du DCA est…",
          ["de garantir un gain", "d'éviter d'avoir à deviner le bon moment pour investir", "de supprimer les frais"], 1,
          "Personne ne sait choisir le meilleur moment. Le DCA lisse le prix d'achat, sans garantir de gain.")]),
    "stop-loss-utile": (
        ("Essaie le simulateur de stop-loss", "outils/simulateur-stop-loss.html"),
        [("Un ordre stop-loss sert à…",
          ["acheter automatiquement quand le prix baisse", "vendre automatiquement si le prix descend sous un seuil", "bloquer son compte"], 1,
          "Il limite la perte en déclenchant une vente si le cours passe sous le niveau choisi."),
         ("Un stop-loss placé trop près du prix risque de…",
          ["se déclencher sur un simple mouvement normal", "ne jamais se déclencher", "doubler les gains"], 0,
          "Sur un titre agité, un stop trop serré se déclenche sur le bruit quotidien, puis le cours remonte sans toi.")]),
    "krach-boursier": (
        ("Les krachs et les cycles de marché (Académie)", "formation/krachs-et-cycles.html"),
        [("Un krach boursier, c'est…",
          ["une baisse forte et rapide des marchés", "une hausse de 20 %", "la fermeture définitive de la Bourse"], 0,
          "C'est une chute brutale, souvent de plus de 20 % en peu de temps, comme en 2008 ou en mars 2020."),
         ("Après les grands krachs passés, les grands indices…",
          ["n'ont jamais remonté", "ont fini par remonter, parfois après plusieurs années", "ont toujours remonté en une semaine"], 1,
          "Les grands indices ont toujours fini par dépasser leurs sommets, mais cela a parfois pris des années. Rien ne garantit que ce sera le cas à l'avenir.")]),
    "frais-bourse": (
        ("Choisir son courtier (Académie)", "formation/choisir-son-courtier.html"),
        [("Pourquoi les frais comptent-ils autant sur le long terme ?",
          ["Ils ne comptent pas", "Ils se répètent chaque année et réduisent l'effet des intérêts composés", "Ils sont remboursés à la fin"], 1,
          "1 % de frais en plus par an, sur 20 ans, peut coûter près d'un cinquième du capital final."),
         ("Pour quelqu'un qui investit 50 € par mois, il faut surtout regarder…",
          ["les frais par ordre (courtage) sur les petits montants", "la couleur du site", "le nombre de cryptos proposées"], 0,
          "Un ordre à 5 € de frais sur 50 € investis, c'est 10 % de perdu d'entrée. Les petits montants demandent des frais bas.")]),
    "pea-ou-compte-titres": (
        ("PEA, compte-titres, assurance-vie (Académie)", "formation/pea-cto-assurance-vie.html"),
        [("Le principal avantage du PEA est…",
          ["une fiscalité réduite sur les gains après 5 ans", "l'accès à toutes les actions du monde", "une garantie du capital"], 0,
          "Après 5 ans, les gains ne supportent plus que les prélèvements sociaux, pas l'impôt sur le revenu."),
         ("Peut-on acheter des actions américaines en direct dans un PEA ?",
          ["Oui, sans limite", "Non, le PEA est réservé surtout aux actions européennes", "Seulement le lundi"], 1,
          "Le PEA accepte surtout les actions de l'Union européenne ; on peut toutefois y loger certains ETF éligibles qui suivent des indices mondiaux.")]),
    "ia-predire-bourse": (
        ("Les résultats réels de l'IA du site", "resultats.html"),
        [("Une IA peut-elle prédire la Bourse de façon fiable ?",
          ["Oui, à 95 %", "Non : sur le sens du prix, les meilleures IA font à peine mieux que le hasard", "Oui, si elle est payante"], 1,
          "Sur la direction du prix, l'IA du radar fait environ 57 % de bonnes réponses dans ses tests. Elle est bien meilleure pour prévoir l'agitation."),
         ("Comment vérifier les promesses d'une IA de Bourse ?",
          ["Croire les captures d'écran de gains", "Regarder des prévisions publiées avant le résultat, puis vérifiées, ratés compris", "Demander à l'IA elle-même"], 1,
          "Une prévision ne vaut que si elle est publiée avant et vérifiée après, avec tous les ratés. C'est ce que fait la page des résultats.")]),
    "arnaques-crypto": (
        ("Arnaques et pièges (Académie)", "formation/arnaques-et-pieges.html"),
        [("Quelqu'un promet 2 % de gain garanti par jour en crypto. C'est…",
          ["une bonne affaire", "presque sûrement une arnaque", "normal en crypto"], 1,
          "Aucun placement ne garantit 2 % par jour. Les rendements garantis et élevés sont le signe typique d'une arnaque."),
         ("Que ne faut-il jamais donner à personne ?",
          ["Son adresse de dépôt publique", "Sa phrase de récupération (12 ou 24 mots)", "Le nom de sa plateforme"], 1,
          "La phrase de récupération donne un accès total aux fonds. Aucun service sérieux ne la demande.")]),
    "bitcoin-prevision": (
        ("Le Bitcoin vu par l'IA, avec son historique vérifié", "titres/btc-usd.html"),
        [("Un « halving » du Bitcoin, c'est…",
          ["la division par deux de la récompense des mineurs", "la division par deux du prix", "une interdiction du Bitcoin"], 0,
          "Environ tous les 4 ans, la création de nouveaux bitcoins est divisée par deux. Son effet sur le prix n'est pas garanti."),
         ("Quel est le principal risque du Bitcoin pour un débutant ?",
          ["Il ne bouge jamais", "Des baisses de plus de 50 % se sont déjà produites plusieurs fois", "Il est garanti par l'État"], 1,
          "Le Bitcoin a déjà perdu plus de 70 % à plusieurs reprises : n'y mettre que de l'argent qu'on peut se permettre de perdre.")]),
    "perdre-argent-bourse": (
        ("La psychologie de l'investisseur (Académie)", "formation/psychologie-investisseur.html"),
        [("Peut-on perdre plus que sa mise en achetant des actions au comptant (sans levier) ?",
          ["Oui, sans limite", "Non, la perte maximale est la somme investie", "Seulement à Paris"], 1,
          "Sans levier ni vente à découvert, on peut tout perdre au pire, mais pas plus que la mise."),
         ("Qu'est-ce qui peut faire perdre plus que sa mise ?",
          ["Un ETF monde", "Les produits à effet de levier comme les CFD", "Un livret A"], 1,
          "Avec le levier, une petite baisse peut coûter plus que la somme engagée. La majorité des particuliers y perdent de l'argent.")]),
}


JS = r"""
(function(){
  document.querySelectorAll('.gq-q').forEach(function(q){
    var bon = +q.dataset.b;
    q.querySelectorAll('.gq-c button').forEach(function(b, i){
      b.addEventListener('click', function(){
        q.querySelectorAll('.gq-c button').forEach(function(x, j){ x.disabled = true; x.classList.toggle('ok', j === bon); });
        if(i !== bon) b.classList.add('ko');
        var r = q.querySelector('.gq-r'); r.hidden = false;
        r.querySelector('b').textContent = i === bon ? 'Bonne réponse ! ' : 'Pas tout à fait. ';
        try{ goatcounter.count({path: 'guide-quiz/' + (i === bon ? 'juste' : 'faux'), event: true}); }catch(e){}
      });
    });
  });
})();
"""

CSS = (".gq{margin:26px 0}.gq-q{padding:14px 16px;border:1px solid var(--line);border-radius:14px;background:var(--surface);margin:10px 0}"
       ".gq-q p{margin:0 0 10px;font-weight:600}.gq-c{display:flex;flex-direction:column;gap:6px}"
       ".gq-c button{font:inherit;text-align:left;padding:9px 12px;border-radius:10px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}"
       ".gq-c button:hover:not(:disabled){border-color:var(--accent)}.gq-c button.ok{border-color:var(--up);background:color-mix(in srgb,var(--up) 14%,transparent)}"
       ".gq-c button.ko{border-color:var(--down);background:color-mix(in srgb,var(--down) 14%,transparent)}.gq-c button:disabled{cursor:default;color:var(--ink)}"
       ".gq-r{margin:10px 0 0;font-size:15px}.gq-o{display:flex;gap:12px;align-items:center;padding:14px 16px;border-radius:14px;border:1px solid var(--accent);"
       "background:color-mix(in srgb,var(--accent) 8%,transparent);color:var(--ink);text-decoration:none;margin:12px 0}.gq-o b{display:block}"
       ".gq-o span{font-size:14px;color:var(--muted)}.gq-o i{font-style:normal;font-size:22px}")


def bloc(gid: str, e) -> str:
    """Le bloc HTML (questions + outil) d'un guide, ou une chaîne vide s'il n'en a pas."""
    d = QUIZ.get(gid)
    if not d:
        return ""
    (lib, lien), qs = d
    html = ["<style>" + CSS + "</style><section class='gq' aria-labelledby='gq-t'><h2 id='gq-t'>Teste-toi</h2>"]
    for q, choix, bon, expl in qs:
        html.append(f"<div class='gq-q' data-b='{bon}'><p>{e(q)}</p><div class='gq-c'>"
                    + "".join(f"<button type='button'>{e(c)}</button>" for c in choix)
                    + f"</div><p class='gq-r' hidden role='status'><b></b>{e(expl)}</p></div>")
    html.append(f"<a class='gq-o' href='../{e(lien)}'><i aria-hidden='true'>🎯</i><span><b>Passe à la pratique</b>{e(lib)}</span></a></section>"
                "<script>" + JS + "</script>")
    return "".join(html)
