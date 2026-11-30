"""Submit the prepared fixed plan once; Slurm manages account resource limits."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from campaign_common import ROOT, atomic_json, control_dir, read_plan, settings, utc


def validate(campaign):
    common=settings()
    rows=read_plan(campaign)
    expected=['a%04d'%i for i in range(1,common['case_count']+1)]
    assert len(rows)==1024 and all(r['split']=='campaign' for r in rows), '1024 production cases without a validation split required'
    assert [r['case_id'] for r in rows]==expected, 'Fixed campaign design required'
    for row in rows:
        case=campaign/row['case_id']
        assert {p.name for p in case.iterdir()}=={'DATA','SRC','RESU','MESH'}, case
        tree=ET.parse(case/'DATA/setup.xml')
        assert tree.findtext('.//time_passing')=='2'
        assert float(tree.findtext('.//max_courant_num'))==common['solver']['courant_target']
        numerics = common['solver']
        for tag, expected in {'time_step_ref': numerics['reference_dt'],
                              'max_fourier_num': numerics['fourier_target'],
                              'time_step_min_factor': numerics['minimum_dt_factor'],
                              'time_step_max_factor': numerics['maximum_dt']/numerics['reference_dt'],
                              'time_step_var': numerics['time_step_maximal_variation'],
                              'iterations': numerics['maximum_iterations']}.items():
            assert float(tree.findtext('.//time_parameters/'+tag)) == expected, (case, tag)
        assert tree.find('.//thermal_time_step').get('status') == 'off'
        assert tree.find('.//velocity_pressure_algo').get('choice') == 'simplec'
        assert float(tree.findtext('.//thermal_scalar/variable/time_step_factor')) == numerics['thermal_time_step_factor']
        assert float(tree.findtext('.//thermal_scalar/variable/solver_precision')) == numerics['thermal_solver_precision']
        for zone, properties in numerics['solid_numerical_properties'].items():
            for prop in ('density','specific_heat'):
                formula=tree.findtext(f".//fluid_properties/property[@name='{prop}']/zone[@zone_id='{zone}']/formula")
                assert formula == f"{prop} = {properties[prop]};", (case, zone, prop)
        assert all(p.exists() for p in (case/'SRC').iterdir()), case
        for source in ('cs_user_source_terms.cpp', 'tippi_radiation_linearization.h'):
            assert (case/'SRC'/source).resolve() == (ROOT/common['source_bundle']/'SRC'/source).resolve(), (case, source)
    manifest=control_dir(campaign)/'SHA256SUMS.inputs'
    for line in manifest.read_text().splitlines():
        digest,name=line.split('  ',1)
        assert hashlib.sha256((campaign/name).read_bytes()).hexdigest()==digest, name
    return common


def submit(campaign, initial_slots=None):
    common=validate(campaign)
    control=control_dir(campaign)
    with (control/'submit.lock').open('a') as lock:
        import fcntl
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (control/'submissions.json').exists():
            raise RuntimeError('Submission already recorded; inspect existing jobs before any new submission')
        slots=common['resources']['maximum_concurrent_cases']
        if initial_slots is not None and (not initial_slots or not all(0<=s<slots for s in initial_slots)):
            raise ValueError('Initial slots must belong to the campaign array')
        command=['sbatch','--parsable','--hold',f'--array=0-{slots-1}%{slots}',
                 '--chdir='+str(campaign),'--output='+str(control/'tippi_%A_%a.out'),
                 '--error='+str(control/'tippi_%A_%a.err'),str(ROOT/'SCRIPTS/selena_campaign.sbatch'),str(campaign)]
        job=subprocess.check_output(command,text=True).strip().split(';')[0]
        if not job.isdigit():
            raise RuntimeError('Unexpected sbatch response: '+job)
        record=dict(submitted_utc=utc(),active_array_ids=[job],slots=slots,nodes_per_case=2,
                    plan_sha256=hashlib.sha256((campaign/'plan_experience.csv').read_bytes()).hexdigest(),
                    command=command,status='submitted_held')
        atomic_json(control/'submissions.json',record)
        # Even held/pending slots identify their first assigned case.
        design=read_plan(campaign)
        for slot in range(slots):
            subprocess.run(['scontrol','update',f'JobId={job}_{slot}',
                            f"JobName={design[slot]['case_id']}_tippi"],check=True,timeout=20)
        if initial_slots is None:
            subprocess.run(['scontrol','release',job],check=True)
            record['status']='released'
            record['released_slots']=list(range(slots))
        else:
            for slot in initial_slots:
                subprocess.run(['scontrol','release',f'{job}_{slot}'],check=True)
            record['status']='partially_released'
            record['released_slots']=initial_slots
        atomic_json(control/'submissions.json',record)
        print('Submitted array',job,':',slots,'slots x 2 nodes;',common['case_count'],'fixed cases',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign',type=Path)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--initial-slots',type=int,nargs='+',help='Release only these slots for startup verification')
    args=parser.parse_args()
    if args.check_only:
        validate(args.campaign.resolve()); print('1024 inputs and sources checked')
    else: submit(args.campaign.resolve(),args.initial_slots)
