"""Generate production TIPPI meshes inside a SALOME shell."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from MeshGeneration import RoomMesh

config_path = Path(sys.argv[1]).resolve()
config = json.loads(config_path.read_text())
case_dir = config_path.parent.parent if config_path.parent.name == "DATA" else config_path.parent
mesh = RoomMesh(str(case_dir / "MESH"), **config["mesh"])
mesh.computeMesh()
if not mesh.meshes_list or not all(Path(p).is_file() for p in mesh.meshes_list):
    raise RuntimeError("Missing exported meshes")
print("Generated", len(mesh.meshes_list), "mesh files; room cells:", mesh.n_cells)
