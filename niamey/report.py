"""Rapports en français simple, générés à partir des chiffres calculés.

- `RESULTATS.md` : rapport complet, entièrement régénéré à chaque exécution.
- `README.md`    : seul le bloc entre les balises RESULTATS:DEBUT / RESULTATS:FIN
                   est mis à jour ; le reste du texte n'est jamais touché.
"""
from __future__ import annotations

import re

import pandas as pd

from . import config

START, END = "<!-- RESULTATS:DEBUT -->", "<!-- RESULTATS:FIN -->"


def fr(x: float, nd: int = 0) -> str:
    """Format français : 1 234,5"""
    s = f"{x:,.{nd}f}"
    return s.replace(",", " ").replace(".", ",")


def pval(p: float) -> str:
    return "p < 0,001" if p < 0.001 else f"p = {fr(p, 2)}"


def _verdict(p: float) -> str:
    """Le résultat d'un test, en clair, suivi de sa valeur p."""
    return f"{'écart net' if p < 0.05 else 'écart non concluant'}, {pval(p)}"


def _top_concepts(r) -> pd.DataFrame:
    c = r.concepts.join(r.concepts_robust)
    robust = c[c["pct_top3"] >= 50].sort_values(["pct_top3", "score_opportunite"], ascending=False)
    return robust if len(robust) else c.head(2)


def _big_poles(r) -> pd.DataFrame:
    names = [p for p in r.stats["top2_poles"] if p in r.poles.index]
    return r.poles.loc[names]


def _where(r) -> str:
    """Le constat « Où ? » : la phrase suit les tests, elle n'annonce un gagnant que s'il y en a un."""
    s, big = r.stats, _big_poles(r)
    arr = r.arrondissements.join(r.arrondissements_robust).sort_values("score_opportunite", ascending=False)
    name, pct = arr.index[0], arr["pct_top3"].iloc[0]
    rival = arr["pct_top3"].iloc[1:]
    clear = pct >= config.CLEAR_WINNER_PCT
    poles_differ = len(big) == 2 and s["p_top2_poles"] < 0.05
    text = f"**Où ? {'Des écarts existent' if clear or poles_differ else 'Aucune zone ne se détache nettement'}.** "
    if len(big) == 2:
        desc = [f"**{p}** ({int(row.nb_etablissements)} restaurants étalés sur {fr(row.etendue_m / 1000)} km, "
                f"{fr(row.avis_typique, 1)} avis typiques chacun)" for p, row in big.iterrows()]
        text += (f"{fr(s['pct_geo_in_top2_poles'])} % des restaurants localisés se concentrent dans 2 grands pôles, "
                 f"{' et '.join(desc)}. La différence d'avis entre les deux : {_verdict(s['p_top2_poles'])}. ")
    text += f"Par arrondissement, **{name}** obtient le meilleur score"
    if clear:
        return text + f" et reste n°1 dans {fr(pct)} % des simulations."
    return text + (f", mais ne reste n°1 que dans {fr(pct)} % des simulations (**{rival.idxmax()}** : "
                   f"{fr(rival.max())} %) : trop peu pour trancher.")


def findings(r) -> list[str]:
    """Les enseignements clés, en phrases courtes."""
    s = r.stats
    top = _top_concepts(r)
    worst = r.concepts.sort_values("score_opportunite").head(2)
    generic = r.concepts_all.loc["Restaurant généraliste", "avis_typique"]

    items = [
        f"**{fr(s['n_restaurants'])} restaurants analysés** (sur {fr(s['n_raw'])} fiches Google Maps, "
        f"après suppression des doublons et des commerces qui ne sont pas des restaurants).",
        f"**{fr(s['pct_lt5_reviews'])} % des restaurants ont moins de 5 avis** : la réputation en ligne "
        f"reste très peu développée à Niamey. Seuls {fr(s['n_reliable'])} restaurants "
        f"({fr(s['pct_reliable'])} %) ont une note vraiment solide (au moins {config.RELIABLE_REVIEWS} avis).",
        f"**{fr(s['n_five_star_le5'])} des {fr(s['n_five_star'])} restaurants notés 5★ ont 5 avis ou moins.** "
        f"C'est pourquoi on utilise une *note corrigée*, qui ne se laisse pas impressionner par 1 ou 2 avis.",
        f"**Aucun type de restaurant n'est mieux noté qu'un autre** : les écarts de notes sont trop faibles "
        f"pour être distingués du hasard ({pval(s['kruskal_p'])}). Ce qui distingue les types de restaurant, "
        f"c'est la **demande** (clients par établissement) et la **concurrence**.",
    ]
    lines = [f"**{name}** ({int(row.nb_etablissements)} établissements, {fr(row.avis_typique, 1)} avis "
             f"typiques chacun, dans le top 3 de {fr(row.pct_top3)} % des simulations)" for name, row in top.iterrows()]
    items.append("**Types de restaurant les plus prometteurs** : " + " ; ".join(lines)
                 + f". À comparer avec {fr(generic, 1)} avis typiques pour un restaurant généraliste.")
    items.append(
        "**Types de restaurant saturés** : "
        + " et ".join(f"**{name}** ({int(row.nb_etablissements)} établissements, seulement "
                      f"{fr(row.avis_typique, 1)} avis typiques chacun)" for name, row in worst.iterrows()) + ".")
    items.append(_where(r))
    items.append(
        f"**Les restaurants qui affichent un lien web ont plus d'avis** ({_verdict(s['p_web_reviews'])}) : "
        f"{fr(s['median_reviews_site'])} avis (médiane) pour les {fr(s['n_site'])} qui ont leur propre site, "
        f"{fr(s['median_reviews_social'])} pour les {fr(s['n_social'])} qui renvoient vers un réseau social, "
        f"{fr(s['median_reviews_noweb'])} pour les autres. "
        f"**{'Aucune différence de note établie' if s['p_web_score'] >= 0.05 else 'Leur note diffère aussi'}** "
        f"({_verdict(s['p_web_score'])}). Cela ne prouve pas qu'un site attire des clients : peut-être que les "
        f"établissements déjà connus en ont plus souvent un.")
    return items


def leads_lines(r, n: int = 3) -> list[str]:
    out = []
    for _, row in r.leads.head(n).iterrows():
        known = int(row.concurrents_meme_concept + row.concurrents_probables)
        comp = ("aucun établissement de ce type repéré" if known == 0
                else f"{known} seul établissement de ce type repéré")
        line = (f"**{row.concept}** dans le pôle **{row.pole}** : {comp} parmi "
                f"{int(row.restaurants_dans_le_pole)} restaurants ({fr(row.avis_total_du_pole)} avis au total)")
        if row.concurrents_non_localises:
            line += (f". À vérifier : {int(row.concurrents_non_localises)} autres établissements de ce type "
                     f"n'ont pas de position exacte et pourraient s'y trouver")
        out.append(line + ".")
    return out


CAVEAT = (
    "⚠️ Les données proviennent d'une extraction Google Maps centrée sur les restaurants : les boulangeries, "
    "bars ou cafés qui ne sont pas référencés comme restaurants y sont probablement sous-représentés. Leur "
    "concurrence réelle est donc sous-estimée, et leur demande peut-être surestimée si seules les adresses les plus "
    "connues apparaissent. Avant d'investir, il faut "
    "**compter la concurrence réelle sur le terrain** — ces résultats indiquent des pistes, pas des certitudes."
)


def readme_block(r) -> str:
    # Pas de date : le bloc ne change que si les données ou le code changent
    # (la vérification automatique sur GitHub compare ce bloc au résultat attendu).
    parts = [START, "", "*Chiffres calculés automatiquement par `python run_pipeline.py` — "
             "ne pas modifier ce bloc à la main.*", "",
             "Un mot vous échappe (« avis typiques », « simulations », « p »…) ? "
             "Voir le [petit glossaire](#-petit-glossaire).", ""]
    parts += [f"{i}. {t}" for i, t in enumerate(findings(r), 1)]
    if len(r.leads):
        parts += ["", "**Pistes concrètes (type × lieu)** — un type de restaurant prometteur, dans un pôle "
                  "où il est absent ou presque :", ""]
        parts += [f"- {t}" for t in leads_lines(r)]
    parts += ["", f"> {CAVEAT}", "", END]
    return "\n".join(parts)


def update_readme(r, path=config.README) -> bool:
    """Remplace le bloc de résultats du README. Ne touche à rien d'autre."""
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        return False
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    path.write_text(pattern.sub(lambda _: readme_block(r), text), encoding="utf-8")
    return True


def dashboard_kpis(r) -> list[tuple[str, str]]:
    s = r.stats
    top = _top_concepts(r).index[0]
    worst = r.concepts.sort_values("score_opportunite").index[0]
    return [
        ("restaurants analysés", fr(s["n_restaurants"])),
        ("ont moins de 5 avis Google", f"{fr(s['pct_lt5_reviews'])} %"),
        ("type le plus prometteur", top),
        ("type le plus saturé", worst),
    ]


def summary_text(r) -> str:
    return "\n".join(re.sub(r"\*", "", f"• {t}") for t in findings(r))


# ── Rapport complet ──────────────────────────────────────────────────────────
def _table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.values) + " |")
    return "\n".join(lines)


def _ranking_table(scores: pd.DataFrame, robust: pd.DataFrame, top_label: str, group_label: str) -> str:
    t = scores.join(robust).reset_index()
    name_col = t.columns[0]
    out = pd.DataFrame({
        "Rang": t["rang"],
        group_label: "**" + t[name_col].astype(str) + "**",
        "Établissements": t["nb_etablissements"].astype(int),
        **({"Étendue": t["etendue_m"].map(lambda v: f"{fr(v / 1000, 1)} km")} if "etendue_m" in t else {}),
        "Avis typiques / établissement": t["avis_typique"].map(lambda v: fr(v, 1)),
        "Note corrigée moyenne": t["note_moyenne"].map(lambda v: fr(v, 2)),
        "Demande (0-1)": t["demande"].map(lambda v: fr(v, 2)),
        "Concurrence (0-1)": t["concurrence"].map(lambda v: fr(v, 2)),
        "Marge (0-1)": t["marge"].map(lambda v: fr(v, 2)),
        "**Score**": t["score_opportunite"].map(lambda v: f"**{fr(v, 2)}**"),
        top_label: t["pct_top3"].map(lambda v: f"{fr(v)} %"),
        "Confiance": t["confiance"],
    })
    return _table(out)


def _to_check(r) -> pd.DataFrame:
    """Concurrents des types prometteurs dont on ne connaît pas la position exacte."""
    g = r.geo
    t = g[~g["is_geocoded"] & g["concept"].isin(_top_concepts(r).index)].sort_values("reviews_count", ascending=False)
    address = t["street"].fillna("non indiquée").where(~t["is_default_position"], "position Google par défaut")
    return pd.DataFrame({
        "Établissement": t["name"], "Type": t["concept"], "Adresse sur Google": address,
        "Avis": t["reviews_count"].map(fr), "Pôle probable (d'après la rue)": t["pole_probable"].fillna("inconnu"),
    })


def write_results_md(r, path=config.RESULTS_MD) -> None:
    s = r.stats
    w = config.WEIGHTS
    log = r.log.to_frame()
    log["nombre"] = log["nombre"].map(fr)
    all_c = r.concepts_all.sort_values("nb_etablissements", ascending=False).reset_index()
    panorama = pd.DataFrame({
        "Type de restaurant": all_c["concept"],
        "Établissements": all_c["nb_etablissements"].astype(int),
        "Part du marché": all_c["part_du_marche_pct"].map(lambda v: f"{fr(v, 1)} %"),
        "Avis au total": all_c["avis_total"].map(fr),
        "Avis typiques / établissement": all_c["avis_typique"].map(lambda v: fr(v, 1)),
        "Note corrigée moyenne": all_c["note_moyenne"].map(lambda v: fr(v, 2)),
    })
    leads = r.leads.copy()
    if len(leads):
        leads = pd.DataFrame({
            "Type": leads["concept"], "Pôle": leads["pole"],
            "Même type, repérés dans le pôle": leads["concurrents_meme_concept"] + leads["concurrents_probables"],
            "Même type, position inconnue": leads["concurrents_non_localises"],
            "Restaurants dans le pôle": leads["restaurants_dans_le_pole"],
            "Avis dans le pôle": leads["avis_total_du_pole"].map(fr),
            "Score de la piste": leads["score_piste"].map(lambda v: fr(v, 2)),
        })
    sens = r.poles_sensitivity
    sensitivity = pd.DataFrame({
        "Distance de voisinage": sens["rayon_m"].map(lambda v: f"{v} m" + (
            " (retenue)" if v == config.DBSCAN_EPS_M else "")),
        "Nombre de pôles": sens["nb_poles"],
        "Restaurants dans le plus grand": sens["taille_1er"],
        "Restaurants dans le 2e": sens["taille_2e"],
    })
    big = _big_poles(r)
    contrast = " contre ".join(fr(v, 1) for v in big["avis_typique"])

    md = f"""# Résultats détaillés

> Ce fichier est **généré automatiquement** par `python run_pipeline.py` à partir des données de
> `data/raw/`. Ne pas le modifier à la main : il est recalculé et vérifié automatiquement.
> Pour l'explication de la démarche, voir le [README](README.md).

## En bref

{chr(10).join(f"{i}. {t}" for i, t in enumerate(findings(r), 1))}

> {CAVEAT}

## 1. Les données

{_table(log)}

- Source : export Google Maps (`data/raw/All_Niamey_Restaurants.csv`).
- {fr(s['pct_generic_google'])} % des fiches sont simplement étiquetées « Restaurant » par Google. En lisant
  aussi le nom de l'établissement (« pizza », « grill », « maquis », « pâtisserie »…), on a pu
  préciser le type de {fr(s['n_restaurants'] - s['n_generic'])} établissements ; {fr(s['n_generic'])} restent
  « Restaurant généraliste ».

![Parcours des données](docs/figures/01_parcours_des_donnees.png)

## 2. Ce que disent les avis

| Constat | Chiffre |
|---|---|
| Note Google moyenne du marché | {fr(s['market_mean_score'], 2)}★ |
| Nombre d'avis médian par restaurant | {fr(s['median_reviews'])} |
| Restaurants sans aucun avis | {fr(s['n_no_review'])} |
| Restaurants avec moins de 5 avis | {fr(s['pct_lt5_reviews'])} % |
| Restaurants notés 5★ dont la note repose sur 5 avis ou moins | {fr(s['n_five_star_le5'])} sur {fr(s['n_five_star'])} |
| Lien entre nombre d'avis et note | Plus un restaurant a d'avis, moins sa note est « parfaite » (corrélation de Spearman ρ = {fr(s['spearman_rho'], 2)}, {pval(s['spearman_p'])}) |
| Les notes diffèrent-elles selon le type de restaurant ? ({s['kruskal_groups']} types comparés) | {'Oui' if s['kruskal_p'] < 0.05 else 'Non'} (test de Kruskal-Wallis, {pval(s['kruskal_p'])}) |
| Avis (médiane) avec / sans lien web | {fr(s['median_reviews_web'], 1)} / {fr(s['median_reviews_noweb'], 1)} ({pval(s['p_web_reviews'])}) |
| dont : site propre ({fr(s['n_site'])} fiches) / réseau social ({fr(s['n_social'])} fiches) | {fr(s['median_reviews_site'], 1)} / {fr(s['median_reviews_social'], 1)} |
| Note (médiane, ≥ {config.RELIABLE_REVIEWS} avis) avec / sans lien web | {fr(s['median_score_web'], 1)} / {fr(s['median_score_noweb'], 1)} ({pval(s['p_web_score'])}) |

**Note corrigée** : on fait comme si chaque restaurant avait déjà reçu {config.PRIOR_REVIEWS} avis « moyens »
({fr(s['market_mean_score'], 2)}★) avant ses vrais avis. Exemple : 5★ sur 1 avis devient
{fr((config.PRIOR_REVIEWS * s['market_mean_score'] + 5) / (config.PRIOR_REVIEWS + 1), 2)}★, alors que 4,9★ sur
443 avis reste à {fr((config.PRIOR_REVIEWS * s['market_mean_score'] + 443 * 4.9) / (config.PRIOR_REVIEWS + 443), 2)}★.

*Comment lire « p » ?* C'est la probabilité d'observer un écart au moins aussi grand par pur hasard.
En dessous de 0,05, on considère que l'écart est réel ; au-dessus, on ne peut rien conclure.

![Notes corrigées](docs/figures/02_notes_corrigees.png)

## 3. Quel type de restaurant ouvrir ?

### Panorama

{_table(panorama)}

*Avis typiques / établissement* : nombre d'avis d'un établissement « ordinaire » du groupe
(moyenne géométrique, qui n'est pas faussée par une ou deux adresses très célèbres).

![Panorama](docs/figures/04_panorama_concepts.png)

### Classement d'opportunité

Score = {fr(w['demande'] * 100)} % **demande** + {fr(w['concurrence'] * 100)} % **concurrence**
+ {fr(w['marge'] * 100)} % **marge de progression**. Seuls les types comptant au moins
{config.MIN_CONCEPT_SIZE} établissements sont classés ; « Restaurant généraliste », « Hôtel-restaurant »
et « Cantine & traiteur » servent de référence.

{_ranking_table(r.concepts, r.concepts_robust, "Top 3 (simulations)", "Type de restaurant")}

*Demande*, *Concurrence* et *Marge* : les trois critères, notés de 0 (défavorable) à 1 (favorable) ; par
exemple, « Concurrence = 1 » désigne le type qui compte le moins d'établissements.
*Top 3 (simulations)* : part des {fr(config.N_SIMULATIONS)} simulations (échantillon de restaurants et poids des
critères tirés au hasard) où le type finit dans les 3 premiers. **Au-dessus de 50 %, le résultat est solide.**
*Confiance* : Bonne = au moins 8 établissements avec une note solide, Moyenne = 4 à 7, Faible = moins de 4.

![Matrice d'opportunité](docs/figures/05_matrice_opportunite.png)

![Robustesse](docs/figures/09_robustesse_concepts.png)

## 4. Où ?

{fr(s['n_geocoded'])} restaurants ({fr(s['pct_geocoded'])} %) ont une position exploitable (Plus Code Google).
{fr(s['n_default_position'])} autres ont un Plus Code, mais il est trompeur : plusieurs restaurants sans lien entre eux
partagent exactement le même point, sans doute celui que Google utilise quand il ne connaît pas l'adresse. On ignore
ces positions, qui créaient de faux regroupements.
L'arrondissement et le quartier sont estimés en rattachant chaque restaurant au centre de quartier le plus
proche (référentiel approximatif : `data/raw/niamey_quartiers_reference.csv`).

### Par arrondissement

{_ranking_table(r.arrondissements, r.arrondissements_robust, "N°1 (simulations)", "Arrondissement")}

*N°1 (simulations)* : part des {fr(config.N_SIMULATIONS)} simulations où l'arrondissement finit premier
(avec seulement {len(r.arrondissements)} arrondissements, un « top 3 » ne voudrait rien dire). Ces simulations déplacent
aussi les centres de quartier d'environ {config.QUARTIER_CENTER_ERROR_M} m au hasard, car ils sont approximatifs. En dessous de
{fr(config.CLEAR_WINNER_PCT)} %, on considère qu'aucun arrondissement ne se détache.

![Arrondissements](docs/figures/10_zones_arrondissements.png)

### Par pôle de restauration

Un **pôle** est un groupe de restaurants reliés de proche en proche : chacun a des voisins à moins de
{config.DBSCAN_EPS_M} m (au moins {config.DBSCAN_MIN_SAMPLES} restaurants ensemble). Comme les voisins s'enchaînent, un pôle peut
s'étendre sur plusieurs kilomètres : voir la colonne *Étendue*. On en trouve {s['n_poles']}, qui regroupent
{fr(s['n_in_poles'])} restaurants ; les {len(r.poles)} pôles d'au moins {config.MIN_ZONE_SIZE} restaurants sont classés
ci-dessous.

> **À lire avec prudence.** Les petits pôles arrivent en tête surtout parce qu'ils comptent peu de
> concurrents, mais leur confiance est *faible* : leur rang change beaucoup d'une simulation à l'autre.
> Entre les deux grands pôles, la différence d'avis typiques par restaurant ({contrast}) est un
> {_verdict(s['p_top2_poles'])}.

{_ranking_table(r.poles, r.poles_robust, "Top 3 (simulations)", "Pôle")}

Le découpage dépend de la distance choisie, surtout pour les grands pôles :

{_table(sensitivity)}

![Pôles](docs/figures/08_carte_poles.png)

## 5. Pistes concrètes : quel type, à quel endroit ?

Pour les types de restaurant les plus prometteurs, les pôles où ils sont absents (ou presque).
Le *score de la piste* (0 à 1) combine le score du type (40 %), le score du pôle (30 %) et la
fréquentation totale du pôle (30 %) : un type absent d'un pôle très fréquenté vaut plus qu'absent d'un pôle désert.

{_table(leads) if len(leads) else "_Aucune piste._"}

*Même type, repérés dans le pôle* : établissements localisés dans le pôle, plus ceux dont l'adresse cite une rue de ce
pôle. *Même type, position inconnue* : établissements impossibles à placer, donc peut-être dans le pôle.

### À vérifier d'abord : les concurrents sans position exacte

Avant de retenir une piste, il faut savoir où se trouvent ces établissements :

{_table(_to_check(r))}

## 6. Limites à garder en tête

- **Avis ≠ ventes.** Le nombre d'avis Google sert d'indicateur de fréquentation, mais beaucoup de clients
  ne laissent jamais d'avis, surtout dans les établissements populaires et informels.
- **Données incomplètes.** Extraction centrée sur les restaurants ; {fr(100 - s['pct_geocoded'])} % des
  établissements n'ont pas de position exploitable ; une partie des restaurants de Niamey n'est pas sur
  Google Maps.
- **Petits groupes.** Plusieurs types et pôles comptent moins de 15 établissements : la colonne
  *Confiance* et les simulations indiquent jusqu'où on peut s'y fier.
- **Quartiers approximatifs.** Les centres de quartiers sont des repères approximatifs, pas des limites officielles.
- **Photo à un instant donné.** Pas d'historique : impossible de voir les ouvertures/fermetures ni les tendances.
"""
    path.write_text(md, encoding="utf-8")
