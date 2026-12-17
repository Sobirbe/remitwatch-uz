"""Public provenance, reproducible snapshot manifest and persistent observation revisions.

Reference periods are not release dates. Historical provenance that was not recorded
remains unknown; the ledger records changes observed by RemitWatch, not invented vintages.
"""
from pathlib import Path
from datetime import datetime, timezone, date
from hashlib import sha256
import calendar
import csv
import html
import json
import os
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FX = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/'
REPO = 'https://github.com/Sobirbe/remitwatch-uz'
STATE = 'data/audit_state.json'
HEALTH = 'data/audit_health.json'

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def read(path, root=ROOT, default=None):
    p = root / path
    return json.loads(p.read_text()) if p.exists() else default

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n')

def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def country_source(research, key, year, cc):
    explicit=research.get('country_sources',{}).get(key,{}).get(year)
    if explicit:return explicit
    # The pre-existing country export's mapping; do not represent it as an observed release date.
    source='L' if key=='q1_pct' else ('C' if year=='2024' or cc=='RU' else 'K') if key=='half' else 'N' if year<'2019' else 'D' if cc=='RU' else 'J'
    if key=='annual' and cc=='GB' and year=='2023':source='S'
    if key.startswith('annual') and year<='2021' and cc!='EU':source='T' if year<='2019' else 'U' if year=='2020' else 'V'
    if key.startswith('half') and year<='2022':source='W'
    if key in ('annual_out','half_out') and year in research.get(key+'_partial',{}):source=research[key+'_partial'][year]
    return source

def observations(root=ROOT):
    cbu=read('cbu.json',root)
    research=read('research.json',root)
    sources=cbu['sources']|research['sources']
    rows={}
    def add(indicator, period, value, unit, source=None, *, url=None, release=None, status='unspecified', detail='', dimension='UZB', key=None, updated=None):
        k=key or '|'.join([indicator, str(period), dimension])
        if k in rows:raise ValueError('Duplicate audit observation: '+k)
        rows[k]=dict(indicator=indicator,period=period,dimension=dimension,value=value,unit=unit,source_id=source,
                     source_url=url or sources.get(source),release_date=release,status=status,
                     observation_updated_at=updated,detail=detail)
    for row in read('data/remittances_series.json', root):
        add('monthly_inflows',row['period'],row['usd_million'],'USD million',row['source'],
            release=row.get('release_date'),status=row.get('status','unspecified'))
    early=read('data/archive_2018.json',root, {})
    for row in early.get('months',[]):
        for direction in ('in','out'):
            add('archive_2018_'+direction,row['period'],row[direction+'flow'],'USD million',url=early['source_url'],detail='Table 2; separate archived coverage')
            add('archive_2018_uzs_'+direction,row['period'],row['uzs_'+direction],'source table UZS units',url=early['source_url'],detail='Table 2; UZS subset, not national USD total')
    for row in read('data/coverage.json',root):
        period,direction,src=row['period'],row['direction'],row['source']
        url=sources[src].split('#')[0]+'#page='+str(row['page'])
        add('official_period_'+direction,period,row['rounded_usd_million'],'USD million',src,url=url,status='rounded',detail='Reported rounded total; not the unrounded monthly sum')
        for field in ('transactions','unique_people','female_people'):
            add(field+'_'+direction,period,row[field],'count',src,url=url,status='unavailable' if row[field] is None else 'reported')
        if row['channel_value_pct'] is not None:
            for channel,value in zip(('P2P','MTO','SWIFT'),row['channel_value_pct']):
                add('channel_share',period,value,'percent',src,url=url,dimension=channel)
    spans={'annual':'FY','half':'H1','q1_pct':'Q1','annual_out':'FY','half_out':'H1'}
    for kind,span in spans.items():
        for yr,values in research.get(kind,{}).items():
            for country,value in values.items():
                src=country_source(research,kind,yr,country)
                add('corridor_'+('share' if kind=='q1_pct' else 'out' if kind.endswith('_out') else 'in'),
                    yr+'-'+span,value,'percent' if kind=='q1_pct' else 'USD million',src,dimension=country,
                    status='legacy_mapped',detail='Existing country-export source mapping; individual original release date unavailable')
    for direction in ('in','out'):
        for yr,value in research.get('historic_'+direction,{}).items():
            add('historic_total_'+direction,yr,value,'USD million',status='legacy_source_unconfirmed',detail='Legacy aggregate; source not individually recorded')
        h=research.get('h1Totals',{})
        for yr,value in h.get(direction,{}).items():
            add('historic_total_'+direction,yr+'-H1',value,'USD million',h.get('source'))
    for yr,values in research.get('annual_channels_million',{}).items():
        for channel,value in zip(('P2P','MTO','SWIFT'),values):
            add('annual_channel_volume',yr,value,'USD million',dimension=channel,status='legacy_source_unconfirmed',detail='Legacy channel table; source not individually recorded')
    for yr,values in research.get('russia_mto',{}).items():
        for direction,value in zip(('in','out'),values):
            add('russia_mto_'+direction,yr,value,'USD million',{'2008':'O','2009':'P'}.get(yr),dimension='RU',detail='Money transfer operators only')
    for filename,code in [('received.json','BX'),('paid.json','BM')]:
        wb=read(filename,root)
        if wb:
            for row in wb[1]:
                if row['value'] is not None:
                    id=code+'.TRF.PWKR.CD.DT'
                    add('wdi_'+code,row['date'],row['value'],'current USD',id,url='https://api.worldbank.org/v2/country/UZB/indicator/'+id+'?format=json',detail='World Bank personal remittances; different definition from CBU transfers. WDI lastupdated: '+str(wb[0].get('lastupdated','unknown')))
    # Latest rates and ticker: stable slots rather than deleting the previous period.
    for row in read('data/fx_rates_latest.json',root,[]):
        add('fx_latest',row['date'],row['rate_uzs'],'UZS per unit',url=FX,dimension=row['currency'],key='fx_latest|'+row['currency'])
    for row in read('data/macro_ticker.json',root,{}).get('indicators',[]):
        id=row['indicator_id']
        detail='Source update timestamp is not the publication date.'
        if row.get('period_basis'):detail+=' Reference period: '+row['period_basis']+'.'
        if row.get('derived'):
            detail+=' Derived from CBU monthly sums and '+str(row.get('gdp_url'))+'; source rows '+json.dumps(row.get('inflows_sources',[]),ensure_ascii=False)
        add('ticker_'+id,row.get('period'),row.get('value'),row['unit'],url=row.get('source_url'),release=row.get('release_date'),updated=row.get('updated_at'),status='derived' if row.get('derived') else 'unspecified',key='ticker|'+id,detail=detail)
    return dict(sorted(rows.items()))

def differences(previous, current, at, run=None):
    changes=[]
    for key in sorted(previous.keys()|current.keys()):
        old,new=previous.get(key),current.get(key)
        # Do not manufacture revisions from retrieval timestamps or WDI catalogue refreshes.
        semantic=lambda r: None if r is None else {k:v for k,v in r.items() if k!='observation_updated_at' and not (k=='detail' and r['indicator'].startswith('wdi_'))}
        if semantic(old)==semantic(new):continue
        kind='added' if old is None else 'removed' if new is None else 'new_period' if old['period']!=new['period'] else 'revised' if old['value']!=new['value'] else 'metadata_changed'
        changes.append(dict(observation_id=key,kind=kind,recorded_at=at,run=run,before=old,after=new))
    return changes

def capture(root=ROOT, at=None, run=None):
    at=at or now()
    current=observations(root)
    state=read(STATE,root)
    if not state:
        state=dict(schema_version=1,baseline_recorded_at=at,baseline_commit=os.getenv('AUDIT_BASE_COMMIT'),observations=current,events=[])
    else:
        state['events'].extend(differences(state['observations'],current,at,run))
        state['observations']=current
    # Compact deterministic ledger; every old/new record is preserved in events.
    (root/STATE).write_text(json.dumps(state,ensure_ascii=False,sort_keys=True,separators=(',', ':'),allow_nan=False)+'\n')
    print('Audit ledger:',len(current),'observations;',len(state['events']),'recorded changes')
    return state

def run_link():
    run=os.getenv('GITHUB_RUN_ID')
    return REPO+'/actions/runs/'+run if run else None

def record_health(root=ROOT, inbox=Path('audit-inbox'), jobs=None, at=None, run=None):
    jobs=jobs or {}
    at=at or now()
    health=read(HEALTH,root,{'schema_version':1,'checks':{}})
    specs={'monthly':('cbu-watch','cbu_watch.json'),'quarterly':('cbu-quarterly','quarterly.json'),
           'releases':('release-review','status.json'),'fx':('fx-audit','ticker_status.json')}
    for job,(artifact,name) in specs.items():
        result=jobs.get(job,'skipped')
        if result=='skipped':continue
        found=list((inbox/artifact).rglob(name))
        evidence=json.loads(found[0].read_text()) if len(found)==1 else None
        if job in ('monthly','quarterly') and evidence:
            status=evidence.get('status','unknown')
            # An accepted candidate is not a published value if the update job failed.
            if result!='success' and status not in ('source_unavailable','review_needed'):
                status='pipeline_failed'
            h=evidence.get('source_health',{})
            detail=dict(documents_retrieved=h.get('documents_retrieved',[]),discovery_ok=h.get('discovery_ok',[]),failures=h.get('failures',[]),pending_review=bool(evidence.get('review')))
        elif job=='releases' and evidence:
            detail=evidence
            mandatory=[v for k,v in evidence.items() if k!='cbuss']
            status='review_or_source_error' if any(v!='retrieved' for v in mandatory) else 'checked_with_warning' if evidence.get('cbuss')!='retrieved' else 'checked'
        elif job=='fx' and evidence:
            history=list((inbox/artifact).rglob('history_status.json'))
            historical=json.loads(history[0].read_text()) if len(history)==1 else {'history':'evidence_unavailable'}
            detail=evidence|historical
            status='checked' if result=='success' and detail and all(v=='checked' for v in detail.values()) else 'checked_with_warning' if result=='success' else 'pipeline_failed'
        else:
            status='evidence_unavailable' if result=='success' else 'pipeline_failed'
            detail={}
        prior=health['checks'].get(job,{})
        successful=status in ('checked','checked_no_new_release','updated')
        health['checks'][job]=dict(status=status,job_result=result,recorded_at=at,last_complete_check=at if successful else prior.get('last_complete_check'),run=run,detail=detail)
    write(root/HEALTH,health)
    return health

def end_date(period):
    if not period:return None
    if len(period)==4:return date(int(period),12,31)
    yr,span=period.split('-',1)
    if len(span)==5:return date.fromisoformat(period)
    m={'Q1':3,'H1':6,'9M':9,'FY':12}.get(span)
    if m is None:m=int(span)
    return date(int(yr),m,calendar.monthrange(int(yr),m)[1])

def coverage(rows, root=ROOT):
    groups=[]
    def group(label, predicate, expected, check, unit):
        items=[r for r in rows.values() if predicate(r) and r['value'] is not None and r['period']]
        periods=sorted(set(r['period'] for r in items),key=end_date)
        latest=periods[-1] if periods else None
        count=len(items)
        groups.append(dict(label=label,first_period=periods[0] if periods else None,latest_period=latest,end_date=end_date(latest).isoformat() if latest else None,observations=count,periods=len(periods),unit=unit,attention_after_days=expected,check=check,latest_release_dates=sorted(set(r['release_date'] for r in items if r['period']==latest and r['release_date']))))
    group('CBU monthly inflows',lambda r:r['indicator']=='monthly_inflows',60,'monthly','USD million')
    group('CBU reported outflows',lambda r:r['indicator']=='official_period_out',130,'quarterly','USD million')
    group('CBU reported inflows',lambda r:r['indicator']=='official_period_in',130,'quarterly','USD million')
    group('Country inflows (amounts)',lambda r:r['indicator']=='corridor_in',225,'quarterly','USD million')
    group('Country outflows (amounts)',lambda r:r['indicator']=='corridor_out',225,'quarterly','USD million')
    group('2018 monthly archive (in)',lambda r:r['indicator']=='archive_2018_in',None,'releases','USD million')
    group('2018 monthly archive (out)',lambda r:r['indicator']=='archive_2018_out',None,'releases','USD million')
    group('Historical national inflows',lambda r:r['indicator']=='historic_total_in',None,'quarterly','USD million')
    group('Historical national outflows',lambda r:r['indicator']=='historic_total_out',None,'quarterly','USD million')
    group('Reported Q1 corridor percentage shares',lambda r:r['indicator']=='corridor_share',130,'quarterly','percent')
    group('Annual channel volumes',lambda r:r['indicator']=='annual_channel_volume',550,'quarterly','USD million')
    group('Russia MTO-only archive',lambda r:r['indicator'].startswith('russia_mto_'),None,'releases','USD million')
    group('Transfer channel shares',lambda r:r['indicator']=='channel_share',225,'quarterly','percent')
    group('World Bank received',lambda r:r['indicator']=='wdi_BX',550,'releases','USD')
    group('World Bank paid',lambda r:r['indicator']=='wdi_BM',550,'releases','USD')
    for id in ('USD','RUB','EUR','policy','inflation','reserves','ratio'):
        group('Ticker: '+id,lambda r:r['indicator']=='ticker_'+id,7 if id in ('USD','RUB','EUR') else 100 if id=='policy' else 550 if id=='ratio' else 65,'fx','see observations')
    archives=[root/'data/rub_uzs_daily.csv',*sorted((root/'data/fx_history').glob('*.csv'))]
    for path in archives:
        if not path.exists():continue
        with path.open(newline='') as f: days=list(csv.DictReader(f))
        if not days:continue
        first,last=days[0]['date'],days[-1]['date']
        expected=(date.fromisoformat(last)-date.fromisoformat(first)).days+1
        code='RUB' if path.name.startswith('rub_') else path.stem
        groups.append(dict(label='FX archive: '+code,first_period=first,latest_period=last,end_date=last,observations=len(days),periods=len(days),missing_calendar_days=expected-len(days),unit='UZS per unit',attention_after_days=7,check='fx',latest_release_dates=[],input_file=str(path.relative_to(root)),source_url=FX,dated_api_template=FX+'all/{date}/'))
    return groups

def manifest(root=ROOT):
    # Exact version of repository inputs used by the build. Audit health changes do not
    # alter the data version; generated model inputs/outputs are included if present.
    files=[root/x for x in ('cbu.json','research.json','received.json','paid.json','fingerprints.json')]
    files+=sorted(p for p in (root/'data').rglob('*') if p.is_file() and not p.name.startswith('audit_'))
    hashes={str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    return dict(schema_version=1,version=digest(hashes),files=hashes,code_commit=os.getenv('BUILD_SHA') or None)

def more_sources(root=ROOT):
    cbu=read('cbu.json',root)
    research=read('research.json',root)
    fingerprints=read('fingerprints.json',root,{})
    return [dict(id=k,url=v,reviewed_document_sha256=fingerprints.get(k)) for k,v in sorted((cbu['sources']|research['sources']).items())]

def alerts(groups, health, today=None):
    today=today or datetime.now(timezone.utc).date()
    result=[]
    for item in groups:
        end=item['end_date']
        if item['attention_after_days'] is None:continue
        if not end:result.append(item['label']+': reference date unavailable')
        elif (today-date.fromisoformat(end)).days>item['attention_after_days']:
            result.append(item['label']+': observation older than monitoring threshold ('+str(item['attention_after_days'])+' days)')
    for job in ('monthly','quarterly','fx','releases'):
        check=health.get('checks',{}).get(job)
        if not check:
            result.append(job+': no real check recorded yet')
            continue
        if check['status'] not in ('checked','checked_no_new_release','updated'):
            result.append(job+': '+check['status'])
        if (today-date.fromisoformat(check['recorded_at'][:10])).days>(10 if job=='quarterly' else 3):
            result.append(job+': check overdue')
    return result

def publish(directory, root=ROOT):
    output=directory/'audit'
    output.mkdir(parents=True,exist_ok=True)
    rows=observations(root)
    state=read(STATE,root,{})
    health=read(HEALTH,root,{'schema_version':1,'checks':{}})
    man=manifest(root)
    groups=coverage(rows,root)
    # Existing documented revision predates ledger; no fabricated date.
    cbu=read('cbu.json',root)
    legacy=[dict(r,old_source_url=cbu['sources'].get(r.get('old_source')),new_source_url=cbu['sources'].get(r.get('new_source'))) for r in cbu.get('revisions',[])]
    revisions=dict(baseline_recorded_at=state.get('baseline_recorded_at'),baseline_commit=state.get('baseline_commit'),legacy_documented=legacy,
                   events=state.get('events',[]),uncaptured_changes=differences(state.get('observations',rows),rows,None))
    write(output/'manifest.json',man)
    # Archive exactly the bytes named by the manifest, including model files produced during build.
    with zipfile.ZipFile(output/'snapshot.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for filename,expected in sorted(man['files'].items()):
            raw=(root/filename).read_bytes()
            if sha256(raw).hexdigest()!=expected:raise ValueError('Input changed during build: '+filename)
            info=zipfile.ZipInfo(filename,date_time=(1980,1,1,0,0,0))
            archive.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        archive.write(output/'manifest.json','manifest.json')
    write(output/'sources.json',more_sources(root))
    write(output/'health.json',health)
    write(output/'revisions.json',revisions)
    write(output/'coverage.json',groups)
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import inventory
    inventory.write(output,root)
    with (output/'observations.csv').open('w',encoding='utf-8',newline='') as f:
        cols=['observation_id',*next(iter(rows.values())).keys()]
        w=csv.DictWriter(f,fieldnames=cols,lineterminator='\n')
        w.writeheader()
        w.writerows(dict(observation_id=k,**r) for k,r in rows.items())
    bundle=dict(manifest=man,coverage=groups,health=health,sources=more_sources(root),revisions=revisions)
    page=(root/'audit.html').read_text().replace('__AUDIT__',json.dumps(bundle,ensure_ascii=False).replace('<',r'\u003c'))
    (output/'index.html').write_text(page)
    return dict(version=man['version'],code_commit=man['code_commit'])

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='capture':
        capture(run=run_link())
    elif mode=='health':
        health=record_health(jobs={k:os.getenv('AUDIT_'+k.upper(),'skipped') for k in ('monthly','quarterly','releases','fx')},run=run_link())
        issues=alerts(coverage(observations()),health)
        write(Path('audit-alerts.json'),issues)
        print('\n'.join(issues) or 'No monitoring thresholds exceeded.')
    else:
        raise SystemExit('Use capture or health')
