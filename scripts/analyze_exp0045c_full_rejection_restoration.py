#!/usr/bin/env python3
"""Full-catalogue event-only restoration feature/outcome association test."""
from __future__ import annotations
import argparse, io, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
try:
    from scripts.analyze_exp0045c_presignal_replenishment import process_groups, bh_adjust
except ModuleNotFoundError:
    from analyze_exp0045c_presignal_replenishment import process_groups, bh_adjust

def in_restoration_observation_window(ts_ms, event_sec):
    """Keep pre-signal depletion and the full five-second post-close refill window."""
    return (ts_ms >= (event_sec-30)*1000) & (ts_ms <= (event_sec+5)*1000)

def extract_features(shards, samples):
    all_eps=[]
    sample_ids=set(samples.sample_id)
    for shard in shards:
        with zipfile.ZipFile(shard) as z:
            members=[n for n in z.namelist() if n.endswith('/window_updates.csv.gz')]
            for member in members:
                df=pd.read_csv(io.BytesIO(z.read(member)),compression='gzip')
                if df.empty: continue
                df=df[df.sample_id.isin(sample_ids)]
                if df.empty: continue
                # Keep post-close updates: depletion starts are pre-signal, but restoration must be observed through +5s.
                df=df[in_restoration_observation_window(df.ts_ms, df.event_sec)].copy()
                if df.empty: continue
                dist=np.where(df.side.eq('ask'),(df.price-df.mid_before)/df.mid_before*10000,
                              (df.mid_before-df.price)/df.mid_before*10000)
                df['eligible_start']=(df.reduce_qty.gt(0)&df.old_qty.gt(0)&
                    (df.ts_ms >= (df.event_sec-30)*1000)&(df.ts_ms <= (df.event_sec-5)*1000)&
                    (dist>=-1e-6)&(dist<=1.0))
                df['price_key']=df.price.round(8)
                df=df.sort_values(['sample_id','side','price_key','ts_ms','event_seq'],kind='mergesort').reset_index(drop=True)
                changed=(df.sample_id.ne(df.sample_id.shift())|df.side.ne(df.side.shift())|
                         df.price_key.ne(df.price_key.shift())).to_numpy()
                starts=np.flatnonzero(changed); ends=np.r_[starts[1:],len(df)]
                sidecode=np.where(df.side.eq('ask'),1,0).astype(np.int64)
                idx,r1,r5,n1,n5,l1,l5,a1,a5=process_groups(
                    df.ts_ms.to_numpy(np.int64),df.old_qty.to_numpy(float),df.new_qty.to_numpy(float),
                    df.reduce_qty.to_numpy(float),df.add_qty.to_numpy(float),df.mid_after.to_numpy(float),
                    df.price.to_numpy(float),sidecode,df.eligible_start.to_numpy(bool),
                    starts.astype(np.int64),ends.astype(np.int64))
                if not idx: continue
                ep=df.iloc[idx][['sample_id','role','family','direction','event_sec','side','ts_ms']].copy()
                ep['restored_1s']=r1; ep['restored_5s']=r5
                ep['near_touch_restored_1s']=n1; ep['near_touch_restored_5s']=n5
                all_eps.append(ep)
    if not all_eps: raise RuntimeError('No eligible depletion episodes found')
    episodes=pd.concat(all_eps,ignore_index=True)
    sample_side=episodes.groupby(['sample_id','side']).agg(
        episodes=('ts_ms','size'),restore1=('restored_1s','mean'),restore5=('restored_5s','mean'),
        near1=('near_touch_restored_1s','mean'),near5=('near_touch_restored_5s','mean')).reset_index()
    event_samples=samples[samples.role.eq('event')].copy()
    event_samples['directional_side']=np.where(event_samples.family.eq('12bar_high_rejection'),'bid','ask')
    events=event_samples.merge(sample_side,left_on=['sample_id','directional_side'],
                               right_on=['sample_id','side'],how='left')
    events=events.rename(columns={'restore5':'directional_same_price_restore5',
                                  'near5':'directional_near_touch_restore5'})
    return episodes,events

def corr_cluster_test(frame, feature, outcome, permutations=20000, bootstraps=10000, seed=20261218):
    """Infer from equal-weight daily correlations, not pseudo-independent event rows.

    Rejection events are separated by at least five minutes, but their 30m-180m
    forward outcome windows can overlap. All within-date event dependence is
    therefore collapsed to one daily Spearman correlation. Inference resamples
    and sign-flips those daily correlations as the independent clusters.
    """
    d=frame[[feature,outcome,'utc_date']].dropna().copy()
    daily=[]
    n_valid=0
    for date, group in d.groupby('utc_date', sort=True):
        if len(group)<5 or group[feature].nunique()<2 or group[outcome].nunique()<2:
            continue
        rho=float(spearmanr(group[feature].to_numpy(float),
                            group[outcome].to_numpy(float)).statistic)
        if np.isfinite(rho):
            daily.append((date,rho,len(group)))
            n_valid += len(group)
    if len(daily)<5:
        return {'n':len(d),'n_daily_events':n_valid,'dates':len(daily),
                'rho':np.nan,'ci_low':np.nan,'ci_high':np.nan,'p_perm':np.nan}
    daily_rho=np.asarray([x[1] for x in daily],dtype=float)
    observed=float(daily_rho.mean())
    rng=np.random.default_rng(seed)
    boot=np.empty(bootstraps,dtype=float)
    for b in range(bootstraps):
        boot[b]=daily_rho[rng.integers(0,len(daily_rho),len(daily_rho))].mean()
    lo,hi=np.quantile(boot,[.025,.975])
    signs=rng.choice(np.array([-1.0,1.0]),size=(permutations,len(daily_rho)))
    null=(signs*daily_rho).mean(axis=1)
    p=(1+np.count_nonzero(np.abs(null)>=abs(observed)))/(permutations+1)
    return {'n':len(d),'n_daily_events':n_valid,'dates':len(daily_rho),
            'rho':observed,'ci_low':float(lo),'ci_high':float(hi),'p_perm':float(p)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--l2-shards',nargs='+',required=True)
    ap.add_argument('--samples',required=True)
    ap.add_argument('--opportunity-catalogue',required=True)
    ap.add_argument('--first-passage-zip',required=True)
    ap.add_argument('--out-dir',required=True)
    ap.add_argument('--permutations',type=int,default=20000)
    ap.add_argument('--bootstraps',type=int,default=10000)
    a=ap.parse_args(); out=Path(a.out_dir); out.mkdir(parents=True,exist_ok=True)
    samples=pd.read_csv(a.samples); samples=samples[samples.role.eq('event')].copy()
    episodes,features=extract_features(a.l2_shards,samples)
    features['utc_date']=pd.to_datetime(features.entry_sec,unit='s',utc=True).dt.strftime('%Y-%m-%d')
    catalogue=pd.read_csv(a.opportunity_catalogue)
    outcome_cols=['entry_sec','family']+[c for c in catalogue.columns if c.startswith(('mfe_','mae_'))]
    features=features.merge(catalogue[outcome_cols],on=['entry_sec','family'],how='left',validate='one_to_one')
    if len(features)!=len(samples) or features.sample_id.duplicated().any():
        raise RuntimeError('Event feature rows do not reconcile to frozen sample manifest')
    features.to_csv(out/'full_rejection_event_features.csv',index=False)
    with zipfile.ZipFile(a.first_passage_zip) as z:
        fp=pd.read_csv(io.BytesIO(z.read('first_passage_events.csv')))
    fp=fp[(fp.target_R.eq(2.0))&(fp.stop_R.eq(2.0))&
          fp.horizon.isin(['30m','60m','120m','180m'])]
    joined=features.merge(fp,left_on=['entry_sec','family'],right_on=['entry_sec','family'],
                          how='left',validate='one_to_many')
    joined.to_csv(out/'full_rejection_event_outcomes.csv',index=False)
    rows=[]; test_i=0
    for family in ('12bar_high_rejection','12bar_low_rejection'):
        event_cohort=features[features.family.eq(family)]
        cohort=joined[joined.family.eq(family)]
        for feature in ('directional_same_price_restore5','directional_near_touch_restore5'):
            for horizon in ('30m','60m','120m','180m'):
                for metric in (f'mfe_{horizon}_R',f'mae_{horizon}_R'):
                    test_i+=1
                    r=corr_cluster_test(event_cohort,feature,metric,a.permutations,a.bootstraps,20261218+test_i)
                    rows.append({'family':family,'feature':feature,'outcome':metric,**r})
            for horizon in ('30m','60m','120m','180m'):
                horizon_rows=cohort[cohort.horizon.eq(horizon)].copy()
                horizon_rows['resolved_binary']=horizon_rows.outcome.isin(
                    ['target_first','stop_first']).astype(int)
                test_i+=1
                r=corr_cluster_test(horizon_rows,feature,'resolved_binary',
                                    a.permutations,a.bootstraps,20261218+test_i)
                rows.append({'family':family,'feature':feature,
                             'outcome':f'resolved_{horizon}',**r})
                resolved=horizon_rows[horizon_rows.resolved_binary.eq(1)].copy()
                resolved['target_first_binary']=resolved.outcome.eq('target_first').astype(int)
                test_i+=1
                r=corr_cluster_test(resolved,feature,'target_first_binary',
                                    a.permutations,a.bootstraps,20261218+test_i)
                rows.append({'family':family,'feature':feature,
                             'outcome':f'target_first_among_resolved_{horizon}',**r})
    tests=pd.DataFrame(rows)
    p=tests.p_perm.to_numpy(float); p=np.where(np.isfinite(p),p,1.0)
    tests['BH_q_64']=bh_adjust(p)
    tests.to_csv(out/'full_rejection_restoration_associations.csv',index=False)
    print({'events':len(features),'episodes':len(episodes),
           'families':features.family.value_counts().to_dict(),'tests':len(tests),
           'events_with_30m_outcomes':int(features.mfe_30m_R.notna().sum())})
    print(tests.to_string(index=False))
if __name__=='__main__': main()
