# 🍽️ Quel restaurant ouvrir à Niamey, et où ?

Ce projet part d'une question simple que se pose tout futur restaurateur :
**« Quel type de restaurant ouvrir à Niamey, et à quel endroit, pour avoir le plus de chances de réussir ? »**

Pour y répondre, on a analysé **les fiches Google Maps de près de 500 établissements** de la ville :
leur type, leur note, leur nombre d'avis et leur position sur la carte.

👉 **[Voir le site du projet](https://blakro.github.io/Niamey_restaurants_analysis/)** : l'essentiel en une page, avec la carte
👉 **[Ouvrir la carte interactive](https://blakro.github.io/Niamey_restaurants_analysis/map_PORTFOLIO.html)** : tous les restaurants, filtrables par type, avec leur fiche
👉 **[Lire les résultats détaillés](RESULTATS.md)** : tous les chiffres et tableaux

![Tableau de bord](docs/figures/00_tableau_de_bord.png)

---

## 🔑 Ce que disent les données

<!-- RESULTATS:DEBUT -->

*Chiffres calculés automatiquement par `python run_pipeline.py` — ne pas modifier ce bloc à la main.*

Un mot vous échappe (« avis typiques », « simulations », « p »…) ? Voir le [petit glossaire](#-petit-glossaire).

1. **481 restaurants analysés** (sur 490 fiches Google Maps, après suppression des doublons et des commerces qui ne sont pas des restaurants).
2. **60 % des restaurants ont moins de 5 avis** : la réputation en ligne reste très peu développée à Niamey. Seuls 127 restaurants (26 %) ont une note vraiment solide (au moins 10 avis).
3. **85 des 86 restaurants notés 5★ ont 5 avis ou moins.** C'est pourquoi on utilise une *note corrigée*, qui ne se laisse pas impressionner par 1 ou 2 avis.
4. **Aucun type de restaurant n'est mieux noté qu'un autre** : les écarts de notes sont trop faibles pour être distingués du hasard (p = 0,35). Ce qui distingue les types de restaurant, c'est la **demande** (clients par établissement) et la **concurrence**.
5. **Types de restaurant les plus prometteurs** : **Boulangerie & pâtisserie** (13 établissements, 17,8 avis typiques chacun, dans le top 3 de 97 % des simulations) ; **Bar & lounge** (12 établissements, 12,5 avis typiques chacun, dans le top 3 de 93 % des simulations). À comparer avec 3,8 avis typiques pour un restaurant généraliste.
6. **Types de restaurant saturés** : **Burger & fast-food** (58 établissements, seulement 2,3 avis typiques chacun) et **Cuisine africaine & locale** (56 établissements, seulement 2,6 avis typiques chacun).
7. **Où ? Aucune zone ne se détache nettement.** 44 % des restaurants localisés se concentrent dans 2 grands pôles, **Château 1 · Issa Béri** (82 restaurants étalés sur 4 km, 6,7 avis typiques chacun) et **Dangawo · Terminus** (52 restaurants étalés sur 4 km, 3,8 avis typiques chacun). La différence d'avis entre les deux : écart non concluant, p = 0,08. Par arrondissement, **Niamey II** obtient le meilleur score, mais ne reste n°1 que dans 30 % des simulations (**Niamey V** : 56 %) : trop peu pour trancher.
8. **Les restaurants qui affichent un lien web ont plus d'avis** (écart net, p < 0,001) : 63 avis (médiane) pour les 13 qui ont leur propre site, 7 pour les 13 qui renvoient vers un réseau social, 2 pour les autres. **Aucune différence de note établie** (écart non concluant, p = 0,11). Cela ne prouve pas qu'un site attire des clients : peut-être que les établissements déjà connus en ont plus souvent un.

**Pistes concrètes (type × lieu)** — un type de restaurant prometteur, dans un pôle où il est absent ou presque :

- **Bar & lounge** dans le pôle **Château 1 · Issa Béri** : 1 seul établissement de ce type repéré parmi 82 restaurants (4 460 avis au total). À vérifier : 7 autres établissements de ce type n'ont pas de position exacte et pourraient s'y trouver.
- **Boulangerie & pâtisserie** dans le pôle **Dangawo · Terminus** : 1 seul établissement de ce type repéré parmi 52 restaurants (2 221 avis au total). À vérifier : 4 autres établissements de ce type n'ont pas de position exacte et pourraient s'y trouver.
- **Bar & lounge** dans le pôle **Dangawo · Terminus** : aucun établissement de ce type repéré parmi 52 restaurants (2 221 avis au total). À vérifier : 7 autres établissements de ce type n'ont pas de position exacte et pourraient s'y trouver.

> ⚠️ Les données proviennent d'une extraction Google Maps centrée sur les restaurants : les boulangeries, bars ou cafés qui ne sont pas référencés comme restaurants y sont probablement sous-représentés. Leur concurrence réelle est donc sous-estimée, et leur demande peut-être surestimée si seules les adresses les plus connues apparaissent. Avant d'investir, il faut **compter la concurrence réelle sur le terrain** — ces résultats indiquent des pistes, pas des certitudes.

<!-- RESULTATS:FIN -->

---

## 🧭 Comment on a procédé, en 6 étapes

```mermaid
flowchart LR
    A["📥 1. Collecter<br/>les fiches Google Maps"] --> B["🧹 2. Nettoyer<br/>et classer par type"]
    B --> C["⭐ 3. Corriger<br/>les notes"]
    C --> D["🗺️ 4. Placer<br/>sur la carte"]
    D --> E["🎯 5. Comparer<br/>demande et concurrence"]
    E --> F["✅ 6. Vérifier<br/>par simulation"]
```

### 1. Collecter 📥

On part d'un export de Google Maps : pour chaque établissement, son **nom**, son **type** selon Google,
sa **note** (sur 5), son **nombre d'avis**, son **adresse**, son téléphone et son site web.
C'est la source publique la plus complète sur les restaurants de Niamey.

### 2. Nettoyer et classer 🧹

Les données brutes contiennent des erreurs. On les corrige avant toute analyse :

- on supprime les **doublons** (le même restaurant enregistré deux fois) ;
- on écarte ce qui n'est **pas un restaurant** (épicerie, parc de loisirs, école…) ;
- on répare une ligne dont les informations avaient glissé d'une colonne.

Surtout, on **devine le type de chaque restaurant**. Google range 2 établissements sur 3 dans la case
« Restaurant », sans plus de détail, et se trompe parfois (un fast-food de burgers était classé
« cuisine indienne d'Odisha »). On lit donc aussi le **nom** de l'établissement :
« Pizza Club » → *Pizzeria*, « Maquis Doré » → *Cuisine africaine & locale*,
« Boulangerie Rayan » → *Boulangerie & pâtisserie*, « French Tacos » → *Tacos, chawarma & sandwichs*…

### 3. Corriger les notes ⭐

> Un élève qui a eu 20/20 à **un seul** contrôle n'est pas forcément meilleur qu'un élève qui a
> 18 de moyenne sur **toute l'année**.

C'est pareil pour les restaurants : un 5★ obtenu avec un seul avis ne veut pas dire grand-chose.
On calcule donc une **note corrigée** : on fait comme si chaque restaurant avait déjà reçu 10 avis
« moyens » avant ses vrais avis. Résultat :

- 5★ sur **1 avis** → environ **4,2★** (on manque d'informations, on reste prudent) ;
- 4,9★ sur **443 avis** → reste à **4,9★** (beaucoup d'avis, la note est fiable).

### 4. Placer sur la carte 🗺️

Beaucoup d'adresses Google sont des **Plus Codes**, une sorte d'adresse GPS courte (ex. `G476+RX4`).
On les convertit en coordonnées, ce qui permet de placer **un peu moins de 2 restaurants sur 3** sur la carte.

⚠️ **Certaines positions sont trompeuses.** 17 restaurants sans lien entre eux partagent exactement le même Plus
Code (`G46G+J5R`, une case de 3 mètres), alors que leurs adresses écrites citent des endroits différents. C'est sans
doute le point que Google utilise quand il ne connaît pas l'adresse. On repère ces positions automatiquement et on
les écarte : sinon, elles créent un faux quartier de restaurants.

On peut ensuite :

- rattacher chaque restaurant à son **quartier** et à son **arrondissement** (Niamey I à V) ;
- repérer les **pôles de restauration** : des groupes d'au moins 4 restaurants reliés de proche en proche, chacun
  ayant des voisins à moins de 500 mètres. Les deux plus grands s'étendent sur environ 4 km.

### 5. Comparer : le score d'opportunité 🎯

Pour chaque type de restaurant (et pour chaque zone), on se pose **trois questions** :

| Question | Ce qu'on mesure | Importance |
|---|---|---|
| 👥 **Y a-t-il des clients ?** | Le nombre d'avis d'un établissement typique. En général, plus un lieu a de clients, plus il reçoit d'avis. | 45 % |
| 🏪 **Y a-t-il peu de concurrents ?** | Le nombre d'établissements du même type. | 35 % |
| 📈 **Peut-on faire mieux que l'existant ?** | La note moyenne : si les clients sont moyennement satisfaits, un nouveau venu de qualité a sa chance. | 20 % |

Les trois réponses sont combinées en un **score d'opportunité de 0 à 1**.
L'idée est simple : **beaucoup de clients + peu de concurrents = une place à prendre.**

### 6. Vérifier par simulation ✅

Certains groupes ne comptent qu'une dizaine d'établissements : le classement pourrait être dû au hasard.
On **rejoue donc le calcul 2 000 fois**, en changeant à chaque fois un peu les données et l'importance
des trois questions. Si un type de restaurant reste dans le **top 3 dans plus de la moitié des cas**,
on peut s'y fier ; sinon, son classement est fragile.

Pour les arrondissements, on déplace aussi un peu les centres de quartier, qui sont approximatifs. Et avant de dire
qu'un type de restaurant est absent d'un pôle, on cherche ceux **qui n'ont pas de position exacte** : si leur adresse
cite une rue du pôle, on les compte comme concurrents ; sinon, on les signale comme « à vérifier ».

---

## 📊 Les résultats en images

**Où est la place pour un nouveau restaurant ?** En haut à gauche : beaucoup de clients par établissement
et peu de concurrents. En bas à droite : marché saturé.

![Matrice d'opportunité](docs/figures/05_matrice_opportunite.png)

**Le classement résiste-t-il au hasard ?** En bleu, les types de restaurant qui restent dans le top 3 dans
plus de la moitié des simulations.

![Robustesse du classement](docs/figures/09_robustesse_concepts.png)

**Concurrence et demande, type par type**

![Panorama des types de restaurants](docs/figures/04_panorama_concepts.png)

**Les pôles de restauration**

![Carte des pôles](docs/figures/08_carte_poles.png)

---

## ⚠️ Ce que ces résultats ne disent pas

- **Un avis n'est pas une vente.** Le nombre d'avis Google donne une idée de la fréquentation, mais
  beaucoup de clients n'en laissent jamais, surtout dans les lieux populaires.
- **Tout le monde n'est pas sur Google Maps.** L'extraction est centrée sur les restaurants : les
  boulangeries, bars ou cafés qui ne sont pas référencés comme restaurants y sont probablement
  sous-représentés, et une partie des restaurants de la ville n'a pas de fiche du tout.
- **« Où ? » reste une question ouverte.** Plus d'un restaurant sur trois n'a pas de position exacte, et les
  quartiers sont approximatifs (on utilise leur centre, pas leurs limites officielles). Aucun arrondissement ni aucun
  grand pôle ne ressort nettement : le choix du lieu doit se faire sur le terrain.
- **C'est une photo à un instant donné**, sans historique des ouvertures et fermetures.

**En pratique :** ces résultats indiquent des **pistes à vérifier sur le terrain** (compter les
concurrents, observer la fréquentation, parler aux habitants), pas des certitudes.

---

## 📖 Petit glossaire

| Mot | Signification |
|---|---|
| **Note corrigée** | Note Google ajustée selon le nombre d'avis (voir étape 3). |
| **Avis typiques** | Nombre d'avis d'un établissement « ordinaire » d'un groupe. On n'utilise pas la moyenne classique, qui serait faussée par un ou deux restaurants très célèbres. |
| **Médiane** | La valeur « du milieu » : la moitié des restaurants est au-dessus, l'autre moitié en dessous. |
| **Simulations** | Le classement refait 2 000 fois avec des données et des critères légèrement modifiés (voir étape 6). Un résultat qui revient plus d'une fois sur deux est jugé solide. |
| **Pôle de restauration** | Groupe d'au moins 4 restaurants reliés de proche en proche : chacun a des voisins à moins de 500 m. Les plus grands s'étendent sur plusieurs kilomètres. |
| **Plus Code** | Adresse GPS courte inventée par Google (ex. `G476+RX4`). |
| **Score d'opportunité** | Note de 0 à 1 combinant clients, concurrence et marge de progression. |
| **p (p-value)** | Probabilité d'observer une différence au moins aussi grande s'il n'y en avait en réalité aucune. En dessous de 0,05, on considère que la différence est réelle et pas un effet du hasard ; au-dessus, on ne peut rien conclure. |
| **Confiance** | *Bonne* si le groupe compte au moins 8 établissements avec 10 avis ou plus ; *Moyenne* de 4 à 7 ; *Faible* en dessous de 4. |

---

## 🛠️ Pour les curieux : refaire l'analyse

<details>
<summary><b>Installation et lancement</b> (Python 3.11 ou plus récent)</summary>

```bash
git clone https://github.com/blakro/Niamey_restaurants_analysis
cd Niamey_restaurants_analysis
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Relancer **toute** l'analyse en une commande (environ 15 secondes). Elle régénère les tableaux, les
graphiques, la carte, [`RESULTATS.md`](RESULTATS.md), la page d'accueil du site et le bloc « Ce que disent
les données » de ce README :

```bash
python run_pipeline.py
```

Vérifier que tout fonctionne (tests automatiques) :

```bash
python -m pytest
```

Explorer pas à pas dans les notebooks :

```bash
jupyter lab
```

</details>

<details>
<summary><b>Vérification automatique</b></summary>

[![Vérification](https://github.com/blakro/Niamey_restaurants_analysis/actions/workflows/verification.yml/badge.svg)](https://github.com/blakro/Niamey_restaurants_analysis/actions/workflows/verification.yml)

À chaque modification envoyée sur GitHub, l'onglet **Actions** relance automatiquement, avec Python 3.11
et 3.13 :

1. les tests ;
2. toute l'analyse ;
3. un contrôle que ce README, [`RESULTATS.md`](RESULTATS.md) et la page d'accueil du site affichent bien
   les chiffres calculés par le code actuel ;
4. les 4 notebooks.

Si le contrôle n° 3 échoue, c'est que les chiffres publiés ne sont plus à jour : lancer
`python run_pipeline.py`, puis enregistrer (commit) les fichiers modifiés.

</details>

<details>
<summary><b>Organisation du dépôt</b></summary>

```
Niamey_restaurants_analysis/
├── README.md                  ← ce document
├── RESULTATS.md               ← tous les chiffres (généré automatiquement)
├── run_pipeline.py            ← relance toute l'analyse
├── .github/workflows/         ← vérification automatique sur GitHub
├── niamey/                    ← le code de l'analyse, une étape par fichier
│   ├── config.py              ←   tous les réglages (seuils, poids, rayons) au même endroit
│   ├── cleaning.py            ←   étape 2-3 : nettoyage, note corrigée
│   ├── concepts.py            ←   étape 2 : type de restaurant d'après le nom
│   ├── geo.py                 ←   étape 4 : Plus Codes, quartiers, pôles (DBSCAN)
│   ├── stats.py               ←   tests statistiques
│   ├── opportunity.py         ←   étapes 5-6 : score d'opportunité, simulations
│   ├── viz.py · maps.py       ←   graphiques et carte interactive
│   ├── report.py              ←   RESULTATS.md et bloc du README
│   ├── homepage.py            ←   page d'accueil du site
│   └── pipeline.py            ←   enchaîne le tout
├── notebooks/                 ← la même analyse, expliquée pas à pas
│   ├── 01_cleaning.ipynb      ←   nettoyage, types, note corrigée
│   ├── 02_eda.ipynb           ←   exploration, SQL (DuckDB), tests statistiques
│   ├── 03_geospatial.ipynb    ←   carte, quartiers, pôles
│   └── 04_market_gaps.ipynb   ←   score d'opportunité, simulations, recommandations
├── tests/                     ← tests automatiques
├── data/
│   ├── raw/                   ← données sources (export Google Maps, repères de quartiers)
│   └── processed/             ← fichiers produits par l'analyse (non versionnés)
└── docs/                      ← publié sur GitHub Pages : page d'accueil, carte, images du README
    └── vendor/                ←   bibliothèques de la carte, avec leurs licences
```

</details>

<details>
<summary><b>Méthodes utilisées (vocabulaire technique)</b></summary>

| Étape | Méthode |
|---|---|
| Note corrigée | Moyenne bayésienne, a priori de 10 avis à la note moyenne du marché (sensibilité vérifiée dans le notebook 01) |
| Type de restaurant | Règles de mots-clés sur le nom normalisé, repli sur la catégorie Google |
| Tests | Kruskal-Wallis (notes par type), Mann-Whitney U (lien web, écart entre les deux grands pôles), corrélation de Spearman |
| Demande | Moyenne géométrique de (1 + nombre d'avis), robuste aux valeurs extrêmes |
| Géographie | Décodage des Open Location Codes, détection des positions par défaut (≥ 4 fiches sur la même case de 3 m), distances de haversine, plus proche voisin (BallTree), DBSCAN |
| Décision | Score multicritère pondéré (45/35/20) |
| Robustesse | 2 000 simulations : bootstrap des établissements + poids tirés selon une loi de Dirichlet ; pour les arrondissements, centres de quartier déplacés d'environ 500 m |
| Concurrents non localisés | Pôle probable déduit du nom de la rue (au moins 2 restaurants localisés dans la rue, dont 75 % dans le même pôle) |

Stack : `Python` · `pandas` · `NumPy` · `SciPy` · `scikit-learn` · `DuckDB` · `Matplotlib` · `Folium` · `pytest`

</details>

<details>
<summary><b>Dernière révision : trois conclusions corrigées</b></summary>

Un contrôle des données a montré que trois affirmations publiées ne tenaient pas :

| Avant | Maintenant | Pourquoi |
|---|---|---|
| Un grand pôle attirait 2,5× plus d'avis par restaurant que l'autre (« seul résultat vraiment solide ») | 1,8×, écart non concluant (p = 0,08) | 19 des 71 restaurants du second pôle étaient placés au point par défaut de Google |
| Niamey II, arrondissement n°1 dans 79 % des simulations | Aucun arrondissement ne se détache | Même cause, et les simulations ignoraient que les centres de quartier sont approximatifs |
| Aucune boulangerie dans le pôle Château 1 · Issa Béri | Piste retirée | Deux boulangeries sans position exacte (380 et 63 avis) ont une adresse dans des rues de ce pôle |

Également corrigé :

- **« Site web »** : la moitié des liens mènent en fait à un réseau social ; les deux cas sont maintenant séparés.
- **Définition des pôles** : les restaurants d'un pôle ne sont pas tous à moins de 500 m les uns des autres. Leur
  étendue réelle est désormais indiquée.
- **Types de restaurant** : « atiéké » et « afro » sont reconnus ; une annonce de mariage et une école ont été retirées.

Les types de restaurant les plus prometteurs et les plus saturés n'ont pas changé.

</details>

<details>
<summary><b>Ce qui a changé par rapport à la première version</b></summary>

- **Conclusions corrigées.** Certaines conclusions étaient écrites à la main et contredisaient les calculs :
  la première version affirmait que les notes différaient selon le type de cuisine (le test dit le contraire,
  p = 0,35) et qu'un site web allait de pair avec une meilleure note (non significatif). Tous les chiffres
  sont désormais **calculés**, puis recopiés automatiquement dans le README et `RESULTATS.md`.
- **Bug corrigé dans l'analyse par zone** : les noms de zones étaient associés aux mauvais groupes de
  restaurants (confusion entre deux numérotations).
- **Types de restaurants mieux identifiés** : on lit le nom en plus de l'étiquette Google (la part de
  « Restaurant » sans précision passe de 65 % à 42 %). Les catégories artificielles « Autre » et
  « Restaurant halal » ne sont plus présentées comme des opportunités.
- **Note corrigée plus juste** : a priori de 10 avis au lieu de la moyenne (≈ 39, tirée vers le haut par
  quelques adresses célèbres), qui écrasait toutes les notes autour de 4,1.
- **Modèle d'opportunité repensé** sur des critères compréhensibles (clients, concurrence, marge de
  progression), avec **2 000 simulations** pour vérifier la solidité du classement.
- **Données nettoyées** : ligne décalée réparée, doublons et commerces hors restauration retirés.
- **Reproductible** : une commande pour tout régénérer, des tests automatiques, un code partagé par les
  notebooks et le script ; le notebook 04 n'écrase plus le README.
- **Carte** : filtre par type de restaurant, fiches détaillées, fonds de carte sans clé d'API ; le fichier ne
  change plus d'une exécution à l'autre tant que les données sont les mêmes. Ses bibliothèques sont hébergées
  avec le site : elle ne reste plus blanche quand un site extérieur tombe en panne (seul le fond de carte vient
  d'ailleurs).
- **Site du projet** : une page d'accueil qui résume les résultats, avec la carte intégrée.
- **Vérification automatique** sur GitHub à chaque modification (tests, analyse, notebooks, chiffres du README).

</details>

---

## 📄 Licence et source

Code sous licence MIT (voir [`LICENSE`](LICENSE)).
Données : fiches publiques Google Maps, Niamey (Niger). Carte : © contributeurs OpenStreetMap.
