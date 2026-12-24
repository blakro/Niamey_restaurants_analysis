"""Étape 4 du README — Positionner les restaurants sur la carte et repérer les pôles."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from openlocationcode import openlocationcode as olc
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import haversine_distances
from sklearn.neighbors import BallTree

from . import config
from .cleaning import PLUS_CODE_RE
from .concepts import normalize_text

EARTH_RADIUS_M = 6_371_000
ISOLATED = "Restaurant isolé"


# ── Géocodage ────────────────────────────────────────────────────────────────
def decode_plus_code(street: object, ref_lat: float = config.NIAMEY_LAT,
                     ref_lng: float = config.NIAMEY_LNG) -> tuple[float, float]:
    """« G476+RX4, Bd ... » → (lat, lng). Les codes courts sont complétés
    à partir du centre de Niamey. Renvoie (nan, nan) si aucun Plus Code."""
    if street is None or (isinstance(street, float) and np.isnan(street)) or pd.isna(street):
        return np.nan, np.nan
    match = PLUS_CODE_RE.search(str(street).upper())
    if not match:
        return np.nan, np.nan
    code = match.group(0)
    try:
        if olc.isFull(code):
            area = olc.decode(code)
        elif olc.isShort(code):
            area = olc.decode(olc.recoverNearest(code, ref_lat, ref_lng))
        else:
            return np.nan, np.nan
    except Exception:  # code invalide
        return np.nan, np.nan
    return round(area.latitudeCenter, 6), round(area.longitudeCenter, 6)


def default_positions(df: pd.DataFrame) -> pd.Series:
    """Repère les positions « par défaut » de Google (True = position fausse).

    Un Plus Code désigne une case d'environ 3 m. Quand au moins
    `DEFAULT_POSITION_MIN_SHARED` restaurants partagent exactement la même, ce
    n'est pas leur adresse mais le point que Google utilise faute de mieux
    (17 fiches sur « G46G+J5R », dont les adresses écrites citent pourtant des
    endroits différents). Laisser ces points créait de faux regroupements.
    """
    located = df[df["lat"].notna()]
    counts = located.groupby(["lat", "lng"]).size()
    centers = counts[counts >= config.DEFAULT_POSITION_MIN_SHARED].reset_index()
    out = pd.Series(False, index=df.index)
    if centers.empty:
        return out
    tree = BallTree(_to_radians(centers["lat"], centers["lng"]), metric="haversine")
    dist, _ = tree.query(_to_radians(located["lat"], located["lng"]), k=1)
    out.loc[located.index] = dist[:, 0] * EARTH_RADIUS_M <= config.DEFAULT_POSITION_RADIUS_M
    return out


def geocode(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute lat / lng (NaN si la position est inconnue, fausse ou hors de Niamey)."""
    out = df.copy()
    coords = out["street"].map(decode_plus_code)
    out["lat"] = [c[0] for c in coords]
    out["lng"] = [c[1] for c in coords]
    b = config.BBOX
    inside = out["lat"].between(b["lat_min"], b["lat_max"]) & out["lng"].between(b["lng_min"], b["lng_max"])
    out.loc[~inside, ["lat", "lng"]] = np.nan
    out["is_default_position"] = default_positions(out)
    out.loc[out["is_default_position"], ["lat", "lng"]] = np.nan
    out["is_geocoded"] = out["lat"].notna()
    return out


# ── Quartiers ────────────────────────────────────────────────────────────────
def load_quartiers(path=config.QUARTIERS_CSV) -> pd.DataFrame:
    """Référentiel (approximatif) des quartiers : nom, arrondissement, centre."""
    return pd.read_csv(path)


def _to_radians(lat, lng) -> np.ndarray:
    return np.radians(np.column_stack([lat, lng]))


def assign_quartier(df: pd.DataFrame, quartiers: pd.DataFrame) -> pd.DataFrame:
    """Rattache chaque restaurant géolocalisé au quartier de référence le plus proche."""
    out = df.copy()
    out["quartier"] = pd.NA
    out["arrondissement"] = pd.NA
    out["quartier_dist_m"] = np.nan
    geo = out["is_geocoded"]
    if not geo.any():
        return out
    tree = BallTree(_to_radians(quartiers["lat"], quartiers["lng"]), metric="haversine")
    dist, idx = tree.query(_to_radians(out.loc[geo, "lat"], out.loc[geo, "lng"]), k=1)
    idx = idx[:, 0]
    out.loc[geo, "quartier"] = quartiers["quartier"].values[idx]
    out.loc[geo, "arrondissement"] = quartiers["arrondissement"].values[idx]
    out.loc[geo, "quartier_dist_m"] = (dist[:, 0] * EARTH_RADIUS_M).round(0)
    out["is_periphery"] = out["quartier_dist_m"] > config.PERIPHERY_DIST_M
    return out


# ── Pôles de restauration (DBSCAN) ───────────────────────────────────────────
def find_poles(df: pd.DataFrame, eps_m: float = config.DBSCAN_EPS_M,
               min_samples: int = config.DBSCAN_MIN_SAMPLES) -> pd.Series:
    """Regroupe les restaurants proches en « pôles », de proche en proche.

    Renvoie un identifiant de pôle par restaurant : ≥ 0 = pôle,
    -1 = restaurant isolé, -2 = position inconnue.
    """
    labels = pd.Series(-2, index=df.index, dtype=int)
    geo = df["is_geocoded"]
    if geo.sum() < min_samples:
        return labels
    X = _to_radians(df.loc[geo, "lat"], df.loc[geo, "lng"])
    db = DBSCAN(eps=eps_m / EARTH_RADIUS_M, min_samples=min_samples,
                metric="haversine", algorithm="ball_tree").fit(X)
    labels.loc[geo] = db.labels_
    return labels


def name_poles(df: pd.DataFrame) -> dict[int, str]:
    """Nomme chaque pôle d'après le(s) quartier(s) le(s) plus représenté(s).

    Si le premier quartier regroupe moins de la moitié des restaurants du pôle,
    on cite les deux premiers (ex. « Château 1 · Issa Béri »).
    """
    names: dict[int, str] = {}
    for pid, grp in df[df["pole_id"] >= 0].groupby("pole_id"):
        top = grp["quartier"].value_counts()
        q = top.index[0]
        label = f"{q}"
        if top.iloc[0] / len(grp) < 0.5 and len(top) > 1:
            label = f"{q} · {top.index[1]}"
        if grp["is_periphery"].mean() > 0.5:
            label = f"Périphérie (vers {q})"
        names[int(pid)] = label
    # Désambiguïsation : deux pôles sur le même quartier → on précise N/S/E/O.
    by_label: dict[str, list[int]] = {}
    for pid, label in names.items():
        by_label.setdefault(label, []).append(pid)
    for label, pids in by_label.items():
        if len(pids) < 2:
            continue
        centers = df[df["pole_id"].isin(pids)].groupby("pole_id")[["lat", "lng"]].mean()
        clat, clng = centers["lat"].mean(), centers["lng"].mean()
        for pid in pids:
            dlat, dlng = centers.loc[pid, "lat"] - clat, centers.loc[pid, "lng"] - clng
            if abs(dlat) >= abs(dlng):
                suffix = "nord" if dlat > 0 else "sud"
            else:
                suffix = "est" if dlng > 0 else "ouest"
            names[pid] = f"{label} — {suffix}"
    return names


def add_poles(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["pole_id"] = find_poles(out)
    names = name_poles(out)
    out["pole"] = out["pole_id"].map(names)
    out.loc[out["pole_id"] == -1, "pole"] = ISOLATED
    out.loc[out["pole_id"] == -2, "pole"] = "Position inconnue"
    return out


def pole_extent_m(df: pd.DataFrame) -> pd.Series:
    """Étendue de chaque pôle : distance entre ses deux restaurants les plus éloignés."""
    def extent(grp: pd.DataFrame) -> float:
        X = _to_radians(grp["lat"], grp["lng"])
        return float(haversine_distances(X).max() * EARTH_RADIUS_M)
    return pd.Series({p: extent(x) for p, x in df[df["pole_id"] >= 0].groupby("pole")}, dtype=float)


def pole_sensitivity(df: pd.DataFrame, radii_m=(300, 400, 500, 600)) -> pd.DataFrame:
    """Les pôles changent-ils si l'on modifie la distance de voisinage ?"""
    rows = []
    for eps in radii_m:
        labels = find_poles(df, eps_m=eps)
        sizes = labels[labels >= 0].value_counts()
        rows.append({"rayon_m": eps, "nb_poles": len(sizes),
                     "taille_1er": int(sizes.iloc[0]) if len(sizes) else 0,
                     "taille_2e": int(sizes.iloc[1]) if len(sizes) > 1 else 0})
    return pd.DataFrame(rows)


# ── Pôle probable d'après la rue ─────────────────────────────────────────────
STREET_RE = re.compile(r"(bd|blvd|boulevard|av|ave|avenue|rue) (?:de la |de l |du |des |de )?(.+)")


def street_keys(street: object) -> set[str]:
    """« 8 Blvd Mali Bero, Niamey » → {« b mali bero »} (vide si aucune rue n'est citée)."""
    if street is None or pd.isna(street):
        return set()
    keys = set()
    for part in str(street).split(","):
        match = STREET_RE.fullmatch(re.sub(r"^\d+ ", "", normalize_text(part)))
        if match:
            keys.add(f"{match.group(1)[0]} {match.group(2)}")   # b(oulevard), a(venue), r(ue)
    return keys


def add_probable_poles(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `pole_probable` aux restaurants sans position dont l'adresse cite une rue.

    La rue doit être connue par au moins `STREET_MIN_REFS` restaurants localisés,
    dont `STREET_MIN_SHARE` dans le même pôle. Sert uniquement à ne pas annoncer
    « aucun concurrent » à tort : ces restaurants n'entrent dans aucun calcul de zone.
    """
    out = df.copy()
    keys = out["street"].map(street_keys)
    refs = pd.DataFrame({"rue": keys, "pole": out["pole"]})[out["is_geocoded"]].explode("rue").dropna()
    known: dict[str, str] = {}
    for street, poles in refs.groupby("rue")["pole"]:
        share = poles.value_counts(normalize=True)
        if (len(poles) >= config.STREET_MIN_REFS and share.iloc[0] >= config.STREET_MIN_SHARE
                and share.index[0] != ISOLATED):
            known[street] = share.index[0]
    guess = keys.map(lambda ks: next((known[k] for k in sorted(ks) if k in known), None))
    out["pole_probable"] = guess.where(~out["is_geocoded"])
    return out


def run(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Géocodage + quartiers + pôles, en une fois."""
    df = geocode(df_clean)
    df = assign_quartier(df, load_quartiers())
    return add_probable_poles(add_poles(df))
