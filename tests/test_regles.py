"""Les règles du dépôt qui tenaient dans un texte, rendues exécutables.

Chaque garde ici a déjà attrapé, ou aurait attrapé, une vraie erreur : une
colonne ajoutée à `SCHEMA_SAISIE` sans migration, un champ du client rendu sans
`escape()`, une dépendance de prod ajoutée sans en parler, une PR de correction
sans test. Le message d'échec dit quoi faire, pas seulement ce qui ne va pas.
"""

import re
import sqlite3
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from comptagefer.app import SCHEMA_SAISIE, create_app
from tests.test_carte import _count, _stops_db

RACINE = Path(__file__).resolve().parent.parent

# `tools/` n'est pas un paquet : on l'ajoute au chemin pour importer le script.
sys.path.insert(0, str(RACINE / "tools"))
from verifier_pr import verifier  # noqa: E402

# --- Migration : toute colonne de `SCHEMA_SAISIE` arrive sur une base ancienne ---

# Le tout premier schéma de `saisie`, tel que le commit 8204367 (« ajouter le
# formulaire mobile ») le crée. Figé ici : l'historique git n'est pas toujours
# là (la CI clone à profondeur 1), et ce schéma ne change plus jamais.
SCHEMA_INITIAL = """
CREATE TABLE saisie (
    client_id TEXT PRIMARY KEY,
    origin_stop_id TEXT NOT NULL,
    destination_stop_id TEXT NOT NULL,
    trip_id TEXT,
    passengers INTEGER,
    reliability INTEGER,
    pseudo TEXT,
    comment TEXT,
    standing INTEGER,
    snapshot TEXT,
    kind TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""

# `compte_id` n'est pas dans `SCHEMA_SAISIE` : `preparer_compte` l'ajoute après
# la recopie de `_clef_par_genre`, qui ne recopie que `SCHEMA_SAISIE`.
COLONNES_HORS_SCHEMA = {"compte_id"}

# Les colonnes qui existaient déjà quand la clé est devenue `(client_id, kind)` :
# aucune migration ne les ajoute, la reconstruction de la table les apporte.
COLONNES_AVANT_CLE_COMPOSITE = {
    "client_id", "kind", "origin_stop_id", "destination_stop_id", "origin_name",
    "destination_name", "trip_id", "passengers", "reliability", "pseudo",
    "comment", "standing", "seats_free", "imbalance", "snapshot", "created_at",
}


def _colonnes(database: Path) -> set[str]:
    with sqlite3.connect(database) as connection:
        return {row[1] for row in connection.execute("PRAGMA table_info(saisie)")}


def test_une_base_du_premier_schema_a_toutes_les_colonnes_de_schema_saisie(tmp_path):
    database = tmp_path / "app.db"
    with sqlite3.connect(database) as connection:
        connection.execute(SCHEMA_INITIAL)
        connection.execute(
            "INSERT INTO saisie (client_id, origin_stop_id, destination_stop_id, kind, "
            "created_at) VALUES ('ancien', 'A', 'B', 'count', '2026-01-01T00:00:00+00:00')"
        )

    create_app(tmp_path)

    attendu = {nom for nom, _ in SCHEMA_SAISIE} | COLONNES_HORS_SCHEMA
    colonnes = _colonnes(database)
    assert colonnes == attendu, (
        f"colonnes manquantes après migration : {sorted(attendu - colonnes)} ; "
        f"en trop : {sorted(colonnes - attendu)}. "
        "Une colonne de `SCHEMA_SAISIE` doit avoir son `ALTER TABLE saisie ADD COLUMN` "
        "dans `create_app` (comptagefer/app.py), gardé par un test sur `columns`."
    )
    with sqlite3.connect(database) as connection:
        lignes = list(connection.execute("SELECT client_id, kind FROM saisie"))
    assert lignes == [("ancien", "count")], (
        f"la migration a perdu ou abîmé la ligne existante : {lignes}. "
        "Recopier toutes les colonnes de l'ancienne table dans la nouvelle."
    )


def test_une_base_deja_a_cle_composite_recoit_les_colonnes_ajoutees_depuis(tmp_path):
    """Le cas qui compte en production : la clé composite est déjà posée.

    `_clef_par_genre` ne reconstruit alors pas la table, donc seul un
    `ALTER TABLE` peut apporter une colonne ajoutée à `SCHEMA_SAISIE` plus tard.
    Sur le premier schéma, la reconstruction masque l'oubli.
    """
    database = tmp_path / "app.db"
    nouvelles = [nom for nom, _ in SCHEMA_SAISIE if nom not in COLONNES_AVANT_CLE_COMPOSITE]
    anciennes = ", ".join(
        f"{nom} {type_}" for nom, type_ in SCHEMA_SAISIE if nom in COLONNES_AVANT_CLE_COMPOSITE
    )
    with sqlite3.connect(database) as connection:
        connection.execute(f"CREATE TABLE saisie ({anciennes}, PRIMARY KEY (client_id, kind))")
        connection.execute(
            "INSERT INTO saisie (client_id, kind, origin_stop_id, destination_stop_id, "
            "created_at) VALUES ('avant', 'count', 'A', 'B', '2026-01-01T00:00:00+00:00')"
        )

    create_app(tmp_path)

    manquantes = [nom for nom in nouvelles if nom not in _colonnes(database)]
    assert not manquantes, (
        f"colonnes de `SCHEMA_SAISIE` jamais ajoutées à une base existante : {manquantes}. "
        "Ajouter `ALTER TABLE saisie ADD COLUMN ...` dans `create_app` (comptagefer/app.py), "
        "sinon la production plante au démarrage ou perd la colonne."
    )


# --- Échappement : un champ du client n'arrive jamais brut dans une page publique ---

CHARGE = "</script><img src=x onerror=alert(1)>"

# Ce qui trahit un champ non échappé. La chaîne entière ne suffit pas : la carte
# neutralise `</` en `<\\/` dans son JSON, donc le `</script>` brut disparaît même
# quand `escape()` manque, et il reste `<img src=x onerror` en clair.
TRACES_BRUTES = (CHARGE, "<img src=x onerror", "<\\/script>")

# Les deux seuls endroits où la carte garde volontairement le texte brut : des
# chaînes JSON du `<script>`, où `</` est déjà neutralisé et que le script écrit
# par `textContent` (voir carte.py, `noms_bruts`). Un champ de plus ne doit pas
# les rejoindre sans que ce motif le dise.
CANAUX_BRUTS = re.compile(r'"(?:noms_bruts|incomplet_brut)": (?:\[[^\]]*\]|"[^"]*")')


def _traces_brutes(page: str) -> list[str]:
    page = CANAUX_BRUTS.sub("", page)
    return [trace for trace in TRACES_BRUTES if trace in page]


# Tous les champs texte que `POST /api/sessions` lit dans le corps (voir
# `_save_saisie`, `_materiel`, `_representativite`). Un champ de plus doit
# entrer ici.
CHAMPS_TEXTE = [
    "client_id",
    "origin_stop_id",
    "destination_stop_id",
    "origin_name",
    "destination_name",
    "trip_id",
    "pseudo",
    "comment",
    "materiel",
    "composition",
    "perimetre",
    "representativite",
    "snapshot",
]


def _pages_publiques(client: TestClient, client_id: str, stop: str) -> dict[str, str]:
    adresses = ["/", "/comptages", "/carte", "/classement", "/methode"]
    for kind in ("count", "serpent"):
        adresses.append("/releve?" + urlencode({"client_id": client_id, "kind": kind}))
    adresses.append("/gare?" + urlencode({"stop": stop}))
    adresses.append("/comptages?" + urlencode({"gare": stop}))
    return {adresse: client.get(adresse).text for adresse in adresses}


@pytest.mark.parametrize("champ", CHAMPS_TEXTE)
def test_un_champ_texte_du_client_n_arrive_jamais_brut_dans_une_page_publique(tmp_path, champ):
    _stops_db(tmp_path)
    client = TestClient(create_app(tmp_path))
    corps = _count(**{champ: CHARGE})
    reponse = client.post("/api/sessions", json=corps)
    assert reponse.status_code in (200, 422), reponse.text

    pages = _pages_publiques(client, corps["client_id"], corps["origin_stop_id"])
    for adresse, page in pages.items():
        assert not _traces_brutes(page), (
            f"`{champ}` est rendu sans échappement dans `{adresse}`. "
            "Passer la valeur par `escape()` (et `urlencode` dans une URL) là où la page "
            "la rend : toute donnée client est échappée."
        )


def test_un_champ_d_un_serpent_n_arrive_jamais_brut_dans_une_page_publique(tmp_path):
    """Les arrêts d'un serpent (`legs`) sont des champs texte du client aussi."""
    _stops_db(tmp_path)
    client = TestClient(create_app(tmp_path))
    corps = _count(kind="serpent")
    for cle in ("passengers",):
        corps.pop(cle)
    corps["legs"] = [
        {"stop_id": "StopArea:Lyon", "stop_name": CHARGE, "onboard": 10},
        {"stop_id": CHARGE, "stop_name": "Vienne", "boarded": 2, "alighted": 1},
        {"stop_id": "StopArea:Valence", "stop_name": "Valence", "boarded": 0, "alighted": 11},
    ]
    reponse = client.post("/api/sessions", json=corps)
    assert reponse.status_code in (200, 422), reponse.text

    pages = _pages_publiques(client, corps["client_id"], "StopArea:Lyon")
    for adresse, page in pages.items():
        assert not _traces_brutes(page), (
            f"un arrêt du serpent est rendu sans échappement dans `{adresse}`. "
            "Passer `stop_id` et `stop_name` par `escape()` là où la page les rend."
        )


# --- Dépendances : une dépendance de prod se justifie ---------------------------

DEPENDANCES_ATTENDUES = {
    "fastapi",
    "python-multipart",
    "uvicorn",
    "gtfs-realtime-bindings",
    "tzdata",
}


def _nom_de(exigence: str) -> str:
    for separateur in "<>=!~;[ ":
        exigence = exigence.split(separateur, 1)[0]
    return exigence.strip().lower()


def test_les_dependances_de_prod_sont_celles_que_la_liste_connait():
    pyproject = tomllib.loads((RACINE / "pyproject.toml").read_text(encoding="utf-8"))
    noms = {_nom_de(exigence) for exigence in pyproject["project"]["dependencies"]}
    ajoutees = sorted(noms - DEPENDANCES_ATTENDUES)
    retirees = sorted(DEPENDANCES_ATTENDUES - noms)
    assert not ajoutees and not retirees, (
        f"dépendances ajoutées : {ajoutees} ; retirées : {retirees}. "
        "Nouvelle dépendance de prod : la justifier dans la PR (pourquoi la stdlib ne "
        "suffit pas), puis l'ajouter à `DEPENDANCES_ATTENDUES` dans tests/test_regles.py. "
        "Dépendance retirée : la retirer de la liste."
    )


# --- Contrôle de PR : la décision de tools/verifier_pr.py -----------------------


def test_une_branche_conventionnelle_et_un_titre_sans_fix_passent():
    assert verifier("feat/carte", "feat: une carte", ["comptagefer/app.py"]) == []


@pytest.mark.parametrize(
    "prefixe", ["fix", "feat", "docs", "perf", "refactor", "test", "chore", "ci"]
)
def test_chaque_prefixe_de_branche_est_accepte(prefixe):
    assert verifier(f"{prefixe}/x", "docs: x", []) == []


def test_une_branche_sans_prefixe_est_refusee_et_la_correction_est_nommee():
    erreurs = verifier("ma-branche", "docs: x", [])
    assert len(erreurs) == 1
    assert "Renommer la branche" in erreurs[0] and "fix/" in erreurs[0]


def test_un_fix_sans_test_est_refuse_et_la_correction_est_nommee():
    erreurs = verifier("fix/x", "fix: x", ["comptagefer/app.py"])
    assert len(erreurs) == 1
    assert "tests/" in erreurs[0] and "Ajouter le test" in erreurs[0]


def test_un_fix_qui_touche_tests_passe():
    assert verifier("fix/x", "fix(carte): x", ["comptagefer/carte.py", "tests/test_carte.py"]) == []


def test_un_titre_qui_commence_par_un_mot_en_fix_n_est_pas_un_fix():
    assert verifier("feat/x", "fixture partagée", ["comptagefer/app.py"]) == []


def test_les_deux_erreurs_sont_rendues_ensemble():
    assert len(verifier("x", "fix: x", [])) == 2


# --- Références : un texte ne cite que des fichiers qui existent -----------------

_EXTENSIONS_CITEES = r"(?:md|py|yml|js|json)"

# Fichiers créés à l'exécution, à côté des bases : cités, jamais versionnés.
FICHIERS_D_EXECUTION = {"publish.json"}
_CITATION = re.compile(
    rf"`([\w][\w./-]*\.{_EXTENSIONS_CITEES})`"
    rf"|\]\(([\w][\w./-]*\.{_EXTENSIONS_CITEES})(?:#[^)]*)?\)"
)


def _fichiers_a_lire() -> list[Path]:
    fichiers = [f for motif in ("*.py", "*.md", "*.yml", "*.toml") for f in RACINE.glob(motif)]
    for dossier in ("comptagefer", "tests", "tools", ".github"):
        for motif in ("*.py", "*.md", "*.yml", "*.toml"):
            fichiers += (RACINE / dossier).rglob(motif)
    return sorted(f for f in fichiers if "__pycache__" not in f.parts)


def _existe(chemin: str, noms_connus: set[str]) -> bool:
    # Un chemin avec `/` se lit depuis la racine ; un nom nu (`conftest.py`) désigne
    # un fichier du dépôt, où qu'il soit.
    if "/" in chemin:
        return (RACINE / chemin).exists()
    return chemin in noms_connus or chemin in FICHIERS_D_EXECUTION


def _references_pendantes() -> list[str]:
    noms_connus = {
        f.name for f in RACINE.rglob("*") if f.is_file() and not {".venv", ".git"} & set(f.parts)
    }
    pendantes = []
    for fichier in _fichiers_a_lire():
        for numero, ligne in enumerate(fichier.read_text(encoding="utf-8").splitlines(), 1):
            for citation in _CITATION.finditer(ligne):
                chemin = citation.group(1) or citation.group(2)
                if not _existe(chemin, noms_connus):
                    pendantes.append(
                        f"{fichier.relative_to(RACINE)}:{numero} cite `{chemin}`, "
                        "qui n'existe pas depuis la racine du dépôt. "
                        "Corriger la référence (chemin complet, ou retirer la mention)."
                    )
    return pendantes


def test_aucun_texte_ne_cite_un_fichier_qui_n_existe_pas():
    assert not (pendantes := _references_pendantes()), "\n".join(pendantes)


# --- Smoke test Docker : il suit la navigation ---------------------------------


def test_le_smoke_test_docker_visite_chaque_page_de_la_navigation():
    from comptagefer.affichage import NAVIGATION

    workflow = (RACINE / ".github/workflows/docker-test.yml").read_text(encoding="utf-8")
    boucle = re.search(r"for chemin in (.+?); do", workflow)
    assert boucle, "la boucle `for chemin in` du smoke test est introuvable dans docker-test.yml"
    visitees = set(boucle.group(1).split())
    absentes = [href for href, _ in NAVIGATION if href not in visitees]
    assert not absentes, (
        f"{', '.join(absentes)} est dans la navigation (comptagefer/affichage.py) mais pas "
        "dans la boucle `for chemin in` de .github/workflows/docker-test.yml. "
        "Ajouter la route à cette boucle."
    )
