"""Inspect the exported MED volumes and wall layers (SALOME Python)."""
import json
import sys
from pathlib import Path

import MEDLoader as ml
import numpy as np

directory = Path(sys.argv[1]).resolve()
data = directory / "DATA" if (directory / "DATA/parameters.json").exists() else directory
config = json.loads((data / "parameters.json").read_text())
expected_layers = np.array(config["mesh"]["wall_layers"])
records = []
cabinet_boxes = []
for path in sorted((directory / "MESH").rglob("*.med")):
    med = ml.MEDFileUMesh.New(str(path))
    mesh = med.getMeshAtLevel(0)
    volume = mesh.getMeasureField(True).getArray().toNumPyArray().ravel()
    if not np.isfinite(volume).all() or np.min(volume) <= 0:
        raise ValueError(f"Invalid volume in {path}")
    record = {"mesh": str(path.relative_to(directory / "MESH")),
              "cells": mesh.getNumberOfCells(), "volume_m3": float(volume.sum()),
              "minimum_cell_volume_m3": float(volume.min())}
    if path.name.startswith("ElecCab_Enveloppe_mesh"):
        coords = mesh.getCoords().toNumPyArray()
        box = {"mesh": path.name, "minimum_m": coords.min(axis=0).tolist(),
               "maximum_m": coords.max(axis=0).tolist()}
        cabinet_boxes.append(box)
    if path.name.startswith("Wall_"):
        coordinates = mesh.getCoords().toNumPyArray()
        axis = int(np.argmin(np.ptp(coordinates, axis=0)))
        planes = np.unique(np.round(coordinates[:, axis], 9))
        thicknesses = np.diff(planes)
        if len(thicknesses) != len(expected_layers) or not np.allclose(thicknesses, expected_layers):
            raise ValueError(f"Unexpected wall layers {path}: {thicknesses}")
        record["normal_axis"] = axis
        record["layer_thicknesses_m"] = thicknesses.tolist()
    if path.name == "Room.med":
        for group in ["Room_Inlet_face", "Room_Outlet_face"]:
            face_mesh = med.getGroup(-1, group)
            area = float(face_mesh.getMeasureField(True).getArray().toNumPyArray().sum())
            expected_area = (config["mesh"]["inlet_W"] if group == "Room_Inlet_face"
                             else config["mesh"].get("outlet_W", 1.0))
            if not np.isclose(area, expected_area):
                raise ValueError(f"Unexpected opening area {group}: {area}")
            record[group + "_m2"] = area
    records.append(record)
report = {"parts": len(records), "total_cells_before_joining": sum(r["cells"] for r in records),
          "total_volume_m3": sum(r["volume_m3"] for r in records), "meshes": records}
expected_parts = 7 + 5 * config["mesh"].get("cabinet_count", 5)
assert len(records) == expected_parts, (len(records), expected_parts)
assert len(cabinet_boxes) == config["mesh"].get("cabinet_count", 5)
for i, a in enumerate(cabinet_boxes):
    for b in cabinet_boxes[i+1:]:
        overlap = np.minimum(a["maximum_m"], b["maximum_m"]) - np.maximum(a["minimum_m"], b["minimum_m"])
        assert not np.all(overlap > 1.e-8), (a, b)
report["cabinet_boxes"] = cabinet_boxes
base_z = config['mesh'].get('cabinet_base_z_m', 0.)
top_z = base_z+config['mesh']['cab_H']+.02
for box in cabinet_boxes:
    assert np.isclose(box['minimum_m'][2], base_z, atol=1.e-8), box
    assert np.isclose(box['maximum_m'][2], top_z, atol=1.e-8), box
    assert box['maximum_m'][2] <= config['mesh']['Room_H']-.1, box
if base_z > 0:
    assert base_z >= .2-1.e-8
    assert top_z <= config['mesh']['Room_H']-.2+1.e-8
report['cabinet_base_z_m'] = base_z
report['cabinet_top_z_m'] = top_z
report['ceiling_clearance_m'] = config['mesh']['Room_H']-top_z
report_path = directory / "MESH/mesh_check.json" if data.name == "DATA" else directory / "mesh_check.json"
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("MED checks passed:", report["parts"], "parts,", report["total_cells_before_joining"],
      "cells;", len(expected_layers), "graded layers on all six walls; opening areas checked")
