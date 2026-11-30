"""One Slurm slot: mesh, check, solve and checkpoint the fixed TIPPI design.

Exit 10 asks the enclosing batch to requeue this same slot. Scientific
non-convergence continues from a checked checkpoint up to the iteration limit.
Failed cases retain their diagnostics and are never retried automatically;
the slot continues with its next case.
"""
import argparse
import csv
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET

from check_campaign import evaluate
from retain_campaign_outputs import retain
from summarize_campaign import refresh as refresh_summary
from summarize_campaign import certificate_valid
from campaign_common import control_dir, read_plan, read_state, run_name, settings

ROOT = Path(__file__).resolve().parents[1]
SALOME = "/software/shared/salome/logiciels/salome/V9_15_0/salome"
VERSION = "9.0.2-patch-1b5766a97"
STOP_REQUESTED = False


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def update_summary(campaign, force=False):
    try:
        refresh_summary(campaign, force=force)
    except Exception as error:
        print(f"Campaign summary update failed: {error!r}", file=sys.stderr, flush=True)


def atomic_json(path, obj):
    temp = path.with_name(path.name + f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checkpoint_iteration(path):
    command = ["code_saturne", "bdump", "--section", "nbre_pas_de_temps", "-e", str(path / "main.csc")]
    result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=90)
    values = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if len(values) != 1 or not re.fullmatch(r"\d+", values[0]):
        raise ValueError(f"Cannot read checkpoint iteration: {result.stdout!r}")
    return int(values[0])


def attempt_xml(base, destination, checkpoint=None):
    tree = ET.parse(base)
    root = tree.getroot()
    assert root.findtext(".//time_parameters/time_passing") == "2"
    restart = root.find(".//start_restart")
    for item in list(restart):
        if item.tag == "restart":
            restart.remove(item)
    previous = 0
    if checkpoint:
        previous = checkpoint_iteration(checkpoint)
        ET.SubElement(restart, "restart", path=str(checkpoint))
    maximum = settings()["solver"]["maximum_iterations"]
    if previous >= maximum:
        raise ValueError("Checkpoint already reached the cumulative iteration limit")
    if checkpoint:
        if not (checkpoint / "mesh_input.csm").is_file():
            raise FileNotFoundError("Restart requires the saved mesh with its internal interfaces")
        # The inherited template enables preprocessing on restart. Applying
        # joins/group insertion again to the saved coupled mesh merges the
        # fluid/solid labels. Reuse that mesh unchanged with its checkpoint.
        domain = root.find("solution_domain")
        if domain is None:
            domain = ET.SubElement(root, "solution_domain")
        preprocess = domain.find("preprocess_on_restart")
        if preprocess is None:
            preprocess = ET.SubElement(domain, "preprocess_on_restart")
        preprocess.text = "no"
    root.find(".//time_parameters/iterations").text = str(maximum)
    # Scalar histories and profiles retain their frequencies. Full 3-D fields
    # are written at each attempt's end; no large periodic snapshots needed.
    for frequency in root.findall(".//output/writer/frequency"):
        frequency.set("period", "none")
        frequency.text = None
    ET.indent(tree, space="  ")
    tree.write(destination, encoding="utf-8", xml_declaration=True)
    return previous


def request_stop(_signal, _frame):
    global STOP_REQUESTED
    STOP_REQUESTED = True


def run_logged(command, log, cwd, env=None, timeout=None):
    with log.open("w") as output:
        subprocess.run(command, cwd=cwd, env=env, stdout=output,
                       stderr=subprocess.STDOUT, check=True, timeout=timeout)


def select_case(campaign, slot, slots):
    assigned = [row["case_id"] for row in read_plan(campaign)][slot::slots]
    for case_id in assigned:
        path = campaign / case_id
        state = read_state(path)
        if state.get("status") == "accepted":
            certificate = json.loads((path / "RESU" / state["run_id"] / "convergence.json").read_text())
            if not certificate_valid(certificate):
                raise RuntimeError(f"Case {case_id} has no valid convergence certificate")
        if state.get("status") not in ("accepted", "set_aside", "technical_error"):
            return path, state
    return None, {}


def continue_slot(campaign, slot, slots):
    """Requeue for the next eligible case, unless an operational stop applies."""
    # Slurm's end-of-allocation signal also sets STOP_REQUESTED. It must
    # still allow the usual checkpoint/requeue cycle; only PAUSE forbids it.
    if (control_dir(campaign) / "PAUSE").exists():
        return 0
    remaining, _ = select_case(campaign, slot, slots)
    if remaining is None:
        return 0
    print(f"Slot {slot}: next case {remaining.name}; requesting requeue", flush=True)
    set_job_name(remaining.name)
    return 10


def set_job_name(case_id):
    # Use the array element explicitly: the numeric ArrayJobID would rename
    # every element when this slot happens to carry the parent job ID.
    if os.environ.get("SLURM_ARRAY_JOB_ID") and os.environ.get("SLURM_ARRAY_TASK_ID"):
        job = f"{os.environ['SLURM_ARRAY_JOB_ID']}_{os.environ['SLURM_ARRAY_TASK_ID']}"
    else:
        job = os.environ["SLURM_JOB_ID"]
    name = f"{case_id}_tippi"
    try:
        subprocess.run(["scontrol", "update", f"JobId={job}", f"JobName={name}"],
                       check=True, capture_output=True, text=True, timeout=10)
        print(f"Slurm job {job}: {name}", flush=True)
    except (OSError, subprocess.SubprocessError) as error:
        # A display-only update must never stop or restart the solver.
        print(f"Cannot set Slurm job name to {name}: {error}", file=sys.stderr, flush=True)


def main(campaign, slot):
    common = settings()
    slots = common["resources"]["maximum_concurrent_cases"]
    assert 0 <= slot < slots
    control = control_dir(campaign)
    control.mkdir(parents=True, exist_ok=True)
    job = os.environ["SLURM_JOB_ID"]
    started = float(os.environ.get("TIPPI_JOB_START_EPOCH", time.time()))
    deadline = started + common["resources"]["solver_segment_seconds"]
    signal.signal(signal.SIGUSR1, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    with (control / f"slot_{slot:02d}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder, state = select_case(campaign, slot, slots)
        if folder is None:
            return 0
        set_job_name(folder.name)
        if (control / "PAUSE").exists():
            raise RuntimeError("Campaign PAUSE marker is present")
        # Shared environment failures must stop the slot, not mark every
        # remaining case as failed. Check before creating an attempt.
        installed = subprocess.check_output(["code_saturne", "info", "--version"], text=True, timeout=60)
        if VERSION not in installed:
            raise RuntimeError(f"Unexpected solver: {installed}")
        if not (folder / "MESH/mesh_check.json").exists() and not os.access(SALOME, os.X_OK):
            raise RuntimeError(f"SALOME executable unavailable: {SALOME}")
        count = state.get("attempt_count", 0) + 1
        run_id = run_name(count)
        attempt = folder / "RESU" / run_id
        attempt.mkdir(parents=True, exist_ok=False)
        old_checkpoint = Path(state["checkpoint"]) if state.get("checkpoint") else None
        state = {key: state[key] for key in ('checkpoint', 'checkpoint_iteration',
                 'checkpoint_main_sha256', 'cumulative_observed_wall_seconds') if key in state}
        state.update(case_id=folder.name, slot=slot, job_id=job, run_id=run_id,
                     attempt_count=count, status="preparing", started_utc=utc())
        report = dict(state)
        process = None
        stop = folder / "SRC/Stop_calculation_next_iter.txt"

        def save(status=None):
            if status:
                state["status"] = status
            state["updated_utc"] = utc()
            report.update(state)
            atomic_json(attempt / "execution.json", report)
            update_summary(campaign, force=status is not None)

        save()
        try:
            config = json.loads((folder / "DATA/parameters.json").read_text())
            report["solver_version"] = installed.strip()
            report["inputs_sha256"] = {name: sha256(folder / name) for name in ("DATA/parameters.json", "DATA/setup.xml")}
            report["sources_sha256"] = {p.name: sha256(p) for p in sorted((folder / "SRC").iterdir()) if p.suffix in (".cpp", ".cxx", ".h")}
            if not (folder / "MESH/mesh_check.json").exists():
                save("meshing")
                mesh = folder / "MESH"
                if mesh.is_symlink():
                    raise RuntimeError("MESH must be a private case directory")
                if mesh.exists():
                    shutil.rmtree(mesh)
                env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
                run_logged([SALOME, "shell", "--", "python3", str(ROOT / "SCRIPTS/mesh_validation.py"),
                            str(folder / "DATA/parameters.json")], attempt / "mesh.log", folder, env, timeout=max(60, deadline-time.time()))
                save("checking_mesh")
                run_logged([SALOME, "shell", "--", "python3", str(ROOT / "SCRIPTS/check_validation_mesh.py"), str(folder)],
                           attempt / "mesh_check.log", folder, env, timeout=max(60, deadline-time.time()))
                check = json.loads((folder / "MESH/mesh_check.json").read_text())
                if check["parts"] != 7 + 5 * config["mesh"]["cabinet_count"]:
                    raise RuntimeError("Incomplete mesh")
                atomic_json(folder / "MESH/mesh_hashes.json", {str(p.relative_to(folder)): sha256(p) for p in sorted(mesh.rglob("*.med"))})
            if STOP_REQUESTED or deadline-time.time() < 300:
                save("ready_for_solver")
                return 10
            if old_checkpoint and sha256(old_checkpoint / "main.csc") != state["checkpoint_main_sha256"]:
                raise RuntimeError("Restart checkpoint hash changed")
            xml = folder / "DATA/setup.xml"
            previous = 0
            if old_checkpoint:
                xml = folder / "DATA/restart.xml"
                previous = attempt_xml(folder / "DATA/setup.xml", xml, old_checkpoint)
            report["restart_iteration"] = previous
            report["restart_from_run"] = old_checkpoint.parent.name if old_checkpoint else None
            report["maximum_iterations"] = common["solver"]["maximum_iterations"]
            report["attempt_xml_sha256"] = sha256(xml)
            stop.unlink(missing_ok=True)
            run = attempt
            env = dict(os.environ, TIPPI_PHASE_WALL_SECONDS=str(max(60, int(deadline-time.time()))),
                       TIPPI_PHASE="production", TIPPI_STOP_FILE=str(stop))
            # This fresh directory was created above with exist_ok=False, for
            # metadata/mesh logs. --force permits Saturne to stage into it;
            # it is never used to overwrite a previous execution.
            command = ["code_saturne", "run", "--case", str(folder), "--param", xml.name,
                       "--nprocs", os.environ["SLURM_NTASKS"], "--nt", "1", "--id", run_id, "--force"]
            report["command"] = command
            save("solving")
            last_check = 0.
            with (attempt / "launcher.log").open("w") as output:
                process = subprocess.Popen(command, cwd=folder, env=env, stdout=output, stderr=subprocess.STDOUT)
                while process.poll() is None:
                    time.sleep(10)
                    if STOP_REQUESTED or time.time() >= deadline or (control / "PAUSE").exists():
                        stop.write_text("Operational time limit or requested pause; checkpoint and continue later\n")
                        report["planned_stop"] = True
                    if time.time()-last_check >= 60:
                        last_check = time.time()
                        result = evaluate(run, config["Heatloads"], common["acceptance"]["window_iterations"],
                                          common["acceptance"]["profile_period_iterations"])
                        atomic_json(attempt / "convergence.json", result)
                        state["last_observed_iteration"] = result.get("last_iteration")
                        if result.get("accepted"):
                            stop.write_text("Both requested convergence criteria passed\n")
                            report["convergence_stop_requested"] = True
                        save()
            report["returncode"] = process.returncode
            log = (run / "run_solver.log").read_text(errors="replace") if (run / "run_solver.log").exists() else ""
            iterations = re.findall(r"TIME STEP NUMBER\s+(\d+)", log)
            last = int(iterations[-1]) if iterations else 0
            report["last_solver_iteration"] = last
            if process.returncode or "END OF CALCULATION" not in log or list(run.glob("error*")):
                raise RuntimeError("Solver did not finish normally; inspect launcher.log and run_solver.log")
            maximum = common["solver"]["maximum_iterations"]
            if last > maximum:
                raise RuntimeError(f"Solver exceeded cumulative iteration limit: {last} > {maximum}")
            if not stop.exists() and not (run / "pilot_budget_stop.txt").exists() and last != maximum:
                raise RuntimeError("Unplanned solver stop; convergence is not certified")
            checkpoint = run / "checkpoint"
            cp_iteration = checkpoint_iteration(checkpoint)
            if not previous < cp_iteration <= last:
                raise RuntimeError(f"Checkpoint iteration {cp_iteration} incompatible with {previous}..{last}")
            state.update(checkpoint=str(checkpoint), checkpoint_iteration=cp_iteration,
                         checkpoint_main_sha256=sha256(checkpoint / "main.csc"))
            final = evaluate(run, config["Heatloads"], common["acceptance"]["window_iterations"],
                             common["acceptance"]["profile_period_iterations"])
            atomic_json(attempt / "convergence.json", final)
            report["finished_utc"] = utc()
            report["allocated_wall_seconds_observed"] = time.time()-started
            state["cumulative_observed_wall_seconds"] = state.get("cumulative_observed_wall_seconds", 0.) + report["allocated_wall_seconds_observed"]
            if final.get("accepted"):
                save("accepted")
            elif last >= maximum:
                report["set_aside_reason"] = "iteration_limit_without_convergence"
                save("set_aside")
            else:
                save("restart_ready")
            try:
                retention = retain(folder, run, old_checkpoint)
                report["output_retention"] = {
                    "compressed_files": len(retention["compressed"]),
                    "removed_superseded_directories": retention["removed_superseded_directories"],
                    "report": str(run / "output_retention.json"),
                }
            except Exception as error:
                # A storage-maintenance error does not invalidate a saved CFD
                # result. Preserve every remaining file and record the issue.
                report["output_retention_error"] = repr(error)
            save()
        except BaseException as error:
            if process is not None and process.poll() is None:
                stop.write_text("Monitor error: preserve checkpoint before ending allocation\n")
                try:
                    process.wait(timeout=180)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=60)
            state["error"] = repr(error)
            report["traceback"] = traceback.format_exc()
            report["finished_utc"] = utc()
            save("technical_error")
            print(f"Case {folder.name} failed: {error!r}. Diagnostics retained in {attempt}; "
                  "no automatic retry of this case.", file=sys.stderr, flush=True)
            if not isinstance(error, Exception):
                raise
        return continue_slot(campaign, slot, slots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--slot", type=int, required=True)
    args = parser.parse_args()
    try:
        exit_code = main(args.campaign.resolve(), args.slot)
    finally:
        update_summary(args.campaign.resolve(), force=True)
    sys.exit(exit_code)
