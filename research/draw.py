"""Run from repo root with python -m research.draw. No writes to registered models."""
import csv
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
from epl_agent import models, data

OUT = Path(__file__).parent
C = json.loads((OUT/'design.json').read_text())
EPS = C['epsilon']


def fit(rows, source, year, cutoff):
    examples = []
    for row in rows:
        if year-C['window'] <= int(row['season'][:4]) < year:
            m = source.score(row['id'], cutoff)
            if m is not None:
                examples.append((row['probs']['a'][1], m['hg']==m['ag']))
    if len(examples) < C['minimum'] or len({y for _,y in examples})<2:
        return None
    d,y = np.asarray(examples).T
    d = d.clip(EPS,1-EPS)
    x = np.column_stack((np.ones_like(d), np.log(d/(1-d))))
    beta = np.array(C['prior'],float)
    for _ in range(40):
        p = 1/(1+np.exp(-(x@beta).clip(-35,35)))
        grad = x.T@(p-y)+C['ridge']*(beta-C['prior'])
        hess = (x.T*(p*(1-p)))@x+C['ridge']*np.eye(2)
        step = np.linalg.solve(hess, grad)
        beta -= step
        if np.linalg.norm(step)<1e-10:
            return beta.tolist()
    return None


def calibrate(probs, beta):
    h,d,a = probs
    if beta is None or min(d,1-d,h+a)<=EPS:
        return list(probs)
    q = float(1/(1+np.exp(-np.clip(beta[0]+beta[1]*np.log(d/(1-d)),-35,35))))
    return [h*(1-q)/(h+a),q,a*(1-q)/(h+a)]


def score_grid(grid, beta):
    g = np.asarray(grid,dtype=float)
    i,j = np.indices(g.shape)
    masks = (i>j,i==j,i<j)
    mass = [g[m].sum() for m in masks]
    result = g.copy()
    for k,(v,m) in enumerate(zip(calibrate(mass,beta),masks)):
        if mass[k]:
            result[m] *= v/mass[k]
    return result, [float((axis*result).sum()) for axis in (i,j)]


def paired(rows, diff):
    groups = {}
    for row,value in zip(rows,diff):
        week = date.fromisoformat(row['date']).isocalendar()[:2]
        block = groups.setdefault(row['season'],{}).setdefault(week,np.zeros(2))
        block += (value,1)
    rng = np.random.default_rng(C['seed'])
    samples = np.zeros((C['resamples'],2))
    for season in sorted(groups):
        blocks = np.array(list(groups[season].values()))
        samples += blocks[rng.integers(len(blocks), size=(len(samples),len(blocks)))].sum(axis=1)
    return np.quantile(samples[:,0]/samples[:,1],[.025,.975]).tolist()


def stats(rows):
    eligible = [r for r in rows if all(r['probs'].get(k) is not None for k in ('a','dc','elo','tree','candidate'))]
    y = np.array(['HDA'.index(r['actual']) for r in eligible])
    t = np.eye(3)[y]
    result = dict(n=len(y),missing=len(rows)-len(y), coverage=len(y)/len(rows))
    losses = {}
    for key in ('elo','dc','tree','a','candidate'):
        p = np.array([r['probs'][key] for r in eligible])
        assert np.allclose(p.sum(1),1) and p.min()>=0
        losses[key] = -np.log(p[np.arange(len(y)),y].clip(EPS,1))
        calibration = {}
        for col,label in enumerate('HDA'):
            bins = np.minimum((p[:,col]*C['bins']).astype(int),C['bins']-1)
            calibration[label] = [dict(bin=int(b),n=int((bins==b).sum()),forecast=float(p[bins==b,col].mean()),
                                      observed=float(t[bins==b,col].mean())) for b in np.unique(bins)]
        result[key] = dict(accuracy=float((p.argmax(1)==y).mean()), log_loss=float(losses[key].mean()),
                           brier=float(((p-t)**2).sum(1).mean()),calibration=calibration)
    diff = losses['a']-losses['candidate']
    result.update(gain=float(diff.mean()),ci=paired(eligible,diff))
    return result


def bars(file, title, labels, values, unit):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {100+len(labels)*34}">',
             '<rect width="100%" height="100%" fill="#f6faf8"/><g font-family="sans-serif" fill="#123e42">',
             f'<text x="24" y="36" font-size="20" font-weight="bold">{title}</text>',
             f'<text x="24" y="59" font-size="14">{unit}</text>']
    scale = 195/max(1e-10,max(map(abs,values)))
    for k,(label,x) in enumerate(zip(labels,values)):
        y = 86+k*34
        color = '#a44830' if x<0 else '#147765'
        parts += [f'<text x="24" y="{y}">{label}</text>',
                  f'<rect x="{420+min(0,x*scale)}" width="{abs(x)*scale}" y="{y-14}" height="16" fill="{color}"/>',
                  f'<text x="645" y="{y}">{x:+.5f}</text>']
    (OUT/(file+'.svg')).write_text(''.join(parts)+'</g></svg>\n')


def main():
    path = models.MODEL_DIR/'report.json'
    report = json.loads(path.read_bytes())
    rows = report['rows']
    source = models._Versions(data.load_matches())
    grouped = {}
    for row in rows:
        grouped.setdefault(row['season'],[]).append(row)
    results = {'input':hashlib.sha256(path.read_bytes()).hexdigest(),'artifacts':report['artifact_digest'],
               'fits':{},'seasons':{}}
    records = []
    for season,group in sorted(grouped.items()):
        cutoff = min(datetime.fromisoformat(r['cutoff']) for r in group)
        coef = fit(rows,source,int(season[:4]),cutoff)
        results['fits'][season] = dict(cutoff=cutoff.isoformat(),beta=coef)
        for r in group:
            a = r['probs']['a']
            b = r['probs']['candidate'] = calibrate(a,coef)
            y = 'HDA'.index(r['actual'])
            records.append([r['id'],r['cutoff'],r['actual'],*a,*b,np.log(max(EPS,b[y])/max(EPS,a[y]))])
        results['seasons'][season] = stats(group)
    for name in ('development','primary','partial','all'):
        lo,hi = C.get(name,(2002,2027))
        res = results[name] = stats([r for r in rows if lo<=int(r['season'][:4])<hi])
        print(name,res['n'],res['gain'],res['ci'],res['a']['brier'],res['candidate']['brier'])
    recent = results['primary']
    results['advance'] = recent['ci'][0]>0 and recent['candidate']['brier']<=recent['a']['brier'] and not recent['missing']
    with (OUT/'paired.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('id cutoff actual A_H A_D A_A C_H C_D C_A log_loss_gain'.split())
        writer.writerows(records)
    (OUT/'results.json').write_text(json.dumps(results,allow_nan=False,separators=(',',':'))+'\n')
    labels = list(results['seasons'])
    bars('seasons','Draw adjustment by season',labels,[results['seasons'][s]['gain'] for s in labels],
         'Log loss reduction vs A. First three seasons use A. Last season is partial.')
    bins = results['all']['a']['calibration']['D']
    bars('draw','Draw calibration of A, all seasons',[f"{b['bin']*10}–{b['bin']*10+10}%   n={b['n']}" for b in bins],
         [b['observed']-b['forecast'] for b in bins],'Observed minus forecast. A positive value indicates underprediction.')
    labels = ['elo','dc','tree','a','candidate']
    for metric in ('log_loss','brier'):
        bars(metric,'2018/19 to 2025/26 · '+metric.replace('_',' '), labels,
             [recent['a'][metric]-recent[k][metric] for k in labels],
             f"Difference from A on {recent['n']} fixtures. Positive is better.")


if __name__=='__main__':
    main()
