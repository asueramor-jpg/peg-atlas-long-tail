"""Peg Atlas: compare hourly USDT-per-USDC closes across Solana DEX pools."""
import argparse, datetime as dt, html, json, math, re, statistics, time
from pathlib import Path
USDC='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
USDT='Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB'
POOLS={'Raydium':'BZtgQEyS6eXUXicYPHecYQ7PybqodXQMvkjUbP4R8mUU','Orca':'4fuUiYxTQ6QCrdSq9ouBYcTM7bqSwYTSyLueGZLTy4T4','PancakeSwap':'4sC7TFsmHodm4sfFFBcKXKbL1K2V5pav52zAiokufnQy'}
COLORS=['#086D66','#7D519E','#B64C27']
BASE58=re.compile(r'[1-9A-HJ-NP-Za-km-z]{32,44}\Z')
SOURCE='CoinGecko public MCP, Pool OHLCV Chart by Pool Address'
def parse_pool(pool,end):
    base,quote=pool['base'],pool['quote']
    if {base,quote}!={USDC,USDT}:raise ValueError('Pool does not have both canonical mints')
    if not BASE58.fullmatch(pool['address']):raise ValueError('Invalid pool address')
    series={}
    for row in pool['rows']:
        t,p,v=row
        if type(t) is not int or t%3600 or not(end-48*3600<=t<end):continue
        p,v=float(p),float(v)
        if not (math.isfinite(p) and math.isfinite(v) and p>0 and v>0):continue
        if t in series:raise ValueError('Duplicate candle')
        ratio=p if base==USDC else 1/p
        bps=(ratio-1)*10000
        if math.isfinite(bps):series[t]=bps
    return series
def calc(snap):
    end=int(snap['fetched_at'])//3600*3600
    if len({p['address'] for p in snap['pools']})!=len(snap['pools']):raise ValueError('Duplicate pool')
    pools=[dict(name=p['name'],address=p['address'],series=parse_pool(p,end)) for p in snap['pools']]
    times=list(range(end-48*3600,end,3600))
    shared=[]
    for t in times:
        x=[p['series'][t] for p in pools if t in p['series']]
        if len(x)>1:shared.append((t,max(x)-min(x),statistics.median(x),len(x)))
    return pools,times,shared
def utc(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%d %b %H:%M UTC')
def render(snap):
    esc=lambda x:html.escape(str(x),quote=True)
    pools,times,shared=calc(snap)
    widest=max(shared,key=lambda r:r[1],default=None)
    both=len(shared)
    mm=max((abs(y) for p in pools for y in p['series'].values()),default=1)
    cap=max(1,math.ceil(mm))
    X=lambda i:64+i*(850-64)/47
    Y=lambda v:144-v*(107/cap)
    marks=[]; grid=[]
    for i in range(0,48,8):
        x=X(i);grid.append(f'<text x="{x:.1f}" y="282" text-anchor="middle">{dt.datetime.fromtimestamp(times[i],dt.timezone.utc):%d %b %H:%M}</text>')
    for v in [-cap,-cap/2,0,cap/2,cap]:
        y=Y(v); grid.append(f'<line x1="64" x2="850" y1="{y:.1f}" y2="{y:.1f}" stroke="#ccd9d5"/><text x="53" y="{y+4:.1f}" text-anchor="end">{v:g}</text>')
    for n,p in enumerate(pools):
        color=COLORS[n%len(COLORS)]; path=[]; prior=False
        for i,t in enumerate(times):
            y=p['series'].get(t)
            if y is None:prior=False;continue
            x=X(i);yc=Y(y)
            path.append(f'{"L" if prior else "M"}{x:.2f} {yc:.2f}')
            marks.append(f'<circle cx="{x:.2f}" cy="{yc:.2f}" fill="{color}" r="2.2"><title>{esc(p["name"])} · {utc(t)} · {y:+.3f} bps</title></circle>')
            prior=True
        marks.insert(0,f'<path d="{" ".join(path)}" stroke="{color}" stroke-width="2" fill="none"/>')
    legend=''.join(f'<span style="--key:{COLORS[i%3]}">{esc(p["name"])}</span>' for i,p in enumerate(pools))
    coverage=''.join(f'<tr><th scope="row"><a href="https://www.geckoterminal.com/solana/pools/{esc(p["address"])}">{esc(p["name"])}</a></th><td>{len(p["series"])} / 48</td><td>{utc(max(p["series"])) if p["series"] else "No observations"}</td></tr>' for p in pools)
    kpi=f'{widest[1]:.2f} bps' if widest else 'Not available'
    note=f'Largest observed gap between venues: {utc(widest[0])}, with {widest[3]} reporting.' if widest else 'No hour had observations from two venues.'
    rows=[]
    for t in reversed(times):
        vals=[p["series"].get(t) for p in pools]
        nums=[v for v in vals if v is not None]
        cells="".join(f"<td>{v:+.3f}</td>" if v is not None else "<td>Not observed</td>" for v in vals)
        spread=f"{max(nums)-min(nums):.3f}" if len(nums)>1 else "Not comparable"
        rows.append(f'<tr><th scope="row">{utc(t)}</th>{cells}<td>{spread}</td></tr>')
    rows="".join(rows)
    heads=''.join(f'<th scope="col">{esc(p["name"])}</th>' for p in pools)
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Peg Atlas</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eef2ec;color:#102e2a;font:16px/1.55 system-ui,sans-serif}}main{{max-width:1060px;margin:auto;padding:42px 24px 54px}}h1{{font-size:clamp(54px,11vw,112px);margin:0;line-height:.98;letter-spacing:-.075em}}h2{{margin:0 0 10px;letter-spacing:-.032em}}a{{color:#095f56;text-underline-offset:3px}}.eyebrow{{text-transform:uppercase;letter-spacing:.17em;font-weight:750;color:#28635a;font-size:13px}}.intro{{font-size:clamp(17px,2.4vw,22px);max-width:690px}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:25px 0}}.card,.panel{{border:1px solid #c4d2c8;background:#fcfdfa;border-radius:20px;padding:18px 22px}}.panel{{margin:16px 0}}.card b{{display:block;font-size:29px;letter-spacing:-.045em}}.hint{{color:#3e5f59;font-size:14px}}.key{{display:flex;gap:15px;flex-wrap:wrap}}.key span:before{{content:"";display:inline-block;width:11px;height:11px;margin-right:7px;border-radius:50%;background:var(--key)}}.chart{{overflow:auto}}svg{{width:100%;min-width:535px;display:block}}svg text{{font-family:system-ui;fill:#405a54;font-size:11px}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;padding:10px;border-bottom:1px solid #d7e0d7;white-space:nowrap}}summary{{cursor:pointer;font-weight:700}}.data{{overflow:auto}}footer{{margin-top:24px;font-size:14px;color:#405a54}}
</style><main><p class="eyebrow">Solana market data · close-to-close comparison</p><h1>Peg Atlas</h1><p class="intro">When one USDC doesn't quote at exactly one USDT, is the difference visible across venues, or at just one pool?</p>
<p class="hint">48 completed UTC hours through {utc(times[-1]+3600)} · {len(pools)} individually linked pools · Data: {esc(snap['source'])}</p>
<div class="metrics"><div class="card">Largest cross-pool gap<b>{kpi}</b></div><div class="card">Hours with comparable closes<b>{both} / 48</b></div><div class="card">Hours without comparison<b>{48-both} / 48</b></div></div>
<section class="panel"><h2>Distance from a one-for-one quote</h2><p class="hint">Basis points, USDT per USDC. A positive value means USDC closed above one USDT. Gaps are missing observations, not zero deviation.</p><div class="key">{legend}</div><div class="chart"><svg viewBox="0 0 875 296" role="img" aria-label="Hourly USDC to USDT deviation by pool; full values in the table below">{"".join(grid+marks)}</svg></div><p>{note}</p></section>
<section class="panel"><h2>Coverage and source links</h2><div class="data"><table><thead><tr><th scope="col">DEX pool</th><th scope="col">Observed hours</th><th scope="col">Most recent candle start</th></tr></thead><tbody>{coverage}</tbody></table></div><p class="hint">Only canonical Solana USDC and USDT pairs appear. We exclude the current hour and candles without reported volume. Pool closes can occur at different times within an hour.</p></section>
<details class="panel"><summary>Inspect every hourly close in basis points</summary><div class="data"><table><thead><tr><th scope="col">Candle start (UTC)</th>{heads}<th scope="col">Range</th></tr></thead><tbody>{rows}</tbody></table></div></details>
<footer>Data from <a href="https://www.coingecko.com/en/api">CoinGecko API</a> · Source charts on <a href="https://www.geckoterminal.com/">GeckoTerminal</a>. This compares two tokens in selected pools, not their price in US dollars. It is not a trade quote or a statement of solvency.</footer></main></html>'''
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('snapshot',type=Path)
    p.add_argument('--out',type=Path,default=Path('index.html'))
    a=p.parse_args();snap=json.loads(a.snapshot.read_text())
    page=render(snap)
    a.out.write_text(page,encoding='utf-8')
    pools,_,shared=calc(snap)
    print(f"{a.out}: {len(pools)} pools, {len(shared)} shared hours.")
if __name__=='__main__':main()
