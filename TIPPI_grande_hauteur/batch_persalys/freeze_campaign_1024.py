"""Freeze one 1024-case production design, with no held-out validation set."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import sys

from campaign_common import ROOT, control_dir, settings, power_distribution
sys.path.insert(0, str(ROOT / 'lib_py'))
from tippi_parameters import cabinet_base_height


def design(common):
    size = common['case_count']
    rng = random.Random(common['seeds']['campaign'])
    factors = common['factors']
    columns = []
    for factor in factors:
        strata = list(range(size))
        rng.shuffle(strata)
        columns.append([(s+rng.random())/size for s in strata])
    rows, latent = [], []
    for index, point in enumerate(zip(*columns), 1):
        row = {'case_id': f'a{index:04d}', 'split': 'campaign'}
        for factor, u in zip(factors, point):
            name = factor['name']
            if name == 'cabinet_count':
                row[name] = 4 + int(7*(int(u*size)+.5)/size)
            elif name == 'eta_cabinet_elevation':
                mass = factor['ground_probability']
                row[name] = 0. if u < mass else (u-mass)/(1-mass)
            else:
                row[name] = factor['min'] + u*(factor['max']-factor['min'])
        h, n, area = (row[k] for k in ('room_height_m', 'air_changes_per_hour', 'inlet_area_m2'))
        flow = n*100*h/3600
        base = cabinet_base_height(h, row['cabinet_height_m'], row['eta_cabinet_elevation'])
        row.update(flowrate_m3_s=flow, supply_normal_speed_m_s=flow/area,
                   supply_speed_m_s=flow/(area*math.cos(math.radians(row['jet_angle_deg']))),
                   outlet_area_m2=2., outlet_normal_speed_m_s=flow/2,
                   supply_base_z_m=.05+row['eta_supply']*(h-1.1),
                   return_base_z_m=.05+row['eta_return']*(h-1.1),
                   cabinet_base_z_m=base,
                   cabinet_top_z_m=base+row['cabinet_height_m']+.02,
                   wall_conductivity_W_m_K=2.3,
                   dominant_power_fraction=max(power_distribution(row['cabinet_count'], row['power_concentration'])['fractions']))
        rows.append(row)
        latent.append({'case_id': row['case_id'], **{f['name']: u for f, u in zip(factors, point)}})
    return rows, latent


def build(campaign):
    common = settings()
    assert common['case_count'] == 1024 and len(common['factors']) == 15
    rows, latent = design(common)
    campaign.mkdir(parents=True, exist_ok=False)
    control = control_dir(campaign)
    control.mkdir(parents=True, exist_ok=False)
    for path, records in ((campaign/'plan_experience.csv', rows),
                          (control/'lhs_unit_coordinates.csv', latent)):
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), delimiter=';')
            writer.writeheader()
            writer.writerows(records)
    (control/'campaign.json').write_text(json.dumps(common, indent=2, ensure_ascii=False)+'\n')
    (control/'design_manifest.json').write_text(json.dumps({
        'cases': len(rows), 'factors': 15, 'validation_cases': 0,
        'floor_cases': sum(r['cabinet_base_z_m']==0 for r in rows),
        'elevated_cases': sum(r['cabinet_base_z_m']>0 for r in rows),
        'maximum_base_height_m': max(r['cabinet_base_z_m'] for r in rows),
        'minimum_ceiling_clearance_m': min(r['room_height_m']-r['cabinet_top_z_m'] for r in rows),
        'plan_sha256': hashlib.sha256((campaign/'plan_experience.csv').read_bytes()).hexdigest(),
    }, indent=2)+'\n')
    print('Frozen 1024 production cases, 15 factors, no validation set:', campaign)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign', type=Path)
    build(parser.parse_args().campaign.resolve())
