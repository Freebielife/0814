"""Compact market catalogue built from each observatory's public snapshot."""
import base64
import concurrent.futures
import io
import json
import math
import time
import urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
DAY = 86400
REGISTRY = json.loads((ROOT / 'registry.json').read_text())
DOMAINS = json.loads((ROOT / 'domains.json').read_text())

def read(repo, path):
    url = f'https://raw.githubusercontent.com/Freebielife/{repo}/main/{path}'
    with urllib.request.urlopen(url, timeout=20) as response:
        return json.load(response)

def positive(value):
    try:
        number = float(value)
        return number if math.isfinite(number) and number > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None

def price(row, rates=(), at=None):
    # The template retains the legacy `ludoman` field even for other tokens.
    amount = next((positive(row.get(k)) for k in ('ludoman','kito','amount','tokenAmount') if positive(row.get(k))), None)
    if row.get('quote') == 'USDT':
        time_at = row.get('time') if at is None else at
        rates = [r for r in rates if len(r)==2 and r[0]<=time_at and time_at-r[0]<=DAY*2 and positive(r[1])]
        quote = positive(row.get('quoteAmount'))
        ton = quote / max(rates, key=lambda r:r[0])[1] if quote and rates else None
    else:
        ton = positive(row.get('ton'))
    return ton / amount if ton and amount else None

def apply_archive(row, entry):
    """Archive policy is catalog-owned and survives missing or stale sources."""
    archive = entry.get('archive')
    if not archive:
        return row
    row.update(archived=True, archive=archive, price=None, valuation=None, supply=None,
               change=None, changeAt=None, changeCached=False, series=[])
    return row

def market(snapshot, config):
    section = snapshot.get('trades') or {}
    end = positive(section.get('asOf'))
    if not end:
        return {}
    primary = config.get('primary_pool') or config.get('methodology',{}).get('primary_pool')
    history_rates = (snapshot.get('rates') or {}).get('rows',[])
    rows = [(r['time'], price(r, history_rates), str(r.get('lt','')), r.get('tx',''), r) for r in section.get('rows',[])
            if r.get('kind') in ('buy','sell') and isinstance(r.get('time'),(int,float)) and r['time']<=end
            and (not primary or r.get('pool')==primary) and price(r, history_rates)]
    if not rows:
        return {}
    rows.sort(key=lambda r:(r[0],len(r[2]),r[2],r[3]))
    last_time, last_price, *_, last_row = rows[-1]
    last_price = price(last_row, history_rates, end)
    if not last_price:
        return {}
    start=end-DAY
    base=next((r for r in reversed(rows) if r[0]<=start),None)
    complete=base is not None and section.get('since',end)<=start
    stale='trades' in snapshot.get('errors',[])
    no_trades=complete and last_time<=start
    baseline=price(base[4],history_rates,start) if complete else None
    change=(last_price/baseline-1)*100 if baseline else None
    # Last observed price, sampled hourly; no synthetic market movements.
    series=[]
    for hour in range(25):
        t=start+hour*3600
        v=next((price(r[4],history_rates,t) for r in reversed(rows) if r[0]<=t),None)
        series.append(v)
    supply=positive((snapshot.get('holders') or {}).get('totalSupply'))
    if 'holders' in snapshot.get('errors',[]):
        supply=None
    rates=[r for r in (snapshot.get('rates') or {}).get('rows',[]) if len(r)==2 and r[0]<=end and end-r[0]<=DAY*2 and positive(r[1])]
    rate=positive(max(rates,key=lambda r:r[0])[1]) if rates else None
    return {'price':last_price,'valuation':last_price*supply*rate if supply and rate else None,'supply':supply,
            'change':change,'series':series,'asOf':end,'lastTrade':last_time,'rate':rate,
            'primaryPool':primary,'partial':not complete,'noTrades24h':no_trades,
            'changeAt':end if complete else None,'changeCached':bool(stale and complete)}

def apply_market_policy(row, entry):
    if entry.get('market_policy') == 'circulating_supply_unverified':
        row['circulatingSupplyStatus'] = 'unverified'
        if row.get('valuation') is not None:
            row['fdvUsd'] = row['valuation']
        if row.get('supply') is not None:
            row['totalSupply'] = row['supply']
        # Older catalogue HTML calculates price*supply locally; withholding the
        # unverified circulation field also keeps that client from ranking GEM.
        row['supply'] = None
        row['valuation'] = None
    return row

def collect(entry):
    repo=entry['repo']; base={'repo':repo,'symbol':entry['label'],'name':entry['label'],'domain':DOMAINS.get(repo)}
    try:
        config=read(repo,entry.get('config_path','project.json'))
    except Exception:
        config={}
    config={**entry.get('config',{}),**config}
    base.update(symbol=config.get('symbol',entry['label'].split(' (')[0].upper()),name=config.get('name',entry['label']),master=config.get('master') or entry.get('master'))
    try:
        config_path=Path(entry.get('config_path','project.json'))
        snapshot=read(repo,entry.get('snapshot_path',str(config_path.parent/'data/snapshot.json')))
        if snapshot.get('schema')!=1 or (config.get('master') and snapshot.get('token') and snapshot['token']!=config['master']):
            raise ValueError('snapshot identity mismatch')
        config.setdefault('primary_pool',snapshot.get('methodology',{}).get('primary_pool'))
        base.update(market(snapshot,config))
        if 'trades' in snapshot.get('errors',[]):
            base['sourceMissing']=True
        if not base.get('master'):
            base['master']=snapshot.get('token')
        base['snapshotAt']=snapshot.get('updated')
    except Exception as error:
        base['missing']=True
        print(repo, type(error).__name__, flush=True)
    logo(base,entry.get('logo_path') or config.get('logo_file') or 'web/project-logo.webp')
    return apply_archive(base, entry)

def logo(base,file='web/project-logo.webp'):
    repo=base['repo']
    try:
        if '/' not in file:
            file='web/'+file
        with urllib.request.urlopen(f'https://raw.githubusercontent.com/Freebielife/{repo}/main/{file}',timeout=12) as response:
            raw=response.read(1024*1024)
        image=Image.open(io.BytesIO(raw)).convert('RGBA')
        image.thumbnail((56,56))
        out=io.BytesIO();image.save(out,format='WEBP',quality=78)
        base['logo']='data:image/webp;base64,'+base64.b64encode(out.getvalue()).decode('ascii')
    except Exception:
        pass
    return base

def fill_valuation(entries):
    # A contemporaneous shared TON/USD rate is usable for legacy KITO, which
    # does not collect its own rates. Keep the source explicit in the output.
    rate_rows=[r for r in entries if positive(r.get('rate')) and r.get('asOf')]
    for row in entries:
        if row.get('archived') or row.get('circulatingSupplyStatus') == 'unverified':
            continue
        if row.get('valuation') is not None or not row.get('supply') or not row.get('price') or not row.get('asOf'):
            continue
        candidates=[r for r in rate_rows if abs(r['asOf']-row['asOf'])<=1800]
        if candidates:
            src=min(candidates,key=lambda r:abs(r['asOf']-row['asOf']))
            row['valuation']=row['supply']*row['price']*src['rate']
            row['valuationRateSource']=src['repo']
    return entries

def retain_market(row, old):
    """Keep verified values on incomplete responses, without claiming fresh changes."""
    if row.get('archived'):
        if old and old.get('logo') and not row.get('logo'):
            row['logo']=old['logo']
        return row
    if not old or (old.get('master') and row.get('master') and old['master']!=row['master']):
        return row
    if row.get('missing') or not row.get('price') or (old.get('asOf') or 0)>(row.get('asOf') or 0):
        return {**old,'domain':row['domain'],'cached':True,'sourceMissing':True,
                'sourceSnapshotAt':row.get('snapshotAt'),'sourceAsOf':row.get('asOf')}
    for key in ('supply','valuation','rate','logo'):
        if row.get(key) is None and old.get(key) is not None:
            row[key]=old[key]
    if row.get('change') is None and old.get('change') is not None:
        row.update(change=old['change'],changeAt=old.get('changeAt') or old.get('asOf'),changeCached=True)
        if not any(v is not None for v in row.get('series',[])):
            row['series']=old.get('series',[])
    return row

if __name__=='__main__':
    old_path=ROOT/'catalog.json'
    previous={r['repo']:r for r in json.loads(old_path.read_text()).get('tokens',[])} if old_path.exists() else {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        entries=list(pool.map(collect,REGISTRY))
    for idx, row in enumerate(entries):
        old=previous.get(row['repo'])
        entries[idx]=apply_market_policy(retain_market(row,old),REGISTRY[idx])
    data={'generatedAt':int(time.time()),'tokens':fill_valuation(entries)}
    temp=ROOT/'catalog.tmp'
    temp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False))
    temp.replace(old_path)
    print(f"Collected {len(entries)} projects, {sum(bool(x.get('price')) for x in entries)} with prices, {sum(x.get('valuation') is not None for x in entries)} with total-supply valuation.")
