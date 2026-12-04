"""Contrôle d'une pull request : la branche, le titre, et les tests d'un fix.

Lancé par le job `pr` de `.github/workflows/tests.yml`, avec trois variables
d'environnement : `BRANCHE`, `TITRE` et `BASE` (le SHA de base de la PR).
Bibliothèque standard seulement : le job n'installe rien avant de s'exécuter.

La décision est une fonction pure (`verifier`), pour qu'on la teste sans git.
"""

import os
import re
import subprocess
import sys

PREFIXES_BRANCHE = ("fix/", "feat/", "docs/", "perf/", "refactor/", "test/", "chore/", "ci/")

# `fix: x`, `fix(carte): x`, `fix!: x` — mais pas `fixture` ni `fixation`.
TITRE_FIX = re.compile(r"^fix(?![A-Za-z0-9_])", re.IGNORECASE)


def verifier(branche: str, titre: str, fichiers: list[str]) -> list[str]:
    """Les erreurs d'une PR, chacune avec la correction à faire. Vide si tout va bien."""
    erreurs = []
    if not branche.startswith(PREFIXES_BRANCHE):
        erreurs.append(
            f"La branche `{branche}` ne commence par aucun préfixe connu. "
            f"Renommer la branche avec l'un de : {', '.join(PREFIXES_BRANCHE)} "
            "(par exemple `git branch -m fix/ma-correction`, puis repousser)."
        )
    if TITRE_FIX.match(titre.strip()) and not any(f.startswith("tests/") for f in fichiers):
        erreurs.append(
            f"Le titre `{titre}` annonce un fix, mais la PR ne touche aucun fichier de `tests/`. "
            "Ajouter le test qui échoue sans la correction, ou changer le titre "
            "si ce n'est pas un fix."
        )
    return erreurs


def fichiers_modifies(base: str) -> list[str]:
    """Les fichiers que la PR change par rapport à sa base (historique complet requis)."""
    sortie = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [ligne for ligne in sortie.splitlines() if ligne]


def main() -> int:
    branche = os.environ.get("BRANCHE", "")
    titre = os.environ.get("TITRE", "")
    base = os.environ.get("BASE", "")
    if not branche or not titre or not base:
        print(
            "BRANCHE, TITRE et BASE doivent être définies : "
            "les passer en `env:` dans l'étape du workflow.",
            file=sys.stderr,
        )
        return 2
    erreurs = verifier(branche, titre, fichiers_modifies(base))
    for erreur in erreurs:
        print(f"ERREUR : {erreur}", file=sys.stderr)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
