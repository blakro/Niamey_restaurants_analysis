# Résultats détaillés

> Ce fichier est **généré automatiquement** par `python run_pipeline.py` à partir des données de
> `data/raw/`. Ne pas le modifier à la main : il est recalculé et vérifié automatiquement.
> Pour l'explication de la démarche, voir le [README](README.md).

## En bref

1. **481 restaurants analysés** (sur 490 fiches Google Maps, après suppression des doublons et des commerces qui ne sont pas des restaurants).
2. **60 % des restaurants ont moins de 5 avis** : la réputation en ligne reste très peu développée à Niamey. Seuls 127 restaurants (26 %) ont une note vraiment solide (au moins 10 avis).
3. **85 des 86 restaurants notés 5★ ont 5 avis ou moins.** C'est pourquoi on utilise une *note corrigée*, qui ne se laisse pas impressionner par 1 ou 2 avis.
4. **Aucun type de restaurant n'est mieux noté qu'un autre** : les écarts de notes sont trop faibles pour être distingués du hasard (p = 0,35). Ce qui distingue les types de restaurant, c'est la **demande** (clients par établissement) et la **concurrence**.
5. **Types de restaurant les plus prometteurs** : **Boulangerie & pâtisserie** (13 établissements, 17,8 avis typiques chacun, dans le top 3 de 97 % des simulations) ; **Bar & lounge** (12 établissements, 12,5 avis typiques chacun, dans le top 3 de 93 % des simulations). À comparer avec 3,8 avis typiques pour un restaurant généraliste.
6. **Types de restaurant saturés** : **Burger & fast-food** (58 établissements, seulement 2,3 avis typiques chacun) et **Cuisine africaine & locale** (56 établissements, seulement 2,6 avis typiques chacun).
7. **Où ? Aucune zone ne se détache nettement.** 44 % des restaurants localisés se concentrent dans 2 grands pôles, **Château 1 · Issa Béri** (82 restaurants étalés sur 4 km, 6,7 avis typiques chacun) et **Dangawo · Terminus** (52 restaurants étalés sur 4 km, 3,8 avis typiques chacun). La différence d'avis entre les deux : écart non concluant, p = 0,08. Par arrondissement, **Niamey II** obtient le meilleur score, mais ne reste n°1 que dans 30 % des simulations (**Niamey V** : 56 %) : trop peu pour trancher.
8. **Les restaurants qui affichent un lien web ont plus d'avis** (écart net, p < 0,001) : 63 avis (médiane) pour les 13 qui ont leur propre site, 7 pour les 13 qui renvoient vers un réseau social, 2 pour les autres. **Aucune différence de note établie** (écart non concluant, p = 0,11). Cela ne prouve pas qu'un site attire des clients : peut-être que les établissements déjà connus en ont plus souvent un.

> ⚠️ Les données proviennent d'une extraction Google Maps centrée sur les restaurants : les boulangeries, bars ou cafés qui ne sont pas référencés comme restaurants y sont probablement sous-représentés. Leur concurrence réelle est donc sous-estimée, et leur demande peut-être surestimée si seules les adresses les plus connues apparaissent. Avant d'investir, il faut **compter la concurrence réelle sur le terrain** — ces résultats indiquent des pistes, pas des certitudes.

## 1. Les données

| étape | nombre |
|---|---|
| Fiches dans l'export Google Maps | 490 |
| Lignes décalées réparées (URL dans la mauvaise colonne) | 1 |
| Doublons exacts supprimés (même lien Google Maps) | 0 |
| Doublons probables supprimés (même nom et même adresse) | 1 |
| Commerces hors restauration exclus (épicerie, parc, école...) | 8 |
| Restaurants retenus pour l'analyse | 481 |
| Positions Google par défaut ignorées (plusieurs restaurants sur le même point) | 23 |
| dont : avec une note Google | 366 |
| dont : localisés sur la carte (Plus Code) | 303 |
| dont : note solide (≥ 10 avis) | 127 |

- Source : export Google Maps (`data/raw/All_Niamey_Restaurants.csv`).
- 65 % des fiches sont simplement étiquetées « Restaurant » par Google. En lisant
  aussi le nom de l'établissement (« pizza », « grill », « maquis », « pâtisserie »…), on a pu
  préciser le type de 279 établissements ; 202 restent
  « Restaurant généraliste ».

![Parcours des données](docs/figures/01_parcours_des_donnees.png)

## 2. Ce que disent les avis

| Constat | Chiffre |
|---|---|
| Note Google moyenne du marché | 4,10★ |
| Nombre d'avis médian par restaurant | 2 |
| Restaurants sans aucun avis | 115 |
| Restaurants avec moins de 5 avis | 60 % |
| Restaurants notés 5★ dont la note repose sur 5 avis ou moins | 85 sur 86 |
| Lien entre nombre d'avis et note | Plus un restaurant a d'avis, moins sa note est « parfaite » (corrélation de Spearman ρ = -0,30, p < 0,001) |
| Les notes diffèrent-elles selon le type de restaurant ? (10 types comparés) | Non (test de Kruskal-Wallis, p = 0,35) |
| Avis (médiane) avec / sans lien web | 15,5 / 2,0 (p < 0,001) |
| dont : site propre (13 fiches) / réseau social (13 fiches) | 63,0 / 7,0 |
| Note (médiane, ≥ 10 avis) avec / sans lien web | 4,1 / 3,9 (p = 0,11) |

**Note corrigée** : on fait comme si chaque restaurant avait déjà reçu 10 avis « moyens »
(4,10★) avant ses vrais avis. Exemple : 5★ sur 1 avis devient
4,18★, alors que 4,9★ sur
443 avis reste à 4,88★.

*Comment lire « p » ?* C'est la probabilité d'observer un écart au moins aussi grand par pur hasard.
En dessous de 0,05, on considère que l'écart est réel ; au-dessus, on ne peut rien conclure.

![Notes corrigées](docs/figures/02_notes_corrigees.png)

## 3. Quel type de restaurant ouvrir ?

### Panorama

| Type de restaurant | Établissements | Part du marché | Avis au total | Avis typiques / établissement | Note corrigée moyenne |
|---|---|---|---|---|---|
| Restaurant généraliste | 202 | 42,0 % | 6 607 | 3,8 | 4,06 |
| Burger & fast-food | 58 | 12,1 % | 1 722 | 2,3 | 4,07 |
| Cuisine africaine & locale | 56 | 11,6 % | 542 | 2,6 | 4,01 |
| Café, glacier & salon de thé | 34 | 7,1 % | 273 | 3,6 | 4,12 |
| Grillades & méchoui | 28 | 5,8 % | 159 | 3,1 | 4,16 |
| Cuisine internationale | 28 | 5,8 % | 1 446 | 12,2 | 4,06 |
| Tacos, chawarma & sandwichs | 17 | 3,5 % | 488 | 6,9 | 4,14 |
| Boulangerie & pâtisserie | 13 | 2,7 % | 1 211 | 17,8 | 4,10 |
| Cantine & traiteur | 13 | 2,7 % | 328 | 3,1 | 4,17 |
| Bar & lounge | 12 | 2,5 % | 693 | 12,5 | 4,16 |
| Pizzeria | 10 | 2,1 % | 221 | 2,5 | 4,08 |
| Hôtel-restaurant | 10 | 2,1 % | 688 | 18,8 | 3,99 |

*Avis typiques / établissement* : nombre d'avis d'un établissement « ordinaire » du groupe
(moyenne géométrique, qui n'est pas faussée par une ou deux adresses très célèbres).

![Panorama](docs/figures/04_panorama_concepts.png)

### Classement d'opportunité

Score = 45 % **demande** + 35 % **concurrence**
+ 20 % **marge de progression**. Seuls les types comptant au moins
5 établissements sont classés ; « Restaurant généraliste », « Hôtel-restaurant »
et « Cantine & traiteur » servent de référence.

| Rang | Type de restaurant | Établissements | Avis typiques / établissement | Note corrigée moyenne | Demande (0-1) | Concurrence (0-1) | Marge (0-1) | **Score** | Top 3 (simulations) | Confiance |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Boulangerie & pâtisserie** | 13 | 17,8 | 4,10 | 1,00 | 0,85 | 0,40 | **0,83** | 97 % | Bonne |
| 2 | **Bar & lounge** | 12 | 12,5 | 4,16 | 0,81 | 0,90 | 0,34 | **0,75** | 93 % | Moyenne |
| 3 | **Cuisine internationale** | 28 | 12,2 | 4,06 | 0,80 | 0,41 | 0,44 | **0,59** | 45 % | Bonne |
| 4 | **Tacos, chawarma & sandwichs** | 17 | 6,9 | 4,14 | 0,51 | 0,70 | 0,36 | **0,54** | 32 % | Moyenne |
| 5 | **Pizzeria** | 10 | 2,5 | 4,08 | 0,04 | 1,00 | 0,42 | **0,45** | 33 % | Faible |
| 6 | **Grillades & méchoui** | 28 | 3,1 | 4,16 | 0,13 | 0,41 | 0,34 | **0,27** | 0 % | Moyenne |
| 7 | **Café, glacier & salon de thé** | 34 | 3,6 | 4,12 | 0,19 | 0,30 | 0,38 | **0,27** | 0 % | Bonne |
| 8 | **Cuisine africaine & locale** | 56 | 2,6 | 4,01 | 0,06 | 0,02 | 0,49 | **0,13** | 0 % | Bonne |
| 9 | **Burger & fast-food** | 58 | 2,3 | 4,07 | 0,00 | 0,00 | 0,43 | **0,09** | 0 % | Bonne |

*Demande*, *Concurrence* et *Marge* : les trois critères, notés de 0 (défavorable) à 1 (favorable) ; par
exemple, « Concurrence = 1 » désigne le type qui compte le moins d'établissements.
*Top 3 (simulations)* : part des 2 000 simulations (échantillon de restaurants et poids des
critères tirés au hasard) où le type finit dans les 3 premiers. **Au-dessus de 50 %, le résultat est solide.**
*Confiance* : Bonne = au moins 8 établissements avec une note solide, Moyenne = 4 à 7, Faible = moins de 4.

![Matrice d'opportunité](docs/figures/05_matrice_opportunite.png)

![Robustesse](docs/figures/09_robustesse_concepts.png)

## 4. Où ?

303 restaurants (63 %) ont une position exploitable (Plus Code Google).
23 autres ont un Plus Code, mais il est trompeur : plusieurs restaurants sans lien entre eux
partagent exactement le même point, sans doute celui que Google utilise quand il ne connaît pas l'adresse. On ignore
ces positions, qui créaient de faux regroupements.
L'arrondissement et le quartier sont estimés en rattachant chaque restaurant au centre de quartier le plus
proche (référentiel approximatif : `data/raw/niamey_quartiers_reference.csv`).

### Par arrondissement

| Rang | Arrondissement | Établissements | Avis typiques / établissement | Note corrigée moyenne | Demande (0-1) | Concurrence (0-1) | Marge (0-1) | **Score** | N°1 (simulations) | Confiance |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Niamey II** | 25 | 6,8 | 4,02 | 1,00 | 0,98 | 0,48 | **0,89** | 30 % | Bonne |
| 2 | **Niamey V** | 24 | 6,0 | 4,05 | 0,84 | 1,00 | 0,45 | **0,82** | 56 % | Bonne |
| 3 | **Niamey III** | 58 | 3,9 | 4,06 | 0,28 | 0,53 | 0,44 | **0,40** | 9 % | Bonne |
| 4 | **Niamey IV** | 36 | 3,1 | 4,05 | 0,00 | 0,79 | 0,45 | **0,37** | 5 % | Moyenne |
| 5 | **Niamey I** | 160 | 4,1 | 4,06 | 0,32 | 0,00 | 0,44 | **0,23** | 1 % | Bonne |

*N°1 (simulations)* : part des 2 000 simulations où l'arrondissement finit premier
(avec seulement 5 arrondissements, un « top 3 » ne voudrait rien dire). Ces simulations déplacent
aussi les centres de quartier d'environ 500 m au hasard, car ils sont approximatifs. En dessous de
67 %, on considère qu'aucun arrondissement ne se détache.

![Arrondissements](docs/figures/10_zones_arrondissements.png)

### Par pôle de restauration

Un **pôle** est un groupe de restaurants reliés de proche en proche : chacun a des voisins à moins de
500 m (au moins 4 restaurants ensemble). Comme les voisins s'enchaînent, un pôle peut
s'étendre sur plusieurs kilomètres : voir la colonne *Étendue*. On en trouve 12, qui regroupent
205 restaurants ; les 11 pôles d'au moins 5 restaurants sont classés
ci-dessous.

> **À lire avec prudence.** Les petits pôles arrivent en tête surtout parce qu'ils comptent peu de
> concurrents, mais leur confiance est *faible* : leur rang change beaucoup d'une simulation à l'autre.
> Entre les deux grands pôles, la différence d'avis typiques par restaurant (6,7 contre 3,8) est un
> écart non concluant, p = 0,08.

| Rang | Pôle | Établissements | Étendue | Avis typiques / établissement | Note corrigée moyenne | Demande (0-1) | Concurrence (0-1) | Marge (0-1) | **Score** | Top 3 (simulations) | Confiance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Périphérie (vers Koira Tégui Nord)** | 5 | 0,6 km | 3,8 | 4,12 | 0,62 | 1,00 | 0,38 | **0,70** | 58 % | Faible |
| 2 | **Kombo** | 5 | 0,9 km | 3,5 | 4,06 | 0,56 | 1,00 | 0,44 | **0,69** | 53 % | Faible |
| 3 | **Lamordé** | 6 | 1,0 km | 3,1 | 4,04 | 0,48 | 0,93 | 0,46 | **0,64** | 44 % | Faible |
| 4 | **Lossougoungou — nord** | 6 | 0,6 km | 2,6 | 4,01 | 0,39 | 0,93 | 0,49 | **0,60** | 31 % | Faible |
| 5 | **Francophonie** | 5 | 0,5 km | 2,0 | 3,78 | 0,22 | 1,00 | 0,72 | **0,59** | 43 % | Faible |
| 6 | **Koira Tégui Nord** | 13 | 1,3 km | 3,6 | 4,14 | 0,58 | 0,66 | 0,36 | **0,57** | 11 % | Faible |
| 7 | **Goudel Gorou** | 13 | 2,2 km | 3,5 | 4,09 | 0,56 | 0,66 | 0,41 | **0,56** | 15 % | Faible |
| 8 | **Lossougoungou — sud** | 5 | 0,5 km | 2,0 | 4,04 | 0,23 | 1,00 | 0,46 | **0,55** | 28 % | Faible |
| 9 | **Château 1 · Issa Béri** | 82 | 4,0 km | 6,7 | 4,03 | 1,00 | 0,00 | 0,47 | **0,54** | 14 % | Bonne |
| 10 | **Dangawo · Terminus** | 52 | 3,8 km | 3,8 | 4,09 | 0,61 | 0,16 | 0,41 | **0,42** | 2 % | Bonne |
| 11 | **Lakouroussou · Nouveau Marché** | 9 | 2,0 km | 1,3 | 4,06 | 0,00 | 0,79 | 0,44 | **0,36** | 0 % | Faible |

Le découpage dépend de la distance choisie, surtout pour les grands pôles :

| Distance de voisinage | Nombre de pôles | Restaurants dans le plus grand | Restaurants dans le 2e |
|---|---|---|---|
| 300 m | 16 | 22 | 13 |
| 400 m | 17 | 67 | 28 |
| 500 m (retenue) | 12 | 82 | 52 |
| 600 m | 8 | 151 | 21 |

![Pôles](docs/figures/08_carte_poles.png)

## 5. Pistes concrètes : quel type, à quel endroit ?

Pour les types de restaurant les plus prometteurs, les pôles où ils sont absents (ou presque).
Le *score de la piste* (0 à 1) combine le score du type (40 %), le score du pôle (30 %) et la
fréquentation totale du pôle (30 %) : un type absent d'un pôle très fréquenté vaut plus qu'absent d'un pôle désert.

| Type | Pôle | Même type, repérés dans le pôle | Même type, position inconnue | Restaurants dans le pôle | Avis dans le pôle | Score de la piste |
|---|---|---|---|---|---|---|
| Bar & lounge | Château 1 · Issa Béri | 1 | 7 | 82 | 4 460 | 0,76 |
| Boulangerie & pâtisserie | Dangawo · Terminus | 1 | 4 | 52 | 2 221 | 0,72 |
| Bar & lounge | Dangawo · Terminus | 0 | 7 | 52 | 2 221 | 0,69 |
| Boulangerie & pâtisserie | Goudel Gorou | 0 | 4 | 13 | 150 | 0,62 |
| Boulangerie & pâtisserie | Francophonie | 0 | 4 | 5 | 114 | 0,61 |
| Boulangerie & pâtisserie | Kombo | 0 | 4 | 5 | 65 | 0,61 |
| Boulangerie & pâtisserie | Koira Tégui Nord | 0 | 4 | 13 | 112 | 0,60 |
| Bar & lounge | Goudel Gorou | 1 | 7 | 13 | 150 | 0,58 |
| Boulangerie & pâtisserie | Périphérie (vers Koira Tégui Nord) | 0 | 4 | 5 | 36 | 0,58 |
| Bar & lounge | Francophonie | 0 | 7 | 5 | 114 | 0,58 |

*Même type, repérés dans le pôle* : établissements localisés dans le pôle, plus ceux dont l'adresse cite une rue de ce
pôle. *Même type, position inconnue* : établissements impossibles à placer, donc peut-être dans le pôle.

### À vérifier d'abord : les concurrents sans position exacte

Avant de retenir une piste, il faut savoir où se trouvent ces établissements :

| Établissement | Type | Adresse sur Google | Avis | Pôle probable (d'après la rue) |
|---|---|---|---|---|
| New York Restaurant & Bar | Bar & lounge | Boulevard de la Republique | 488 | inconnu |
| Boulangerie Rayan | Boulangerie & pâtisserie | Bd du Zarmaganda | 380 | Château 1 · Issa Béri |
| Eden’s Parc & Lounge | Bar & lounge | non indiquée | 86 | inconnu |
| Boulangerie - Patisserie -Restaurant Youssoura | Boulangerie & pâtisserie | non indiquée | 81 | inconnu |
| La Grande Gourmandise (La GG) | Boulangerie & pâtisserie | Plateau 1, Blvd Mali Bero | 63 | Château 1 · Issa Béri |
| Bar Restaurant Des Arènes | Bar & lounge | arène de lutte, Stade De La Lute Traditionelle | 23 | inconnu |
| BAR CHARI | Bar & lounge | RUE DE BURKINA FASO | 7 | inconnu |
| Pool Bar Wayno | Bar & lounge | Bravia Hotel Niamey, Cases Allemandes Quartier | 4 | inconnu |
| Buvette chez Djafarou Médiévales | Bar & lounge | non indiquée | 3 | inconnu |
| Restaurant bar Akwaba | Bar & lounge | Bp 213 | 2 | inconnu |
| Les Mignardises de Sam | Boulangerie & pâtisserie | non indiquée | 2 | inconnu |
| Les Gourmandises de Maman Nathan | Boulangerie & pâtisserie | Bandjo | 1 | inconnu |
| Boulangerie Patisserie DOMMO | Boulangerie & pâtisserie | position Google par défaut | 1 | inconnu |

## 6. Limites à garder en tête

- **Avis ≠ ventes.** Le nombre d'avis Google sert d'indicateur de fréquentation, mais beaucoup de clients
  ne laissent jamais d'avis, surtout dans les établissements populaires et informels.
- **Données incomplètes.** Extraction centrée sur les restaurants ; 37 % des
  établissements n'ont pas de position exploitable ; une partie des restaurants de Niamey n'est pas sur
  Google Maps.
- **Petits groupes.** Plusieurs types et pôles comptent moins de 15 établissements : la colonne
  *Confiance* et les simulations indiquent jusqu'où on peut s'y fier.
- **Quartiers approximatifs.** Les centres de quartiers sont des repères approximatifs, pas des limites officielles.
- **Photo à un instant donné.** Pas d'historique : impossible de voir les ouvertures/fermetures ni les tendances.
