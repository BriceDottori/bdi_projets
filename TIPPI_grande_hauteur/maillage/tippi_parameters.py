"""Shared geometric conventions for the revised TIPPI study (SI units)."""
import math

WALL_LAYERS_15 = (.003, .005, .008, .012, .018, .027, .040, .074,
                  .040, .027, .018, .012, .008, .005, .003)


def cabinet_base_height(room_height, cabinet_height, eta, casing=.01,
                        bottom_air_gap=.2, top_air_gap=.2):
    """Translate complete cabinets; eta=0 is floor, positive eta is elevated."""
    values = (room_height, cabinet_height, eta, casing, bottom_air_gap, top_air_gap)
    if not all(math.isfinite(v) for v in values) or not 0 <= eta <= 1:
        raise ValueError('Finite cabinet dimensions and eta in [0, 1] required')
    if min(room_height, cabinet_height, casing, bottom_air_gap, top_air_gap) <= 0:
        raise ValueError('Positive dimensions and air clearances required')
    maximum = room_height-cabinet_height-2*casing-top_air_gap
    if maximum < bottom_air_gap:
        raise ValueError('Cabinet does not fit with the requested air clearances')
    return 0. if eta == 0 else bottom_air_gap + eta*(maximum-bottom_air_gap)


def cabinet_rows(count, room_length=10.0, room_width=10.0, cabinet_size=1.02,
                 gap=0.1, aisle=2.0):
    """Two centered rows; count includes both rows and must be an integer 4..10."""
    if isinstance(count, bool) or int(count) != count or not 4 <= count <= 10:
        raise ValueError("cabinet_count must be an integer from 4 to 10")
    row_counts = [(int(count) + 1) // 2, int(count) // 2]
    y0 = (room_width - 2 * cabinet_size - aisle) / 2
    rows = []
    for row, number in enumerate(row_counts):
        length = number * cabinet_size + (number - 1) * gap
        x0 = (room_length - length) / 2
        if x0 <= .2 or y0 <= .2:
            raise ValueError("Cabinet rows and their air collars do not fit the room")
        rows.append({"count": number, "x": x0,
                     "y": y0 + row * (cabinet_size + aisle), "gap": gap})
    return rows


def wall_layers(mesh_parameters):
    thickness = mesh_parameters.get("Wall_thickness", .3)
    layers = mesh_parameters.get("wall_layers", list(WALL_LAYERS_15))
    if (not layers or not all(math.isfinite(v) and v > 0 for v in layers)
            or not math.isclose(sum(layers), thickness, rel_tol=0, abs_tol=1.e-10)):
        raise ValueError("Positive finite wall layers must sum to Wall_thickness")
    return list(layers)
