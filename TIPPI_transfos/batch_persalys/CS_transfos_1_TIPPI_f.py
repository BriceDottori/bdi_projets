"""Pilote d'une évaluation, suivant env() / _exec() de Case_3D_4_f.py.

Un dossier privé DATA/SRC/MESH/RESU par évaluation ; aucun maillage partagé.
Les ressources Slurm doivent être allouées AVANT l'appel à _exec.
"""
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET


OUTPUT_NAMES = ["v00_T_air_local_C", "v01_T_emetteurs_C", "v02_T_metal_C",
                "v03_part_evacuee_pct", "v04_P_metal_local_W",
                "v05_stockage_relatif", "v06_mauvaises_cellules_max", "v07_run_id",
                "v08_convergence_validee"]


def env():
    root = Path(os.environ.get("TIPPI_ROOT", Path(__file__).resolve().parents[1])).resolve()
    salome = "/software/rd/salome/logiciels/salome/V9_15_0/salome"
    return {"root_dir": root,
            "case_path": root / "CS_transfos_1_TIPPI",
            "mesh_script_path": root / "scripts_med/CS_transfos_1_TIPPI/scripts_transfos_TIPPI_1.py",
            "cs_bin_path": os.environ.get("TIPPI_CS_BIN",
                "/software/rd/saturne/code_saturne/9.0/arch/cronos_impi/bin"),
            "salome": salome,
            "nprocs": int(os.environ.get("TIPPI_NPROCS", os.environ.get("SLURM_NTASKS", "1"))),
            "run_prefix": "OT_Persalys_",
            # Réservés à la réactivation du modèle 0D. Aucun modèle n'est imposé.
            "modelica_enabled": False, "OM_xml_file": None, "dict_inputs_OM": {}}


def _exec(HexMeshSizeAir, HexMeshSizeWalls, HexMeshSolidSize,
          Inlet_Z_percent, Inlet_Y_percent, Outlet_Z_percent, Outlet_Y_percent,
          Room_surface, Room_ratio, Room_H, Renewal_Rate, Inlet_Speed,
          Hl_density, Hl_W_per_Cab, Cabinet_H, Cab_Em_Per, Cab_X_percent, Cab_Y_percent,
          Repartition_heatload, Tsupply, Tadj, Wall_f_integral, Wall_f_add_on):
    inputs = dict(locals())
    cfg = env()
    root, reference = cfg["root_dir"], cfg["case_path"]
    sys.path.insert(0, str(root / "lib"))
    from saturne_OT.base import ToolBox as tb
    from saturne_OT.base.Convergence import evaluate as evaluate_convergence

    for name, value in inputs.items():
        if not math.isfinite(value):
            raise ValueError("Entrée non finie : " + name)
    for name in ("Room_surface", "Room_ratio", "Room_H", "Renewal_Rate", "Inlet_Speed",
                 "Hl_density", "HexMeshSizeAir", "HexMeshSizeWalls", "HexMeshSolidSize"):
        if inputs[name] <= 0:
            raise ValueError("Entrée strictement positive requise : " + name)
    if Hl_W_per_Cab != 21800.0:
        raise ValueError("La capacité nominale validée dans les SRC est 21800 W/transfo")
    if not 0 <= Repartition_heatload <= 100:
        raise ValueError("Repartition_heatload doit être compris entre 0 et 100")
    heatload = Hl_density * Room_surface
    count = int(math.ceil(heatload / Hl_W_per_Cab))
    if count > 2:
        raise ValueError("Ce pilote scalaire couvre 1 ou 2 transfos ; au-delà déclarer les parts supplémentaires")
    # Même arrondi géométrique que le script MED et Case_3D_4.
    width = round((Room_surface / Room_ratio) ** 0.5, 2)
    length = round(width * Room_ratio, 2)
    notebook = {"Heatloads": heatload, "Qsupply": Room_surface * Room_H * Renewal_Rate / 3600.,
                "Room_W": width, "Room_L": length, "Room_H": Room_H,
                "Tsupply": Tsupply, "Tadj": Tadj,
                "Wall_f_integral": Wall_f_integral, "Wall_f_add_on": Wall_f_add_on,
                "Repartition_heatload": Repartition_heatload}
    if cfg["nprocs"] < 1:
        raise ValueError("TIPPI_NPROCS doit être positif")
    if not os.environ.get("SLURM_JOB_ID") and os.environ.get("TIPPI_ALLOW_LOCAL") != "1":
        raise RuntimeError("Lancer dans une allocation Slurm ; TIPPI_ALLOW_LOCAL=1 autorise un essai local explicite")
    if os.environ.get("SLURM_NTASKS") and cfg["nprocs"] > int(os.environ["SLURM_NTASKS"]):
        raise ValueError("Plus de rangs demandés que de tâches allouées")
    for path in (cfg["mesh_script_path"], reference / "DATA/setup.xml",
                 reference / "SRC/cs_tippi_convergence_monitor.h",
                 reference / "SRC/cs_user_source_terms.c", reference / "SRC/cs_transfos_5_test_config.h"):
        if not path.is_file():
            raise FileNotFoundError(path)
    for executable in (Path(cfg["salome"]), Path(cfg["cs_bin_path"]) / "code_saturne"):
        if not executable.is_file() or not os.access(str(executable), os.X_OK):
            raise FileNotFoundError("Exécutable indisponible : " + str(executable))
    if cfg["modelica_enabled"] and not cfg["OM_xml_file"]:
        raise ValueError("Renseigner le modèle 0D avant de réactiver Modelica")

    run_id = tb.createResultDir(reference, cfg["run_prefix"])
    case = reference / "RESU" / run_id
    report = {"run_id": run_id, "status": "preparing", "inputs": inputs,
              "notebook": notebook, "transformer_count": count,
              "nprocs": cfg["nprocs"], "host": socket.gethostname(),
              "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
              "case_id": os.environ.get("TIPPI_CASE_ID"),
              "campaign_dir": os.environ.get("TIPPI_CAMPAIGN_DIR"),
              "modelica_enabled": cfg["modelica_enabled"]}
    manifest = case / "evaluation.json"
    manifest.write_text(json.dumps(report, indent=2) + "\n")
    try:
        shutil.copytree(reference / "DATA", case / "DATA")
        shutil.copytree(reference / "SRC", case / "SRC", ignore=shutil.ignore_patterns("old", "*.bak", "__pycache__"))
        (case / "MESH").mkdir()
        (case / "RESU").mkdir()
        setup = case / "DATA/setup.xml"
        tb.setRestartPathCsXml(None, setup, None)
        tb.setNotebookCsXml(setup, notebook)
        tree = ET.parse(setup)
        if tree.findtext(".//time_parameters/time_passing") != "2":
            raise ValueError("La référence attendue est en steady avec pas local (time_passing=2)")
        if tree.findtext('.//source_terms/thermal_formula[@zone_id="2"]').strip() != "S = 0;\ndS = 0;":
            raise ValueError("La source GUI doit être nulle : puissance répartie dans les SRC")
        # Saturne accepte une limite absolue ou un nombre d'itérations ajoutées.
        # Le départ est neuf ici : ces deux limites ont alors la même valeur.
        limit = tree.findtext(".//time_parameters/iterations")
        if limit is None:
            limit = tree.findtext(".//time_parameters/iterations_add")
        if limit is None or int(limit) < 1:
            raise ValueError("Une limite d'itérations positive est requise dans le setup")
        expected_iteration = int(limit)
        report["expected_iteration"] = expected_iteration
        mesh_inputs = {k: v for k, v in inputs.items()
                       if k not in ("Tsupply", "Tadj", "Wall_f_integral", "Wall_f_add_on")}
        request = {"project_root": str(root), "mesh_script": str(cfg["mesh_script_path"]),
                   "mesh_directory": str(case / "MESH"), "mesh_inputs": mesh_inputs,
                   "mesh_report": str(case / "MESH/mesh_report.json")}
        request_file = case / "mesh_inputs.json"
        request_file.write_text(json.dumps(request, indent=2) + "\n")
        tracked = [cfg["mesh_script_path"]] + list((root / "lib").rglob("*.py"))
        tracked += [p for p in (case / "SRC").iterdir() if p.is_file()]
        tracked += [setup]
        report["sha256_inputs"] = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in tracked}
        report["status"] = "meshing"
        manifest.write_text(json.dumps(report, indent=2) + "\n")
        command = [cfg["salome"], "shell", "--", "python3",
                   str(root / "scripts_persalys/generer_maillage.py"), str(request_file)]
        with (case / "mesh_launcher.log").open("w") as log:
            subprocess.run(command, cwd=str(case), check=True, stdout=log, stderr=subprocess.STDOUT,
                           env=dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1"))
        mesh = json.loads(Path(request["mesh_report"]).read_text())
        generated = json.loads((case / "MESH/configuration.json").read_text())
        if generated["Nombre_transfos"] != count or generated["Heatloads"] != heatload:
            raise ValueError("Désaccord entre puissance/nombre de transfos du maillage et du calcul")
        meshes = [str(Path(p).resolve(strict=True)) for p in mesh["meshes"]]
        if len(meshes) != 7 or len(set(meshes)) != 7:
            raise ValueError("Sept MED communs distincts attendus")
        tb.setMeshesCsXml(None, setup, meshes, delExistingMeshes=True)
        report["cell_count_before_saturne"] = mesh["cell_count_before_saturne"]
        report["sha256_final_setup"] = hashlib.sha256(setup.read_bytes()).hexdigest()
        report["status"] = "solving"
        manifest.write_text(json.dumps(report, indent=2) + "\n")
        rc = tb.run_CS_model(case, "run", cfg["cs_bin_path"], cfg["nprocs"], notebook, str(setup),
                             cfg["OM_xml_file"] if cfg["modelica_enabled"] else None,
                             cfg["dict_inputs_OM"])
        if rc:
            raise RuntimeError("Saturne/Modelica a retourné le code " + str(rc))
        result = case / "RESU/run"
        report.update(tb.checkSolverResult(result, expected_iteration))
        convergence = evaluate_convergence(result, heatload, count)
        (result / "convergence.json").write_text(json.dumps(convergence, indent=2) + "\n")
        volumes = tb.readMonitoring(result / "monitoring/volumes_balances.csv")
        heat = tb.readMonitoring(result / "monitoring/local_heat_fraction.csv")
        storage = tb.readMonitoring(result / "monitoring/unsteady_fluxes.csv")
        outlets = tb.readMonitoring(result / "monitoring/outlet_balance.csv",
                                    allow_undefined_temperatures=True)
        report["outlet_undefined_temperature_counts"] = {
            name: sum(row[name] is None for row in outlets)
            for name in outlets[-1] if name.endswith("_temperature")}
        if any(int(rows[-1]["time_step"]) != expected_iteration for rows in (volumes, heat, storage, outlets)):
            raise ValueError("Les dernières sorties ne correspondent pas à la fin du calcul")
        if abs(heat[-1]["Q_source_W"] - heatload) > 1.e-8 * heatload:
            raise ValueError("Puissance du bilan incohérente avec l'entrée")
        window_start = expected_iteration - 200
        averages = {}
        for name, rows in (("volumes", volumes), ("heat", heat), ("storage", storage), ("outlets", outlets)):
            window = [r for r in rows if r["time_step"] > window_start]
            averages[name] = {}
            for key in rows[-1]:
                if key == "time_step":
                    continue
                available = [row[key] for row in window if row[key] is not None]
                averages[name][key] = sum(available) / len(available) if available else None
        report["outlet_available_samples_final_window"] = {
            key: sum(row[key] is not None for row in outlets if row["time_step"] > window_start)
            for key in outlets[-1] if key.endswith("_temperature")}
        report["outlet_warning"] = any(report["outlet_undefined_temperature_counts"].values())
        v, h, u = volumes[-1], heat[-1], storage[-1]
        outputs = (v["Room_air_temperature"], v["Emitters_temperature"], v["Enveloppe_temperature"],
                   h["Evacuated_complement_pct"], h["Q_local_total_W"], abs(u["all"]) / heatload,
                   float(report["bad_cells_max_criterion"]), float(run_id.rsplit("_", 1)[1]),
                   float(convergence["accepted"]))
        report.update(status="finished", outputs=dict(zip(OUTPUT_NAMES, outputs)),
                      last_volumes=v, last_heat=h, last_outlets=outlets[-1],
                      iteration_window_means=averages, averaging_window_iterations=200,
                      convergence=convergence,
                      scientific_convergence_certified=convergence["accepted"])
        # Fin normale et convergence scientifique restent deux notions distinctes.
        manifest.write_text(json.dumps(report, indent=2) + "\n")
        return outputs
    except Exception:
        report.update(status="failed", traceback=traceback.format_exc())
        manifest.write_text(json.dumps(report, indent=2) + "\n")
        raise


# Les noms suivent directement la signature du pilote, sans liste parallèle.
INPUT_NAMES = tuple(inspect.signature(_exec).parameters)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path, help="Dictionnaire JSON d'entrées ; pas de valeurs implicites")
    args = parser.parse_args()
    values = json.loads(args.inputs.read_text())
    print(dict(zip(OUTPUT_NAMES, _exec(**values))))
