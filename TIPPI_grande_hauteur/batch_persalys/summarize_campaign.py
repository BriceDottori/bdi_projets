"""Update runs.csv, the single campaign report; never modify CFD state or inputs."""
import argparse
from collections import Counter
import csv
import datetime
import fcntl
import io
import os
from pathlib import Path
import re
import subprocess
import time

from campaign_common import control_dir, read_json, read_plan, read_state, utc

STATUSES = ('successful', 'not_converged', 'running', 'restart', 'stopped', 'failed', 'pending', 'unknown')
RUN_FIELDS = ('case_id', 'split', 'status', 'run', 'restarts', 'failed_attempts',
              'iteration', 'energy_defect_pct', 'profile_drift_K_per_window',
              'window_iterations', 'energy_ok', 'profiles_ok', 'Smax_K',
              'cumulative_wall_seconds', 'stop_reason', 'job_id', 'slurm_status',
              'phase', 'started_utc', 'finished_utc', 'updated_utc', 'error')
CONVERGENCE_FIELDS = ('case_id', 'run', 'status', 'restart_iteration', 'iteration',
                      'energy_defect_pct', 'profile_drift_K_per_window', 'window_iterations',
                      'profile_block_change_K', 'energy_ok',
                      'profiles_ok', 'job_id', 'started_utc', 'finished_utc',
                      'updated_utc', 'error')


def phase_status(raw):
    if raw == 'accepted':
        return 'successful'
    if raw == 'set_aside':
        return 'not_converged'
    if raw == 'technical_error':
        return 'failed'
    if raw in ('restart_ready', 'retry_ready', 'ready_for_solver'):
        return 'restart'
    if raw in ('preparing', 'meshing', 'checking_mesh', 'solving'):
        return 'running'
    return 'unknown' if raw else 'pending'


def certificate_valid(value):
    return (value.get('accepted') is True
            and value.get('checks', {}).get('global_energy_without_storage') is True
            and value.get('checks', {}).get('profile_drift') is True)


def tail(path):
    if not path.is_file():
        return ''
    with path.open('rb') as stream:
        stream.seek(max(0, path.stat().st_size - 65536))
        return stream.read().decode(errors='replace')


def error_message(state, run):
    message = state.get('error', '')
    errors = sorted(p for p in run.glob('error*') if p.is_file()) if run else []
    if errors:
        message = tail(errors[0]).split('Call stack:')[0] or message
    return ' '.join(message.split())[:1800]


def query_jobs():
    output = subprocess.check_output(['squeue', '-r', '-h', '-u', os.environ['USER'],
                                      '-o', '%i|%T|%D'], text=True, timeout=20)
    jobs = []
    for line in output.splitlines():
        job, status, nodes = line.split('|')
        jobs.append(dict(job_id=job, status=status, nodes=int(nodes)))
    return jobs


def summarize(campaign, jobs=None):
    campaign = Path(campaign).resolve()
    submissions = read_json(control_dir(campaign) / 'submissions.json')
    scheduler_error = ''
    if jobs is None:
        try:
            jobs = query_jobs()
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            jobs, scheduler_error = [], str(error)
    campaign_jobs = [j for j in jobs if j['job_id'].split('_')[0] in submissions.get('active_array_ids', [])]
    by_slot = {int(j['job_id'].rsplit('_', 1)[1]): j for j in campaign_jobs if '_' in j['job_id']}
    design = read_plan(campaign)
    now, cases, history, results = utc(), [], [], []
    paused = (control_dir(campaign) / 'PAUSE').exists()
    counts = Counter({status: 0 for status in STATUSES})
    for entry in design:
        folder = campaign / entry['case_id']
        row = dict.fromkeys(RUN_FIELDS, '')
        row.update(entry)
        row.update(case_id=folder.name, split=entry['split'], updated_utc=now,
                   restarts=0, failed_attempts=0)
        output = dict(entry, status='pending', run='', Smax_K='')
        try:
            state = read_state(folder)
            raw, run_id = state.get('status', ''), state.get('run_id', '')
            status = phase_status(raw)
            run = folder / 'RESU' / run_id if run_id else None
            error = error_message(state, run)
            attempts = [read_json(p) for p in (folder / 'RESU').glob('*/execution.json')]
            attempts.sort(key=lambda a: a.get('attempt_count', 0))
            current_cv = read_json(run / 'convergence.json') if run else {}
            for attempt in attempts:
                attempt_run = folder / 'RESU' / attempt['run_id']
                cv = read_json(attempt_run / 'convergence.json')
                attempt_status = phase_status(attempt.get('status'))
                if attempt_status == 'successful' and not certificate_valid(cv):
                    attempt_status = 'unknown'
                history.append(dict(
                    case_id=folder.name, run=attempt['run_id'], status=attempt_status,
                    restart_iteration=attempt.get('restart_iteration', ''),
                    iteration=attempt.get('last_solver_iteration', attempt.get('last_observed_iteration', '')),
                    energy_defect_pct=100 * cv['max_global_defect_fraction'] if 'max_global_defect_fraction' in cv else '',
                    profile_drift_K_per_window=cv.get('max_profile_drift_K_per_window', ''),
                    window_iterations=cv.get('window_iterations', ''),
                    profile_block_change_K=cv.get('max_profile_block_change_K', ''),
                    energy_ok=cv.get('checks', {}).get('global_energy_without_storage', ''),
                    profiles_ok=cv.get('checks', {}).get('profile_drift', ''),
                    job_id=attempt.get('job_id', ''), started_utc=attempt.get('started_utc', ''),
                    finished_utc=attempt.get('finished_utc', ''), updated_utc=attempt.get('updated_utc', ''),
                    error=error_message(attempt, attempt_run)))
            job = by_slot.get(state.get('slot')) if status in ('running', 'restart') else None
            phase = raw or 'not_started'
            if status == 'successful' and not certificate_valid(current_cv):
                status, error = 'unknown', 'Missing certificate for the two convergence criteria'
            elif error:
                status = 'failed'
            elif status == 'running' and job and job['status'] == 'PENDING':
                status = 'restart' if state.get('checkpoint') else 'pending'
                phase = 'waiting_in_slurm'
            elif status in ('running', 'restart') and not job and not scheduler_error and paused:
                status, phase = 'stopped', 'campaign_stopped'
            elif status == 'running' and not job and not scheduler_error:
                status, phase = 'unknown', 'job_missing_from_slurm'
            iterations = re.findall(r'TIME STEP NUMBER\s+(\d+)', tail(run / 'run_solver.log')) if run else []
            row.update(status=status, run=run_id, phase=phase,
                       restarts=sum((a.get('restart_iteration') or 0) > 0 for a in attempts),
                       failed_attempts=sum(a.get('status') == 'technical_error' for a in attempts),
                       iteration=int(iterations[-1]) if iterations else state.get('last_observed_iteration', ''),
                       job_id=state.get('job_id', ''),
                       slurm_status=job['status'] if job else ('unavailable' if scheduler_error else ''), error=error)
            cumulative = state.get('cumulative_observed_wall_seconds', 0.)
            if raw in ('preparing', 'meshing', 'checking_mesh', 'solving') and state.get('started_utc'):
                end = now if job and job['status'] == 'RUNNING' else state.get('updated_utc', state['started_utc'])
                cumulative += max(0., (datetime.datetime.fromisoformat(end)
                                       - datetime.datetime.fromisoformat(state['started_utc'])).total_seconds())
            row.update(
                energy_defect_pct=100 * current_cv['max_global_defect_fraction'] if 'max_global_defect_fraction' in current_cv else '',
                profile_drift_K_per_window=current_cv.get('max_profile_drift_K_per_window', ''),
                window_iterations=current_cv.get('window_iterations', ''),
                energy_ok=current_cv.get('checks', {}).get('global_energy_without_storage', ''),
                profiles_ok=current_cv.get('checks', {}).get('profile_drift', ''),
                Smax_K=current_cv.get('Smax_K', '') if status == 'successful' else '',
                cumulative_wall_seconds=cumulative if state else '',
                stop_reason=(state.get('set_aside_reason', 'iteration_limit_without_convergence')
                             if status == 'not_converged' else 'user_stop' if status == 'stopped'
                             else 'convergence' if status == 'successful'
                             else 'technical_error' if status == 'failed' else ''),
                started_utc=state.get('started_utc', ''), finished_utc=state.get('finished_utc', ''))
            output.update(status=status, run=run_id,
                          Smax_K=current_cv.get('Smax_K', '') if status == 'successful' else '')
        except (OSError, ValueError, KeyError, TypeError) as error:
            row.update(status='unknown', phase='unreadable_state', error=str(error))
            output['status'] = 'unknown'
        counts[row['status']] += 1
        cases.append(row)
        results.append(output)
    return dict(updated_utc=now, counts=dict(counts), cases=cases, history=history,
                results=results, campaign_jobs=campaign_jobs, scheduler_error=scheduler_error,
                active_nodes=None if scheduler_error else sum(j['nodes'] for j in jobs
                    if j['status'] in ('RUNNING', 'COMPLETING', 'CONFIGURING')))


def atomic_csv(path, rows, fields):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=';', extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)
    temporary = path.with_name(path.name + f'.{os.getpid()}.tmp')
    temporary.write_text(stream.getvalue(), encoding='utf-8-sig')
    temporary.replace(path)


def write_reports(campaign, result):
    fields = list(dict.fromkeys([*RUN_FIELDS, *(key for row in result['cases'] for key in row)]))
    atomic_csv(campaign / 'runs.csv', result['cases'], fields)
    # All current values are saved above; per-attempt history remains in RESU.
    for name in ('runs_convergence.csv', 'set_aside.csv', 'results.csv'):
        (campaign / name).unlink(missing_ok=True)


def refresh(campaign, force=False):
    campaign = Path(campaign).resolve()
    control = control_dir(campaign)
    control.mkdir(parents=True, exist_ok=True)
    with (control / 'summary.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        report = campaign / 'runs.csv'
        if not force and report.exists() and time.time() - report.stat().st_mtime < 30:
            return None
        result = summarize(campaign)
        write_reports(campaign, result)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign', type=Path)
    args = parser.parse_args()
    result = refresh(args.campaign, force=True)
    if result:
        print(result['updated_utc'], result['counts'], 'active nodes:', result['active_nodes'])
