"""Paths and small I/O helpers for the four-directory TIPPI cases."""
import csv
import datetime
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def power_distribution(count, concentration):
    """Allocate cabinet power using the geometry of the production campaign."""
    library = str(ROOT / "lib_py")
    if library not in sys.path:
        sys.path.insert(0, library)
    from tippi_parameters import cabinet_rows

    boxes = [(row["x"] + i * 1.12, row["y"])
             for row in cabinet_rows(count) for i in range(row["count"])]
    dominant = min(range(count), key=lambda i: (
        round((boxes[i][0] + .51 - 5)**2 + (boxes[i][1] + .51 - 5)**2, 9), i))
    fraction = 1 / count + concentration * (.6 - 1 / count)
    return {"dominant_cabinet_id": dominant + 1,
            "dominant_box_xy": [boxes[dominant][0], boxes[dominant][0] + 1.02,
                                boxes[dominant][1], boxes[dominant][1] + 1.02],
            "fractions": [fraction if i == dominant else (1 - fraction) / (count - 1)
                          for i in range(count)]}


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def settings():
    return json.loads((ROOT / 'SCRIPTS/campaign_settings.json').read_text())


def control_dir(campaign):
    # Scheduler bookkeeping belongs to the launcher, outside the case data.
    return Path(campaign).resolve().parents[1] / 'SCRIPTS/runtime' / Path(campaign).name


def read_plan(campaign):
    with (Path(campaign) / 'plan_experience.csv').open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=';'))


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else {}


def atomic_json(path, value):
    temp = path.with_name(path.name + f'.{os.getpid()}.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temp.replace(path)


def run_name(attempt):
    if attempt < 1:
        raise ValueError('Attempt numbers start at 1')
    return 'resu' if attempt == 1 else f'restart_{attempt - 1}'


def read_state(case):
    reports = [p for p in (case / 'RESU').glob('*/execution.json')
               if re.fullmatch(r'resu|restart_[1-9]\d*', p.parent.name)]
    if not reports:
        return {}
    latest = max(reports, key=lambda p: 0 if p.parent.name == 'resu'
                 else int(p.parent.name.split('_')[1]))
    return read_json(latest)
