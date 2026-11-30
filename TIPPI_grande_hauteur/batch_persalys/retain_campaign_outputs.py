"""Bound scratch usage after a verified, completed production segment.

Keep the current checkpoint and one previous checkpoint until acceptance.
Keep all scalar histories, profiles, logs and source snapshots. Compress only
closed histogram CSVs/profile logs; remove superseded 3-D output and temporary
mesh copies. Never prune a directory referenced by a retained checkpoint.
"""
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
from campaign_common import read_state


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def retain(folder, run, previous_checkpoint=None):
    folder, run = Path(folder).resolve(), Path(run).resolve()
    resu = folder / "RESU"
    state = read_state(folder)
    assert re.fullmatch(r"[av]\d{3,4}", folder.name)
    assert run.parent == resu and state["run_id"] == run.name
    assert state["status"] in ("restart_ready", "accepted", "set_aside")
    checkpoint = Path(state["checkpoint"]).resolve()
    assert checkpoint == run / "checkpoint"
    with (checkpoint / "main.csc").open("rb") as stream:
        assert digest(stream) == state["checkpoint_main_sha256"]
    kept = {checkpoint}
    if previous_checkpoint and state["status"] != "accepted":
        previous = Path(previous_checkpoint).resolve()
        assert previous.is_relative_to(resu)
        kept.add(previous)
    # Resolving files also protects dependencies reached through symlinks.
    protected = {p.resolve() for cp in kept for p in cp.rglob("*") if p.is_file()}
    report = {"current_run": run.name, "kept_checkpoints": sorted(map(str, kept)),
              "compressed": [], "removed_superseded_directories": [], "protected_dependencies": []}

    def record():
        temp = run / "output_retention.json.tmp"
        temp.write_text(json.dumps(report, indent=2) + "\n")
        temp.replace(run / "output_retention.json")

    record()
    for old in sorted(resu.iterdir()):
        if old.is_symlink() or not old.is_dir() or not re.fullmatch(r"resu|restart_[1-9]\d*", old.name):
            continue
        attempt = old / "execution.json"
        if old != run:
            if not attempt.exists():
                continue
            status = json.loads(attempt.read_text()).get("status")
            if status not in ("technical_error", "restart_ready", "accepted"):
                continue
            for name in ("checkpoint", "postprocessing", "mesh_input", "partition_output"):
                target = old / name
                if not target.is_dir() or target.is_symlink() or target in kept:
                    continue
                if any(p.is_relative_to(target) for p in protected):
                    report["protected_dependencies"].append(str(target))
                    continue
                shutil.rmtree(target)
                report["removed_superseded_directories"].append(str(target))
                record()
        paths = [*old.glob("profiles/*/histograms/*.csv"), *old.glob("profiles/*/profile.log")]
        for path in paths:
            if path.is_symlink() or not path.is_file():
                continue
            with path.open("rb") as stream:
                original_digest = digest(stream)
            archive = path.with_suffix(path.suffix + ".gz")
            temp = archive.with_suffix(archive.suffix + ".tmp")
            with path.open("rb") as src, gzip.open(temp, "wb", compresslevel=1) as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            with gzip.open(temp, "rb") as stream:
                assert digest(stream) == original_digest, f"Compression verification failed: {path}"
            temp.replace(archive)
            report["compressed"].append({"path": str(path), "sha256_uncompressed": original_digest})
            record()
            path.unlink()
    record()
    return report
