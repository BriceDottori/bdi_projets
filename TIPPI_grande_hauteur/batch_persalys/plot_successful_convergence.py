"""Offline figures for successful production cases, checked against certificates."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo
from datetime import datetime

os.environ.setdefault('MPLCONFIGDIR', '/tmp/tippi_convergence_matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd

from check_campaign import WALLS, history_segments

BLUE, ORANGE, GREEN, RED, PURPLE = '#126eaa', '#c87513', '#18835b', '#bc3036', '#7850a3'


def merged(segments, relative, key):
    frames = []
    for folder, ceiling in segments:
        path = folder / relative
        if not path.exists():
            raise FileNotFoundError(path)
        frame = pd.read_csv(path, skipinitialspace=True)
        frame.columns = frame.columns.str.strip()
        frame = frame.loc[frame[key] <= ceiling]
        if frame.isna().any().any():
            raise ValueError(f'Missing values: {path}')
        if not np.isfinite(frame.to_numpy(dtype=float)).all():
            raise ValueError(f'Nonfinite values: {path}')
        frames.append(frame)
    return pd.concat(frames, ignore_index=True).drop_duplicates(key, keep='last').sort_values(key).reset_index(drop=True)


def rolling(x, values, query=None, width=200, minimum=None):
    x, values = np.asarray(x), np.asarray(values)
    q = x if query is None else np.asarray(query)
    left = np.searchsorted(x, q-width, side='right')
    right = np.searchsorted(x, q, side='right')
    n = right-left
    if minimum is None:
        minimum = max(1, int(width / np.median(np.diff(x))) - 1)
    cumulative = np.r_[0., np.cumsum(values)]
    mean = (cumulative[right]-cumulative[left])/np.maximum(n, 1)
    mean[(n < minimum) | (q-x[0] < width-1)] = np.nan
    return mean


def profile_change(profiles, times):
    changes, limiter = [], []
    for name, frame in profiles.items():
        x = frame.time_step.to_numpy()
        values = frame[[f'l_{i}_mean' for i in range(30)]].to_numpy()
        cumsum = np.vstack((np.zeros(30), np.cumsum(values, axis=0)))
        a, b, c = [np.searchsorted(x, times-offset, side='right') for offset in (200, 100, 0)]
        first = (cumsum[b]-cumsum[a])/np.maximum(b-a, 1)[:, None]
        second = (cumsum[c]-cumsum[b])/np.maximum(c-b, 1)[:, None]
        delta = np.abs(second-first)
        valid = (c-a >= 19) & (b-a >= 9) & (c-b >= 9)
        delta[~valid] = np.nan
        changes.append(np.max(delta, axis=1))
        limiter.append((name, int(np.argmax(delta[-1]))))
    values = np.array(changes)
    index = int(np.argmax(values[:, -1]))
    return np.max(values, axis=0), limiter[index]


def decoration(axes, segments, end, last, zoom=False):
    for ax in np.ravel(axes):
        ax.axvspan(end-200, end, color=GREEN, alpha=.09, zorder=0)
        for _, checkpoint in segments[:-1]:
            ax.axvline(checkpoint, color='#667780', ls=':', lw=.8, alpha=.8)
        ax.set_xlabel('Itération cumulée (pseudo-temps)')
        ax.set_xlim(max(0, end-1000) if zoom else 0, last)
        ax.grid(alpha=.18)
        ax.spines[['top', 'right']].set_visible(False)


def criteria_figure(cid, config, cert, data, segments, drift_x, drift_y, last):
    end = cert['last_iteration']
    x = data.iteration.to_numpy()
    raw = 100*data.defect_W.to_numpy()/config['Heatloads']
    avg = rolling(x, raw, minimum=99)
    fig, axes = plt.subplots(2, 2, figsize=(13.4, 8.7))
    for index, ax in enumerate(axes[0]):
        ax.plot(x, raw, color=BLUE, lw=.55, alpha=.25, label='Instantané')
        ax.plot(x, avg, color=BLUE, lw=1.6, label='Moyenne glissante 200 pas')
        ax.axhspan(-1, 1, color=GREEN, alpha=.09)
        for limit in (-1, 1):
            ax.axhline(limit, color=RED, lw=1, ls='--', label='Seuil ±1 % sur la moyenne' if limit==1 else None)
        ax.axhline(0, color='#53616c', lw=.6)
        if index == 0:
            ax.set_yscale('symlog', linthresh=1)
            ax.set_title('Bilan énergétique — historique complet', loc='left')
        else:
            recent = x >= max(0, end-1000)
            low, high = min(-1.2, float(np.min(raw[recent]))), max(1.2, float(np.max(raw[recent])))
            ax.set_ylim(low-.06*(high-low), high+.06*(high-low))
            ax.set_title('Bilan énergétique — 1 000 derniers pas', loc='left')
        ax.set_ylabel('(P − flux sortants) / P [%]')
        ax.legend(fontsize=8, loc='best')
    for index, ax in enumerate(axes[1]):
        ax.plot(drift_x, drift_y, color=PURPLE, lw=1.5, label='Écart maximal sur 15 profils × 30 couches')
        ax.axhline(.3, color=RED, lw=1, ls='--', label='Seuil 0,3 K')
        ax.axhspan(0, .3, color=GREEN, alpha=.09)
        ax.set_ylabel('Écart entre les deux moyennes de 100 pas [K]')
        ax.set_title('Stabilité des profils — '+('historique complet' if index==0 else '1 000 derniers pas'), loc='left')
        if index==0:
            ax.set_yscale('symlog', linthresh=.3)
            ax.set_ylim(bottom=0)
        else:
            recent = drift_x >= max(0, end-1000)
            ax.set_ylim(0, max(.36, 1.08*float(np.nanmax(drift_y[recent]))))
        ax.scatter([end], [drift_y[-1]], color=GREEN, s=35, zorder=4)
        ax.legend(fontsize=8, loc='best')
    decoration(axes[:, 0], segments, end, last)
    decoration(axes[:, 1], segments, end, last, zoom=True)
    inputs=config['inputs']
    fig.suptitle(f'{cid} · SUCCESSFUL · critères de convergence', x=.07, ha='left', fontsize=16, weight='bold')
    fig.text(.07,.927, f"P = {config['Heatloads']/1000:.2f} kW   |   H local = {inputs['room_height_m']:.2f} m   |   "
             f"base armoires = {inputs['cabinet_base_z_m']:.2f} m   |   arrêt : {last:,} pas".replace(',', ' '), fontsize=10)
    fig.text(.07,.897, f"Fenêtre acceptée : ]{end-200}, {end}]   ·   "
             f"|défaut moyen| = {100*cert['max_global_defect_fraction']:.3f} % < 1 %   ·   "
             f"écart profils = {cert['max_profile_block_change_K']:.3f} K < 0,3 K", color=GREEN, weight='bold', fontsize=10)
    fig.text(.07,.025,'Bande verte verticale : fenêtre finale acceptée. Pointillés verticaux : reprises. '
             'Moyennes par itération, sans pondération en temps physique.',fontsize=8,color='#52616b')
    fig.subplots_adjust(left=.075,right=.98,bottom=.11,top=.83,hspace=.43,wspace=.22)
    return fig


def diagnostic_figure(cid, config, cert, data, history, profiles, unsteady, residuals, segments, last):
    fig, axes = plt.subplots(3, 2, figsize=(13.4, 10.2))
    ax=axes.ravel()
    def trace(axis, x, y, label, color, raw=True):
        x, y = np.asarray(x), np.asarray(y, dtype=float)
        if raw: axis.plot(x,y,color=color,alpha=.18,lw=.45)
        axis.plot(x,rolling(x,y),color=color,lw=1.3,label=label)
    for key,label,color in [('Qvent_upwind_estimate_W','Ventilation',BLUE),('Qext_W','Parois → extérieur',ORANGE),
                             ('Qrad_openings_W','Rayonnement ouvertures',PURPLE),('Qdiff_openings_W','Diffusion ouvertures',GREEN)]:
        trace(ax[0],data.iteration,data[key]/1000,label,color)
    ax[0].axhline(config['Heatloads']/1000,color='#202c35',ls='--',lw=1,label='Puissance injectée')
    ax[0].set(title='Flux sortants',ylabel='kW')
    for key,label,color in [('all','Total','#25313b'),('fluid','Fluide',BLUE),('solid','Solides',ORANGE)]:
        trace(ax[1],history.iteration,history['storage_discrete_'+key+'_W']/1000,label,color)
    ax[1].axhline(0,color='#697a88',lw=.6)
    ax[1].set(title='Stockage signé discret — diagnostic',ylabel='kW')
    for key,label,color in [('all','Total','#25313b'),('Room_air','Air local',BLUE),('Cabinet_air','Air armoires','#18a6a3'),
                            ('Emitters','Émetteurs',RED),('Enveloppe','Enveloppes',ORANGE),('Walls','Murs / plancher',PURPLE)]:
        trace(ax[2],unsteady.time_step,unsteady[key]/1000,label,color,raw=False)
    ax[2].set(title='Flux instationnaires exportés, par zone',ylabel='kW · moyenne 200 pas')
    air=profiles['Profile_moyen']
    for layer,label,color in [(0,'Couche basse',BLUE),(14,'Couche médiane',GREEN),(29,'Couche haute',RED)]:
        trace(ax[3],air.time_step,air[f'l_{layer}_mean'],label,color)
    ax[3].set(title="Température moyenne de l'air par couche",ylabel='°C')
    for key,label,color in [('velocity','Vitesse',BLUE),('pressure','Pression',ORANGE),('temperature','Température',RED),
                             ('k','k',GREEN),('omega','ω',PURPLE)]:
        y=residuals[key].to_numpy()
        ax[4].plot(residuals.iteration,np.where(y>0,y,np.nan),label=label,color=color,lw=.8,alpha=.8)
    ax[4].set_yscale('log')
    ax[4].set(title='Résidus du solveur — diagnostic',ylabel='Résidu exporté (échelle logarithmique)')
    for key,label,color in [('pseudo_storage_L1_W','Total','#25313b'),('pseudo_storage_L1_fluid_W','Fluide',BLUE),
                             ('pseudo_storage_L1_solid_W','Solides',ORANGE)]:
        trace(ax[5],history.iteration,history[key]/1000,label,color)
    ax[5].set(title='Somme des |stockages par cellule| — diagnostic',ylabel='kW')
    for axis in ax:
        axis.legend(fontsize=7.5,loc='best',ncol=2)
    decoration(axes,segments,cert['last_iteration'],last)
    fig.suptitle(f'{cid} · flux instationnaires, températures et résidus',x=.07,ha='left',fontsize=15,weight='bold')
    fig.text(.07,.935,'Traits clairs : valeurs instantanées. Traits foncés : moyennes glissantes de 200 itérations '
             '(sauf résidus).',fontsize=9)
    fig.text(.07,.025,'Les flux instationnaires / stockages utilisent le pseudo-temps et les propriétés numériques des solides.\n'
             'Ce ne sont pas des transitoires physiques ni des critères supplémentaires d’acceptation.',fontsize=8,color='#52616b')
    fig.subplots_adjust(left=.075,right=.98,bottom=.10,top=.89,hspace=.46,wspace=.22)
    return fig


def gallery(destination, snapshot, summaries):
    stamp=datetime.fromisoformat(snapshot['extracted_utc']).astimezone(ZoneInfo('Europe/Paris')).strftime('%d/%m/%Y à %H:%M')
    h=html.escape
    table=[]; sections=[]
    for i,s in enumerate(summaries):
        cid=s['case_id']; config=s['inputs']
        table.append(f'<tr><td><a href="#{cid}" onclick="showCase(\'{cid}\')">{cid}</a></td>'
                     f'<td>{s["last_iteration"]}</td><td>{s["energy_pct"]:.3f}</td><td>{s["profile_change_K"]:.3f}</td>'
                     f'<td>{config["power_W"]/1000:.1f}</td><td>{config["cabinet_base_z_m"]:.2f}</td></tr>')
        sections.append(f'<section id="{cid}" {"hidden" if i else ""}><h2>{cid}</h2>'
                        f'<p><a href="figures/{cid}.pdf">PDF du cas (2 pages)</a> · '
                        f'<a href="figures/{cid}_criteres.png">Critères PNG</a> · '
                        f'<a href="figures/{cid}_diagnostics.png">Diagnostics PNG</a></p>'
                        f'<img loading="lazy" src="figures/{cid}_criteres.png" alt="Critères de convergence {cid}">'
                        f'<img loading="lazy" src="figures/{cid}_diagnostics.png" alt="Flux et diagnostics {cid}"></section>')
    options=''.join(f'<option>{s["case_id"]}</option>' for s in summaries)
    doc='''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Convergence des cas successful · TIPPI 1024</title><style>
body{font:15px system-ui,sans-serif;max-width:1400px;margin:32px auto;padding:0 24px;color:#20303c;background:#fafcfd}
h1{font-size:30px}p{line-height:1.6}a{color:#096ca3}table{border-collapse:collapse;background:white;width:100%;max-width:900px}
td,th{border-bottom:1px solid #dfe6eb;padding:8px 15px;text-align:right}td:first-child,th:first-child{text-align:left}
th{background:#eaf1f6}img{display:block;width:100%;height:auto;background:white;margin:16px 0;border:1px solid #e1e7eb}
.nav{position:sticky;top:0;padding:12px;background:#eaf1f6;display:flex;gap:12px;align-items:center;z-index:2}
button,select{font:inherit;padding:7px 12px;border:1px solid #adc0cc;border-radius:4px;background:white;cursor:pointer}
.status{color:#18835b;font-weight:bold}.note{color:#52616b}section{scroll-margin-top:70px}
</style></head><body>'''
    doc+=f'<h1>Convergence des {len(summaries)} calculs successful</h1><p class="status">Campagne 1 024 cas · relevé du {stamp} (heure de Paris)</p>'
    doc+='''<p>Pour chaque calcul : deux planches, les historiques complets et un zoom final.
Les valeurs tracées à l'acceptation ont été recalculées et comparées aux certificats de convergence.</p>
<p><b>Critères :</b> |moyenne du défaut énergétique sur 200 pas| / puissance &lt; 1 % ;
écart entre les deux moyennes de 100 pas &lt; 0,3 K pour chacune des 30 couches des 15 profils.
Les valeurs instantanées peuvent osciller. Le stockage et les résidus restent des diagnostics.</p>
<p class="note">Reprises raccordées aux checkpoints, sans doublons ni portions abandonnées.
Bande verte : les 200 pas de la fenêtre acceptée. Les itérations sont du pseudo-temps local, pas une durée physique.
Relevé ponctuel en lecture seule sur Selena, sans rafraîchissement automatique.</p>
<p><a href="convergence_successful.pdf"><b>Toutes les figures en un PDF</b></a> ·
<a href="audit.json">Vérifications et valeurs finales</a></p>
<details><summary>Comparer les valeurs finales des calculs</summary><table><thead><tr><th>Cas</th><th>Pas à l'arrêt</th>
<th>Défaut moyen (%)<br>&lt; 1</th><th>Écart profils (K)<br>&lt; 0,3</th><th>Puissance (kW)</th><th>Base armoires (m)</th>
</tr></thead><tbody>'''+''.join(table)+'</tbody></table></details>'
    doc+='<p></p><div class="nav"><button onclick="move(-1)">← Précédent</button><select id="case" onchange="showCase(this.value)">'+options+'</select><button onclick="move(1)">Suivant →</button><button onclick="showAll()">Tous les cas</button></div>'
    doc+=''.join(sections)+'''<script>
const ids=Array.from(document.getElementById('case').options).map(o=>o.value);
function showCase(id){if(!ids.includes(id))return;document.getElementById('case').value=id;
document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==id);history.replaceState(null,'','#'+id)}
function move(n){let i=ids.indexOf(document.getElementById('case').value);showCase(ids[(i+n+ids.length)%ids.length])}
function showAll(){document.querySelectorAll('section').forEach(s=>s.hidden=false)}
if(location.hash)showCase(location.hash.slice(1));
</script></body></html>'''
    (destination/'index.html').write_text(doc,encoding='utf-8')


def render(destination):
    raw=destination/'donnees'
    snapshot=json.loads((raw/'snapshot.json').read_text())
    local_check=Path(__file__).with_name('check_campaign.py')
    assert hashlib.sha256(local_check.read_bytes()).digest()==hashlib.sha256((raw/'scripts/check_campaign.py').read_bytes()).digest(), 'Evaluator changed: review before plotting'
    figures=destination/'figures';figures.mkdir(exist_ok=True)
    plt.rcParams.update({'font.size':9,'axes.titlesize':10,'figure.facecolor':'white','savefig.facecolor':'white'})
    summaries=[]
    with PdfPages(destination/'convergence_successful.pdf') as complete:
        for row in snapshot['cases']:
            cid=row['case_id'];case=raw/cid;run=case/'RESU'/row['run']
            cert=json.loads((run/'convergence.json').read_text())
            assert cert['accepted'] and cert['checks']['global_energy_without_storage'] and cert['checks']['profile_drift'],cid
            assert cert['window_iterations']==200 and cert['consecutive_windows']==1,cid
            config=json.loads((case/'DATA/parameters.json').read_text())
            segments=history_segments(run)
            history=merged(segments,'pilot_history.csv','iteration')
            walls=merged(segments,'monitoring/walls_balances.csv','time_step')
            data=history.merge(walls,left_on='iteration',right_on='time_step',validate='one_to_one')
            data['Qext_W']=data[[name+'_ext_cv' for name in WALLS]].sum(axis=1)
            data['defect_W']=config['Heatloads']-data.Qvent_upwind_estimate_W-data.Qext_W-data.Qrad_openings_W-data.Qdiff_openings_W
            profiles={p.parent.name:merged(segments,p.relative_to(run),'time_step') for p in sorted((run/'profiles').glob('*/results_profile.csv'))}
            assert len(profiles)==15,(cid,len(profiles))
            end=cert['last_iteration']
            times=profiles['Profile_moyen'].time_step.to_numpy()
            times=times[(times>=200)&(times<=end)]
            # The acceptance endpoint may fall between profile output steps.
            times=np.unique(np.append(times,end))
            changes,limiter=profile_change(profiles,times)
            actual=abs(float(data.loc[(data.iteration>end-200)&(data.iteration<=end),'defect_W'].mean()))/config['Heatloads']
            assert abs(actual-cert['max_global_defect_fraction'])<1e-10,(cid,'energy')
            assert times[-1]==end and abs(changes[-1]-cert['max_profile_block_change_K'])<2e-8,(cid,'profiles')
            assert actual<.01 and changes[-1]<.3,cid
            unsteady=merged(segments,'monitoring/unsteady_fluxes.csv','time_step')
            residuals=merged(segments,'residuals.csv','iteration')
            last=int(history.iteration.iloc[-1])
            summary=dict(case_id=cid,last_iteration=last,acceptance_iteration=end,energy_pct=100*actual,
                         profile_change_K=float(changes[-1]),limiting_profile=limiter[0],limiting_layer=limiter[1],
                         certificate_reproduced=True,segments=[dict(run=p.name,ceiling=None if np.isinf(n) else n) for p,n in segments],inputs=config['inputs'])
            summaries.append(summary)
            with PdfPages(figures/(cid+'.pdf')) as individual:
                for label,fig in [('criteres',criteria_figure(cid,config,cert,data,segments,times,changes,last)),
                                  ('diagnostics',diagnostic_figure(cid,config,cert,data,history,profiles,unsteady,residuals,segments,last))]:
                    fig.savefig(figures/f'{cid}_{label}.png',dpi=145)
                    individual.savefig(fig);complete.savefig(fig)
                    plt.close(fig)
            print(f'{cid}: {last} pas, énergie {100*actual:.3f} %, profils {changes[-1]:.3f} K — vérifié',flush=True)
    audit=dict(extracted_utc=snapshot['extracted_utc'],campaign=snapshot['campaign'],successful=len(summaries),
               checks='Every final rolling energy and profile criterion agrees with its acceptance certificate',cases=summaries)
    (destination/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n')
    gallery(destination,snapshot,summaries)
    print(f'{len(summaries)} cas, {2*len(summaries)} planches, galerie : {destination/"index.html"}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    render(parser.parse_args().destination.resolve())
