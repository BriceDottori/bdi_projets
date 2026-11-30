"""Adaptateur SALOME : appeler le main_mesh existant dans un processus neuf."""
import importlib.util
import json
from pathlib import Path
import sys


if __name__ == "__main__":
    request = json.loads(Path(sys.argv[1]).read_text())
    root = Path(request["project_root"])
    sys.path.insert(0, str(root / "lib"))
    spec = importlib.util.spec_from_file_location("maillage_tippi", request["mesh_script"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    meshes, count = module.main_mesh(request["mesh_directory"], **request["mesh_inputs"])
    Path(request["mesh_report"]).write_text(json.dumps(
        {"meshes": meshes, "cell_count_before_saturne": count}, indent=2) + "\n")
