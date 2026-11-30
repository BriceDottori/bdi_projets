"""Lancer les dix cas par sbatch, comme TIPPI locaux de grande hauteur.

Sans argument : lire CSV + JSON et soumettre un tableau Slurm (un cas actif).
--prepare-only : préparer les entrées sans soumettre.
--campaign et --case sont utilisés par le script Slurm pour évaluer un cas.
"""
import argparse
import csv
from datetime import datetime
import json
import math
import os
from pathlib import Path
import subprocess
import traceback

from CS_transfos_1_TIPPI_f import INPUT_NAMES, OUTPUT_NAMES, _exec


ROOT = Path(__file__).resolve().parents[1]


def read_cases(plan, fixed_path):
    """Réunir les variables du CSV et les constantes du JSON, sans alias."""
    fixed = json.loads(fixed_path.read_text(encoding="utf-8-sig"))
    if not isinstance(fixed, dict):
        raise ValueError("Le JSON doit contenir un dictionnaire de paramètres fixes")
    for name, value in fixed.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Valeur numérique finie requise dans le JSON : " + name)
    with plan.open(newline="", encoding="utf-8-sig") as f:
        first_line = f.readline()
        f.seek(0)
        reader = csv.DictReader(f, delimiter=";" if ";" in first_line else ",")
        header = reader.fieldnames or []
        if not header or len(header) != len(set(header)):
            raise ValueError("En-tête CSV absent ou colonnes en double")
        variables = set(header) - {"case_id"}
        unknown = (variables | set(fixed)) - set(INPUT_NAMES)
        overlap = variables & set(fixed)
        missing = set(INPUT_NAMES) - (variables | set(fixed))
        if unknown or overlap or missing:
            raise ValueError(f"Inconnus : {sorted(unknown)} ; CSV et JSON : {sorted(overlap)} ; "
                             f"manquants : {sorted(missing)}")
        cases = []
        identifiers = set()
        for line, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Nombre de champs incorrect, ligne {line}")
            case_id = row.get("case_id", f"a{len(cases)+1:04d}").strip()
            if (not case_id or case_id in identifiers or case_id in (".", "..")
                    or "/" in case_id or "\\" in case_id):
                raise ValueError(f"case_id vide, répété ou invalide, ligne {line}")
            values = dict(fixed)
            for name in variables:
                values[name] = float(row[name])
                if not math.isfinite(values[name]):
                    raise ValueError(f"Valeur non finie : {name}, ligne {line}")
            cases.append({"case_id": case_id, "entrees": {n: values[n] for n in INPUT_NAMES}})
            identifiers.add(case_id)
    if len(cases) != 10:
        raise ValueError("Le CSV doit contenir exactement dix cas")
    return cases


def run_case(campaign, index):
    """Évaluer le point attribué par Slurm avec le pilote existant."""
    if not os.environ.get("SLURM_JOB_ID"):
        raise RuntimeError("L'évaluation d'un cas doit se faire dans un job Slurm")
    cases = json.loads((campaign / "entrees.json").read_text())["cas"]
    if not 0 <= index < len(cases):
        raise ValueError("Indice du cas hors du plan")
    case = cases[index]
    folder = campaign / case["case_id"]
    folder.mkdir(exist_ok=False)
    (folder / "entrees.json").write_text(json.dumps(case, indent=2) + "\n")
    print("Début du cas", case["case_id"], flush=True)
    os.environ["TIPPI_CASE_ID"] = case["case_id"]
    os.environ["TIPPI_CAMPAIGN_DIR"] = str(campaign)
    try:
        values = _exec(**case["entrees"])
        outputs = dict(zip(OUTPUT_NAMES, values))
        (folder / "resultats.json").write_text(json.dumps(outputs, indent=2) + "\n")
        # Un CSV par cas évite tout fichier partagé en écriture entre jobs.
        with (folder / "resultats.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["case_id"] + list(OUTPUT_NAMES), delimiter=";")
            writer.writeheader()
            writer.writerow(dict(case_id=case["case_id"], **outputs))
        print("Cas terminé :", case["case_id"], outputs, flush=True)
    except Exception:
        (folder / "erreur.log").write_text(traceback.format_exc())
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=ROOT / "plan_exp/plan_experience.csv")
    parser.add_argument("--fixed", type=Path, help="Défaut : parametres_fixes.json à côté du CSV")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--campaign", type=Path, help="Dossier de campagne, transmis par Slurm")
    parser.add_argument("--case", type=int, help="Indice du cas, transmis par Slurm")
    args = parser.parse_args()
    if args.campaign is not None or args.case is not None:
        if args.campaign is None or args.case is None:
            parser.error("--campaign et --case doivent être fournis ensemble")
        run_case(args.campaign.resolve(strict=True), args.case)
        return

    plan = args.plan.resolve(strict=True)
    fixed = (args.fixed or plan.with_name("parametres_fixes.json")).resolve(strict=True)
    cases = read_cases(plan, fixed)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    campaign = ROOT / "scripts_persalys/resultats" / ("campagne_10_" + stamp)
    campaign.mkdir(parents=True, exist_ok=False)
    (campaign / "entrees.json").write_text(json.dumps(
        {"plan": str(plan), "parametres_fixes": str(fixed), "cas": cases}, indent=2) + "\n")
    print("Campagne préparée :", campaign, flush=True)
    if args.prepare_only:
        print("Aucun job soumis (--prepare-only).")
        return
    # Une tâche par cas, avec au plus une tâche du tableau active à la fois.
    command = ["sbatch", "--parsable", "--array=0-9%1", "--chdir=" + str(campaign),
               "--output=" + str(campaign / "slurm_%A_%a.out"),
               "--error=" + str(campaign / "slurm_%A_%a.err"),
               str(ROOT / "scripts_persalys/cronos_10_cas.sbatch"), str(campaign)]
    job_id = subprocess.check_output(command, universal_newlines=True).strip().split(";")[0]
    (campaign / "soumission.json").write_text(json.dumps(
        {"job_id": job_id, "commande": command}, indent=2) + "\n")
    print("Tableau Slurm soumis :", job_id, "— dix cas, un cas actif, 2 × 48 rangs par cas.")


if __name__ == "__main__":
    main()
