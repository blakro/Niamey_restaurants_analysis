"""Tests automatiques : `python -m pytest`"""
import dataclasses
import math
import re

import numpy as np
import pandas as pd
import pytest

from niamey import cleaning, config, geo, opportunity, pipeline, report
from niamey.concepts import GENERIC, NON_FOOD, infer_concept, normalize_text

NF = config.NON_FOOD_CATEGORIES


@pytest.fixture(scope="module")
def results():
    """Toute l'analyse sur les vraies données, calculée une seule fois."""
    return pipeline.compute()


# ── Concepts ─────────────────────────────────────────────────────────────────
def test_normalize_text():
    assert normalize_text("Côté Jardin !") == "cote jardin"
    assert normalize_text("O’Takoss") == normalize_text("O'Takoss") == "o takoss"
    assert normalize_text(None) == ""


@pytest.mark.parametrize("name, category, expected", [
    ("Burger time", "Restaurant de cuisine d'Odisha", "Burger & fast-food"),   # étiquette Google fausse
    ("Palais de chawarma", "Restaurant diététique", "Tacos, chawarma & sandwichs"),
    ("Restaurant le mafé", "Restaurant thaï", "Cuisine africaine & locale"),
    ("PIZZA CLUB FONDAKAYAN", "Restaurant", "Pizzeria"),
    ("Maquis Doré", "Restaurant", "Cuisine africaine & locale"),
    ("Boulangerie Rayan", "Boulangerie", "Boulangerie & pâtisserie"),
    ("Two two seven", "Restauration rapide", "Burger & fast-food"),           # repli catégorie Google
    ("Amandine", "Restaurant", GENERIC),
    ("RA'SS", "Vente de légumes en gros", NON_FOOD),
    ("Restauran egyptien", "Épicerie", "Cuisine internationale"),             # le nom dit « restaurant »
    ("Atieké rond-point Maorey", "Restaurant", "Cuisine africaine & locale"),  # un seul « t »
    ("RESTAURANT AFRO GOURMAND", "Restaurant", "Cuisine africaine & locale"),
    ("Mariage Fayçal et Zeinabou", "Restaurant", NON_FOOD),                   # une annonce, pas un restaurant
    ("Mederessa Al Abrar", "Restaurant de fruits de mer", NON_FOOD),          # une école
])
def test_infer_concept(name, category, expected):
    assert infer_concept(name, category, NF)[0] == expected


# ── Note corrigée ────────────────────────────────────────────────────────────
def test_bayesian_score():
    score = pd.Series([5.0, 4.8, np.nan, 4.0])
    n = pd.Series([1, 1000, 0, 0])
    out = cleaning.bayesian_score(score, n, m=4.0, prior=10)
    assert out[0] == pytest.approx((10 * 4 + 5) / 11)
    assert out[1] == pytest.approx(4.8, abs=0.01)     # beaucoup d'avis → presque inchangé
    assert math.isnan(out[2]) and math.isnan(out[3])  # pas d'avis → pas de note


# ── Géographie ───────────────────────────────────────────────────────────────
def test_decode_plus_code():
    lat, lng = geo.decode_plus_code("G476+RX4, Bd du Zarmaganda")
    b = config.BBOX
    assert b["lat_min"] < lat < b["lat_max"] and b["lng_min"] < lng < b["lng_max"]
    assert all(math.isnan(v) for v in geo.decode_plus_code("rue de la tapoa"))
    assert all(math.isnan(v) for v in geo.decode_plus_code(np.nan))


def _places(streets):
    return pd.DataFrame({"name": [f"R{i}" for i in range(len(streets))], "street": streets})


def test_default_positions_are_ignored():
    """4 fiches sur la même case de 3 m (et la case voisine) = position fausse ; 2 fiches = plausible."""
    g = geo.geocode(_places(["G46G+J5R"] * 4 + ["G46G+J5F"] + ["F3X3+HQ2"] * 2 + ["G476+RX4", "rue de la tapoa"]))
    assert g["is_default_position"].tolist() == [True] * 5 + [False] * 4
    assert g["is_geocoded"].tolist() == [False] * 5 + [True] * 3 + [False]


def test_street_keys():
    assert geo.street_keys("8 Blvd Mali Bero") == geo.street_keys("Opp. Ola Station, Bd Mali Bero") == {"b mali bero"}
    assert geo.street_keys("G4H4+8R9, Bd du Zarmaganda") == {"b zarmaganda"}
    assert geo.street_keys("Unnamed Road") == geo.street_keys(np.nan) == set()


def test_probable_pole_needs_agreeing_neighbours():
    df = pd.DataFrame({
        "street": ["Bd A", "Bd A", "Bd A", "Bd B", "Bd B", "Bd B", "Bd C", "Bd C"],
        "pole": ["Nord", "Nord", "Position inconnue", "Nord", "Sud", "Position inconnue", "Nord", "Position inconnue"],
        "is_geocoded": [True, True, False, True, True, False, True, False],
    })
    out = geo.add_probable_poles(df)["pole_probable"]
    assert out[2] == "Nord"                       # tous les voisins de la rue sont au même endroit
    assert out.drop(2).isna().all()               # rue à cheval sur 2 pôles, un seul repère, ou déjà localisé


# ── Modèle d'opportunité ─────────────────────────────────────────────────────
def test_typical_reviews_is_geometric_mean():
    assert opportunity.typical_reviews([0, 0, 0]) == 0
    assert opportunity.typical_reviews([1, 3]) == pytest.approx(math.sqrt(2 * 4) - 1)
    # Insensible à une seule adresse très célèbre, contrairement à la moyenne.
    values = [2, 2, 2, 2, 2000]
    assert opportunity.typical_reviews(values) < 0.05 * np.mean(values)


def test_criteria_directions():
    m = pd.DataFrame({
        "avis_typique": [20.0, 2.0],
        "nb_etablissements": [5, 50],
        "note_moyenne": [3.5, 4.5],
    }, index=["rare et demandé", "saturé"])
    c = opportunity.criteria_scores(m)
    assert ((c >= 0) & (c <= 1)).all().all()
    assert c.loc["rare et demandé"].tolist() == [1.0, 1.0, 1.0]
    assert c.loc["saturé"].tolist() == [0.0, 0.0, 0.0]


# ── Données réelles ──────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def clean_df():
    df, _ = cleaning.clean(cleaning.load_raw())
    return df


def test_clean_dataset_is_consistent(clean_df):
    assert len(clean_df) > 400
    assert not clean_df["maps_url"].dropna().duplicated().any()
    assert (clean_df["concept"] != NON_FOOD).all()
    assert (clean_df["reviews_count"] >= 0).all()
    s = clean_df["score_bayes"].dropna()
    assert s.between(1, 5).all()
    assert clean_df.loc[~clean_df["is_rated"], "score_bayes"].isna().all()


def test_chains_ignore_generic_names(clean_df):
    chains = set(clean_df.loc[clean_df["is_chain"], "name"].map(normalize_text))
    assert "o takoss" in chains                      # vraie enseigne à deux adresses
    assert not chains & {"fast food", "fastfood"}    # simple nom générique, pas une chaîne


def test_funnel_steps_follow_labels():
    _, log = cleaning.clean(cleaning.load_raw())
    log.add("dont : exemple", 1)
    steps = pipeline.funnel_steps(log)["étape"].tolist()
    assert steps[0].startswith("Fiches") and steps[1] == cleaning.KEPT_LABEL
    assert all(s.startswith("dont") for s in steps[2:])


def test_robustness_is_reproducible(clean_df):
    groups = ["Pizzeria", "Bar & lounge", "Burger & fast-food"]
    a = opportunity.robustness(clean_df, "concept", groups, n_sim=200)
    b = opportunity.robustness(clean_df, "concept", groups, n_sim=200)
    pd.testing.assert_frame_equal(a, b)
    assert a["pct_top3"].eq(100).all()  # 3 groupes → toujours dans le top 3


def test_district_robustness_matches_simple_method_without_center_error(results):
    """Sans erreur sur les centres de quartier, on doit retrouver la méthode de base."""
    g = results.geo[results.geo["is_geocoded"]]
    names = results.arrondissements.index.tolist()
    base = opportunity.robustness(g, "arrondissement", names, n_sim=800, top_k=1)["pct_top3"]
    same = opportunity.district_robustness(g, geo.load_quartiers(), names, n_sim=800, center_error_m=0)["pct_top3"]
    assert same.sum() == pytest.approx(100)
    assert (same - base).abs().max() < 8


def test_real_default_positions(results):
    """Les 17 fiches citées dans le README, et aucune position partagée par 4 restaurants ou plus."""
    g = results.geo
    assert g.loc[g["street"].str.contains("G46G+J5R", regex=False, na=False), "is_default_position"].sum() == 17
    assert g[g["is_geocoded"]].groupby(["lat", "lng"]).size().max() < config.DEFAULT_POSITION_MIN_SHARED


def test_leads_count_competitors_without_exact_position(results):
    """Boulangerie Rayan n'a pas de position, mais sa rue est dans « Château 1 · Issa Béri » :
    on ne doit plus y annoncer « aucune boulangerie »."""
    rayan = results.geo.set_index("name").loc["Boulangerie Rayan"]
    assert not rayan["is_geocoded"] and rayan["pole_probable"] == "Château 1 · Issa Béri"
    leads = results.leads
    assert not ((leads["concept"] == rayan["concept"]) & (leads["pole"] == rayan["pole_probable"])).any()
    assert (leads["concurrents_meme_concept"] + leads["concurrents_probables"] <= 1).all()


def test_social_links_are_not_websites(clean_df):
    links = clean_df[clean_df["has_website"]].set_index("website")["is_social_link"]
    assert links[links.index.str.contains("facebook|instagram|tiktok|wa.me")].all()
    assert not links[links.index.str.contains("radisson|bravia|otacos|laysa")].any()


@pytest.mark.parametrize("p, pct, winner", [(0.30, 40, False), (0.001, 40, True), (0.30, 90, True)])
def test_where_finding_follows_the_tests(results, p, pct, winner):
    """Le texte n'annonce une zone gagnante que si les tests le permettent."""
    robust = results.arrondissements_robust.copy()
    robust["pct_top3"] = (100 - pct) / (len(robust) - 1)
    robust.loc[results.arrondissements.index[0], "pct_top3"] = pct
    r = dataclasses.replace(results, stats={**results.stats, "p_top2_poles": p}, arrondissements_robust=robust)
    text = next(t for t in report.findings(r) if t.startswith("**Où ?"))
    assert ("Aucune zone ne se détache" not in text) == winner
    assert ("trop peu pour trancher" in text) == (pct < config.CLEAR_WINNER_PCT)
    assert ("écart net" in text) == (p < 0.05)


# ── README ───────────────────────────────────────────────────────────────────
def test_update_readme_only_touches_the_block(tmp_path, monkeypatch):
    readme = tmp_path / "README.md"
    readme.write_text(f"Intro\n{report.START}\nancien\n{report.END}\nFin\n", encoding="utf-8")
    monkeypatch.setattr(report, "readme_block", lambda r: f"{report.START}\nnouveau\n{report.END}")
    assert report.update_readme(None, path=readme)
    text = readme.read_text(encoding="utf-8")
    assert text == f"Intro\n{report.START}\nnouveau\n{report.END}\nFin\n"


# ── Page d'accueil ───────────────────────────────────────────────────────────
def test_md_inline_is_safe():
    from niamey.homepage import md_inline
    assert md_inline("**gras** et *note corrigée*") == "<strong>gras</strong> et <em>note corrigée</em>"
    assert "<script>" not in md_inline("<script>alert(1)</script>")


def test_homepage_links_exist_and_numbers_match(results):
    import re as _re
    from niamey import homepage
    r = results
    page = homepage.build(r)
    local = [u for u in _re.findall(r'(?:href|src)="([^"]+)"', page) if not u.startswith("http")]
    assert local, "aucun lien local trouvé"
    for u in local:
        assert (config.DOCS_DIR / u).exists(), u
    from html import escape
    for label, value in report.dashboard_kpis(r):          # mêmes chiffres que le README
        assert escape(value) in page and escape(label) in page
    assert report.readme_block(r) == report.readme_block(r)  # pas de date : sortie stable


# ── Carte ────────────────────────────────────────────────────────────────────
def test_map_is_reproducible(tmp_path, results):
    """Deux exécutions sur les mêmes données donnent exactement le même fichier."""
    from niamey import maps
    r = results
    zones = pipeline.all_poles(r.geo)
    a, b = tmp_path / "a.html", tmp_path / "b.html"
    maps.build_map(r.geo, zones, path=a)
    maps.build_map(r.geo, zones.sample(frac=1, random_state=0), path=b)   # ordre du tableau indifférent
    assert a.read_bytes() == b.read_bytes()


def test_map_loads_its_own_libraries(tmp_path, results):
    """La carte ne dépend d'aucun site extérieur, sauf pour le fond de carte."""
    from niamey import maps
    path = tmp_path / "carte.html"
    maps.build_map(results.geo, pipeline.all_poles(results.geo), path=path)
    links = re.findall(r'<(?:script|link)[^>]*(?:src|href)="([^"]+)"', path.read_text(encoding="utf-8"))
    assert sorted(links) == sorted(maps.LOCAL_LIBRARIES.values())
    for link in links:
        assert (config.DOCS_DIR / link).is_file(), link
