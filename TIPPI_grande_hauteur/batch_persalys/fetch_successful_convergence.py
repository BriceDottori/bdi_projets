"""Read-only Selena snapshot of successful cases; write scalar histories locally."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

REMOTE = r'''
import csv, datetime, gzip, hashlib, io, json, sys, tarfile
from pathlib import Path
root=Path('/scratch/users/f61280/TIPPI/tippi_locaux_grande_hauteur')
campaign=root/'CAMPAGNE/selena_cs9_20261005_1024_ach1_35'
runs=(campaign/'runs.csv').read_bytes()
rows=list(csv.DictReader(io.StringIO(runs.decode('utf-8-sig')),delimiter=';'))
selected=[r for r in rows if r['status']=='successful']
snapshot=dict(campaign=campaign.name,extracted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              remote_root=str(campaign),cases=selected,files={})
with gzip.GzipFile(fileobj=sys.stdout.buffer,mode='wb',compresslevel=1) as compressed, tarfile.open(fileobj=compressed,mode='w|') as archive:
    def add_bytes(name,data):
        info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o600
        archive.addfile(info,io.BytesIO(data))
        snapshot['files'][name]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    def add(path,name):
        add_bytes(name,path.read_bytes())
    add_bytes('runs.csv',runs)
    for name in ('check_campaign.py','campaign_settings.json'):
        add(root/'SCRIPTS'/name,'scripts/'+name)
    for row in selected:
        case=campaign/row['case_id']
        add(case/'DATA/parameters.json',row['case_id']+'/DATA/parameters.json')
        run=case/'RESU'/row['run'];seen=set()
        while True:
            assert run.name not in seen
            seen.add(run.name)
            state=json.loads((run/'execution.json').read_text())
            for relative in ('execution.json','convergence.json','pilot_history.csv','residuals.csv',
                             'monitoring/walls_balances.csv','monitoring/unsteady_fluxes.csv',
                             'monitoring/volumes_balances.csv'):
                path=run/relative
                if path.is_file(): add(path,str(path.relative_to(campaign)))
            for path in sorted((run/'profiles').glob('*/results_profile.csv')):
                if path.parent.name=='Profile_moyen' or path.parent.name.startswith('Wall_'):
                    add(path,str(path.relative_to(campaign)))
            previous=state.get('restart_from_run')
            if not previous: break
            assert Path(previous).name==previous and previous not in ('.','..')
            run=run.parent/previous
    add_bytes('snapshot.json',json.dumps(snapshot,indent=2,ensure_ascii=False).encode())
'''


def fetch(destination):
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / 'historiques.tar.gz'
    temporary = archive.with_suffix('.part')
    with temporary.open('wb') as stream:
        subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
                        'f61280@selena.hpc.edf.fr', 'python3 -B -'],
                       input=REMOTE.encode(), stdout=stream, check=True, timeout=600)
    temporary.replace(archive)
    raw = destination / 'donnees'
    raw.mkdir(exist_ok=True)
    with tarfile.open(archive) as bundle:
        for member in bundle.getmembers():
            path = Path(member.name)
            if not member.isfile() or path.is_absolute() or '..' in path.parts:
                raise ValueError('Unexpected archive member: '+member.name)
            target = raw / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(bundle.extractfile(member).read())
    snapshot = json.loads((raw / 'snapshot.json').read_text())
    for name, expected in snapshot['files'].items():
        data = (raw / name).read_bytes()
        assert len(data) == expected['bytes'], name
        assert hashlib.sha256(data).hexdigest() == expected['sha256'], name
    print(json.dumps(dict(successful=len(snapshot['cases']),extracted_utc=snapshot['extracted_utc'],
                          archive_MB=round(archive.stat().st_size/1e6,1),
                          files_verified=len(snapshot['files']),destination=str(destination)),indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    fetch(parser.parse_args().destination.resolve())
