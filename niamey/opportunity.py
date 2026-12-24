"""Étapes 5 et 6 du README — Modèle d'opportunité : quel type de restaurant, et où ?

Pour chaque groupe (un concept comme « Pizzeria », ou une zone de la ville),
on répond à trois questions simples, notées de 0 (défavorable) à 1 (favorable) :

1. **Demande** — un établissement typique de ce groupe attire-t-il beaucoup de
   clients ? Mesure : nombre d'avis Google « typique » par établissement
   (moyenne géométrique, insensible aux 2-3 adresses très célèbres).
2. **Concurrence** — y a-t-il peu d'établissements de ce type ?
   (moins il y en a, plus la note est haute)
3. **Marge de progression** — les clients sont-ils seulement moyennement
   satisfaits de l'offre actuelle ? Une note moyenne de 3,5★ donne 1 (beaucoup
   de place pour mieux faire), une note de 4,5★ donne 0.

Score d'opportunité = moyenne pondérée des trois (poids dans `config.WEIGHTS`).

Les petits groupes étant fragiles, on vérifie la robustesse du classement par
simulation : on rejoue le calcul des milliers de fois en tirant au hasard un
échantillon de restaurants légèrement différent et des poids légèrement
différents, puis on compte combien de fois chaque groupe finit dans le top 3.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

SATISFACTION_SCALE = (3.5, 4.5)  # note ≤ 3,5★ → marge 1 ; note ≥ 4,5★ → marge 0
CRITERIA = ["demande", "concurrence", "marge"]


def typical_reviews(reviews: pd.Series) -> float:
    """Nombre d'avis « typique » par établissement (moyenne géométrique de 1+avis, moins 1)."""
    r = np.asarray(reviews, dtype=float)
    if r.size == 0:
        return np.nan
    return float(np.expm1(np.log1p(r).mean()))


def group_metrics(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Indicateurs bruts par groupe."""
    g = df.groupby(by, observed=True)
    out = pd.DataFrame({
        "nb_etablissements": g.size(),
        "nb_notes": g["is_rated"].sum(),
        "nb_notes_fiables": g["reviews_count"].apply(lambda x: int((x >= config.RELIABLE_REVIEWS).sum())),
        "avis_total": g["reviews_count"].sum(),
        "avis_typique": g["reviews_count"].apply(typical_reviews),
        "note_moyenne": g["score_bayes"].mean(),
    })
    out["part_du_marche_pct"] = 100 * out["nb_etablissements"] / len(df)
    return out


def _minmax(s: pd.Series) -> pd.Series:
    rng = s.max() - s.min()
    if not np.isfinite(rng) or rng == 0:
        return pd.Series(0.5, index=s.index)
    return (s - s.min()) / rng


def criteria_scores(metrics: pd.DataFrame) -> pd.DataFrame:
    """Transforme les indicateurs bruts en trois notes de 0 à 1."""
    lo, hi = SATISFACTION_SCALE
    return pd.DataFrame({
        "demande": _minmax(np.log1p(metrics["avis_typique"])),
        "concurrence": _minmax(-np.log(metrics["nb_etablissements"])),
        "marge": ((hi - metrics["note_moyenne"]) / (hi - lo)).clip(0, 1).fillna(0.5),
    }, index=metrics.index)


def confidence_label(n_reliable: int) -> str:
    if n_reliable >= 8:
        return "Bonne"
    if n_reliable >= 4:
        return "Moyenne"
    return "Faible"


def score_groups(df: pd.DataFrame, by: str, min_size: int,
                 exclude: set[str] | None = None,
                 weights: dict[str, float] | None = None) -> pd.DataFrame:
    """Classement des groupes par score d'opportunité."""
    weights = weights or config.WEIGHTS
    metrics = group_metrics(df, by)
    eligible = metrics["nb_etablissements"] >= min_size
    if exclude:
        eligible &= ~metrics.index.isin(list(exclude))
    m = metrics[eligible].copy()
    crit = criteria_scores(m)
    m = m.join(crit)
    m["score_opportunite"] = sum(m[c] * w for c, w in weights.items())
    m["confiance"] = m["nb_notes_fiables"].map(confidence_label)
    m = m.sort_values("score_opportunite", ascending=False)
    m["rang"] = np.arange(1, len(m) + 1)
    return m


WEIGHT_CONCENTRATION = 10.0  # plus c'est grand, plus les poids simulés restent proches de la référence


def _random_weights(rng: np.random.Generator) -> np.ndarray:
    return rng.dirichlet(np.array([config.WEIGHTS[c] for c in CRITERIA]) * WEIGHT_CONCENTRATION)


def _ranks(log_demand: np.ndarray, sizes: np.ndarray, notes: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Rang de chaque groupe pour une simulation (mêmes critères que `criteria_scores`)."""
    lo, hi = SATISFACTION_SCALE
    demand = _minmax(pd.Series(log_demand)).to_numpy()
    competition = _minmax(pd.Series(-np.log(sizes))).to_numpy()
    margin = np.nan_to_num(np.clip((hi - notes) / (hi - lo), 0, 1), nan=0.5)
    order = np.argsort(-(weights[0] * demand + weights[1] * competition + weights[2] * margin))
    ranks = np.empty(len(order), dtype=int)
    ranks[order] = np.arange(1, len(order) + 1)
    return ranks


def _summarize_ranks(ranks: np.ndarray, groups: list[str], top_k: int) -> pd.DataFrame:
    return pd.DataFrame({
        "pct_top3": 100 * (ranks <= top_k).mean(axis=0),
        "rang_median": np.median(ranks, axis=0),
        "rang_p10": np.percentile(ranks, 10, axis=0),
        "rang_p90": np.percentile(ranks, 90, axis=0),
    }, index=groups)


def robustness(df: pd.DataFrame, by: str, groups: list[str],
               n_sim: int = config.N_SIMULATIONS, seed: int = config.RANDOM_SEED,
               top_k: int = 3) -> pd.DataFrame:
    """Rejoue le classement `n_sim` fois avec (1) un rééchantillonnage des
    restaurants de chaque groupe et (2) des poids tirés autour des poids de
    référence. Renvoie, par groupe, la fréquence d'apparition dans le top k et
    la fourchette de rang (10e – 90e centile)."""
    rng = np.random.default_rng(seed)
    sub = df[df[by].isin(groups)]
    parts = {g: sub[sub[by] == g][["reviews_count", "score_bayes"]].to_numpy() for g in groups}
    ranks = np.zeros((n_sim, len(groups)), dtype=int)
    n = np.array([len(parts[g]) for g in groups], dtype=float)

    for s in range(n_sim):
        demand, sat = [], []
        for g in groups:
            arr = parts[g]
            sample = arr[rng.integers(0, len(arr), len(arr))]
            demand.append(np.log1p(sample[:, 0]).mean())
            notes = sample[:, 1][~np.isnan(sample[:, 1])]
            sat.append(notes.mean() if notes.size else np.nan)
        ranks[s] = _ranks(np.array(demand), n, np.array(sat), _random_weights(rng))
    return _summarize_ranks(ranks, groups, top_k)


def district_robustness(df: pd.DataFrame, quartiers: pd.DataFrame, groups: list[str],
                        n_sim: int = config.N_SIMULATIONS, seed: int = config.RANDOM_SEED,
                        center_error_m: float = config.QUARTIER_CENTER_ERROR_M,
                        top_k: int = 1) -> pd.DataFrame:
    """Comme `robustness`, pour les arrondissements, avec une source d'erreur de plus :
    les centres de quartier sont approximatifs. Chaque simulation les déplace au
    hasard, puis rattache à nouveau chaque restaurant au centre le plus proche."""
    rng = np.random.default_rng(seed)
    quartiers = quartiers[quartiers["arrondissement"].isin(groups)]
    m_per_deg = np.pi * 6_371_000 / 180
    scale = np.array([m_per_deg, m_per_deg * np.cos(np.radians(config.NIAMEY_LAT))])
    points = df[["lat", "lng"]].to_numpy() * scale
    centers = quartiers[["lat", "lng"]].to_numpy() * scale
    code = pd.Categorical(quartiers["arrondissement"], categories=groups).codes
    log_reviews = np.log1p(df["reviews_count"].to_numpy(dtype=float))
    notes = df["score_bayes"].to_numpy(dtype=float)
    k = len(groups)
    ranks = np.zeros((n_sim, k), dtype=int)

    for s in range(n_sim):
        moved = centers + rng.normal(0, center_error_m, centers.shape)
        nearest = ((points[:, None, :] - moved[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        pick = rng.integers(0, len(points), len(points))
        group = code[nearest][pick]
        rated = ~np.isnan(notes[pick])
        size = np.maximum(np.bincount(group, minlength=k), 1)
        n_rated = np.bincount(group[rated], minlength=k)
        demand = np.bincount(group, weights=log_reviews[pick], minlength=k) / size
        total = np.bincount(group[rated], weights=notes[pick][rated], minlength=k)
        note = np.divide(total, n_rated, out=np.full(k, np.nan), where=n_rated > 0)
        ranks[s] = _ranks(demand, size.astype(float), note, _random_weights(rng))
    return _summarize_ranks(ranks, groups, top_k)


def concept_zone_leads(df: pd.DataFrame, concepts: pd.DataFrame, zones: pd.DataFrame,
                       top_concepts: int = 4, max_competitors: int = 1,
                       n_leads: int = 10) -> pd.DataFrame:
    """Pistes concrètes : un concept prometteur dans un pôle prometteur où ce
    concept est absent ou quasi absent (≤ `max_competitors`).

    Un tiers des restaurants n'a pas de position exacte : ceux dont la rue
    désigne un pôle (`pole_probable`) comptent comme concurrents ; les autres
    sont signalés dans `concurrents_non_localises`, car « aucun concurrent
    repéré » ne veut pas dire « aucun concurrent »."""
    best = concepts.head(top_concepts).index.tolist()
    counts = (df[df["pole"].isin(zones.index)]
              .groupby(["pole", "concept"]).size().unstack(fill_value=0))
    unlocated = df[~df["is_geocoded"]]
    probable = unlocated.groupby(["pole_probable", "concept"]).size()
    unknown = unlocated[unlocated["pole_probable"].isna()].groupby("concept").size()
    rows = []
    for c in best:
        for z in zones.index:
            n_same = int(counts.loc[z, c]) if (z in counts.index and c in counts.columns) else 0
            n_probable = int(probable.get((z, c), 0))
            if n_same + n_probable > max_competitors:
                continue
            rows.append({
                "concept": c,
                "pole": z,
                "concurrents_meme_concept": n_same,
                "concurrents_probables": n_probable,
                "concurrents_non_localises": int(unknown.get(c, 0)),
                "restaurants_dans_le_pole": int(zones.loc[z, "nb_etablissements"]),
                "avis_total_du_pole": int(zones.loc[z, "avis_total"]),
                "score_concept": concepts.loc[c, "score_opportunite"],
                "score_pole": zones.loc[z, "score_opportunite"],
            })
    leads = pd.DataFrame(rows)
    if leads.empty:
        return leads
    # Le trafic du pôle compte : un concept absent d'un pôle très fréquenté est
    # plus intéressant qu'absent d'un pôle désert.
    traffic = _minmax(np.log1p(leads["avis_total_du_pole"]))
    leads["score_piste"] = (0.4 * leads["score_concept"] + 0.3 * leads["score_pole"] + 0.3 * traffic).round(3)
    return leads.sort_values("score_piste", ascending=False).head(n_leads).reset_index(drop=True)
