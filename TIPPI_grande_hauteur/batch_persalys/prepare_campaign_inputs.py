"""Build DATA, SRC, RESU and MESH for each row of plan_experience.csv.

This generates input files only: meshes and CFD execution are separate. Every
case references the same versioned sources; no manual XML editing is needed.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from campaign_common import control_dir, read_plan, settings, power_distribution

ROOT = Path(__file__).resolve().parents[1]
SOURCE_BUNDLE = ROOT / "SOURCES/CS9"


def parameters_from_row(entry, common):
    row = {key: value if key in ('case_id', 'split') else
           int(value) if key == 'cabinet_count' else float(value)
           for key, value in entry.items()}
    return {
        'case_id': row['case_id'], 'split': row['split'], 'inputs': row,
        'mesh': {'HexMeshSizeAir': .1, 'Room_H': row['room_height_m'],
                 'inlet_H_percent': .4, 'outlet_H_percent': .85,
                 'inlet_eta': row['eta_supply'], 'outlet_eta': row['eta_return'],
                 'cab_H': row['cabinet_height_m'], 'inlet_W': row['inlet_area_m2'],
                 'outlet_W': 2., 'Wall_thickness': .3,
                 'wall_layers': common['geometry']['wall_layers_m'],
                 'cabinet_count': row['cabinet_count'], 'cabinet_layout': 'two_centered_rows',
                 'eta_cabinet_elevation': row['eta_cabinet_elevation'],
                 'cabinet_base_z_m': row['cabinet_base_z_m']},
        'Heatloads': row['power_W'], 'flowrate': row['flowrate_m3_s'],
        'Tadj': row['external_temperature_C'], 'Tsupply': row['supply_temperature_C'],
        'eps_emet': row['emitter_emissivity'], 'eps_env': row['cabinet_emissivity'],
        'air_changes_per_hour': row['air_changes_per_hour'], 'jet_angle_deg': row['jet_angle_deg'],
        'concentration': row['power_concentration'], 'wall_conductivity': 2.3,
        'cabinet_base_z': row['cabinet_base_z_m'], 'cabinet_count': row['cabinet_count'],
        'wall_density': 2300., 'wall_cp': 880.,
        'h_external': common['envelope']['h_external_W_m2_K'],
        'solid_initial_temperature': common['solver']['initial_temperature_C'],
        'power_distribution': power_distribution(row['cabinet_count'], row['power_concentration']),
    }


def prepare(campaign, remote_root):
    common = settings()
    numerics = common["solver"]
    template = SOURCE_BUNDLE / "steady_template_cs9.xml"
    created = []
    for entry in read_plan(campaign):
        config = parameters_from_row(entry, common)
        case_dir = campaign / config['case_id']
        if case_dir.exists():
            raise FileExistsError(case_dir)
        (case_dir / "DATA").mkdir(parents=True)
        (case_dir / "RESU").mkdir()
        (case_dir / "MESH").mkdir()
        parameters = case_dir / 'DATA/parameters.json'
        parameters.write_text(json.dumps(config, indent=2, ensure_ascii=False) + '\n')
        # A private SRC directory keeps the existing per-case stop marker local.
        # Only immutable source files are shared; linking the directory itself
        # would cause one case's stop marker to stop every concurrent case.
        sources = case_dir / "SRC"
        sources.mkdir()
        for source in sorted((SOURCE_BUNDLE / "SRC").iterdir()):
            if source.suffix in (".cpp", ".cxx", ".h", ".py"):
                link = sources / source.name
                link.symlink_to(os.path.relpath(source, sources))
                assert link.resolve() == source.resolve()
        tree = ET.parse(template)
        root = tree.getroot()
        root.set("case", config["case_id"])
        for variable in root.findall(".//notebook/var"):
            variable.set("value", str(config[variable.get("name")]))
        notebook = root.find('.//notebook')
        for name in ('cabinet_base_z', 'cabinet_count'):
            ET.SubElement(notebook, 'var', name=name, value=str(config[name]),
                          id=str(len(notebook)), editable='No', oturns='No',
                          description='Cabinet vertical placement verification')
        time = root.find(".//time_parameters")
        for tag, value in {"time_passing": 2, "iterations": numerics["maximum_iterations"],
                           "time_step_ref": numerics["reference_dt"],
                           "time_step_max_factor": numerics["maximum_dt"] / numerics["reference_dt"],
                           "time_step_min_factor": numerics["minimum_dt_factor"],
                           "time_step_var": numerics["time_step_maximal_variation"],
                           "max_courant_num": numerics["courant_target"],
                           "max_fourier_num": numerics["fourier_target"]}.items():
            time.find(tag).text = str(value)
        time.find("thermal_time_step").set("status", "on" if numerics["local_thermal_time_step"] else "off")
        root.find(".//velocity_pressure_algo").set("choice", numerics["velocity_pressure_algorithm"])
        restart = root.find(".//start_restart")
        for node in list(restart):
            if node.tag.startswith("restart") and node.tag != "restart_rescue":
                restart.remove(node)
        restart.find("restart_rescue").text = str(numerics["checkpoint_period_iterations"])
        root.find(".//time_averages").clear()
        thermal = root.find(".//thermal_scalar/variable[@name='temperature']")
        thermal.find("time_step_factor").text = str(numerics["thermal_time_step_factor"])
        thermal.find("solver_precision").text = str(numerics["thermal_solver_precision"])
        thermal.find("order_scheme").set("choice", numerics["thermal_scheme"])
        thermal.find("blending_factor").text = "0"
        thermal.find("slope_test").set("status", "off")
        thermal.find("formula").text = f"temperature = {numerics['initial_temperature_C']};"
        for zone, properties in numerics['solid_numerical_properties'].items():
            for prop in ('density', 'specific_heat'):
                root.find(f".//fluid_properties/property[@name='{prop}']/zone[@zone_id='{zone}']/formula").text = f"{prop} = {properties[prop]};"
        for zone in (4, 5):
            root.find(f".//fluid_properties/property[@name='thermal_conductivity']/zone[@zone_id='{zone}']/formula").text = "thermal_conductivity = 2.3;"
        for wall in root.findall(".//boundary_conditions/wall"):
            wall.find("scalar[@name='temperature']/dirichlet").text = str(config["Tadj"])
        inlet = root.find(".//inlet/velocity_pressure")
        inlet.set("direction", "formula")
        inlet.find("direction_formula").text = f"dir_x = 1;\ndir_y = 0;\ndir_z = {math.tan(math.radians(config['jet_angle_deg'])):.16g};"
        # Hydraulic diameter of a rectangle of height 1 m and width A_s.
        width = config["mesh"]["inlet_W"]
        root.find(".//inlet/turbulence/hydraulic_diameter").text = str(2 * width / (1 + width))
        count = config["mesh"]["cabinet_count"]
        distribution = config["power_distribution"]
        fractions = distribution["fractions"]
        dominant = distribution["dominant_cabinet_id"] - 1
        fraction = fractions[dominant]
        other = (1 - fraction) / (count - 1)
        x0, x1, y0, y1 = distribution["dominant_box_xy"]
        root.find(".//source_terms/thermal_formula").text = (
            f"S = Heatloads/volume * {count * other:.16g};\n"
            f"if (x > {x0:.12g} && x < {x1:.12g} && y > {y0:.12g} && y < {y1:.12g}) {{\n"
            f" S = Heatloads/volume * {count * fraction:.16g};\n}}\ndS = 0;")
        meshes = root.find(".//meshes_list")
        meshes.clear()
        for part in ("Emitter", "Enveloppe", "Inside", "Outside", "Plate_inside"):
            for index in range(count):
                ET.SubElement(meshes, "mesh", name=f"ElecCab_{part}_mesh{index}.med", path="ElecCab")
        for part in ("Room", "Wall_1", "Wall_2", "Wall_3", "Wall_4", "Wall_Ceiling", "Wall_Floor"):
            ET.SubElement(meshes, "mesh", name=part + ".med")
        ET.SubElement(meshes, "meshdir", name=remote_root.rstrip("/") + "/" + config["case_id"] + "/MESH")
        for frequency in root.findall('.//output/writer/frequency'):
            frequency.set('period', 'none')
            frequency.text = None
        output = case_dir / "DATA/setup.xml"
        ET.indent(tree, space="  ")
        tree.write(output, encoding="utf-8", xml_declaration=True)
        created.extend([parameters, output])
    control = control_dir(campaign)
    control.mkdir(parents=True, exist_ok=True)
    (control / "SHA256SUMS.inputs").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(campaign)}\n" for p in created))
    print(f"Prepared {len(created) // 2} cases; no mesh or solver jobs submitted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--remote-root", required=True)
    args = parser.parse_args()
    prepare(args.campaign.resolve(), args.remote_root)
