"""Refresh Peg Atlas through CoinGecko's free, keyless public MCP."""
import json, subprocess, tempfile, time, sys
from pathlib import Path
from atlas import POOLS,SOURCE,calc
ORIGIN='https://mcp.api.coingecko.com/mcp'
def rpc(method,id,params=None,session=None):
    envelope={"jsonrpc":"2.0","method":method}
    if id is not None:envelope['id']=id
    if params is not None:envelope['params']=params
    with tempfile.TemporaryDirectory() as d:
        hdr=Path(d)/'headers'; body=Path(d)/'body'
        command=['curl','-fsS','--max-time','35',ORIGIN,'-H','Content-Type: application/json','-H','Accept: application/json, text/event-stream','-D',str(hdr),'-o',str(body),'--data-binary',json.dumps(envelope)]
        if session:command+=['-H','Mcp-Session-Id: '+session,'-H','MCP-Protocol-Version: 2025-03-26']
        subprocess.run(command,check=True)
        if id is None:return None,None
        for line in hdr.read_text().splitlines():
            if line.lower().startswith('mcp-session-id:'):session=line.split(':',1)[1].strip()
        raw=body.read_text()
        if raw.lstrip().startswith('{'):messages=[json.loads(raw)]
        else:messages=[json.loads(l[5:]) for l in raw.splitlines() if l.startswith('data:')]
        reply=next((m for m in messages if m.get('id')==id),None)
        if reply is None or 'error' in reply:raise ValueError('No successful CoinGecko response')
        return reply['result'],session
def refresh():
    _,session=rpc('initialize',1,{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"Peg Atlas","version":"0.1.0"}})
    if not session:raise ValueError('No MCP session returned')
    rpc('notifications/initialized',None,session=session)
    code='async function run(client) { const pools = '+json.dumps(POOLS)+'; return await Promise.all(Object.entries(pools).map(async ([name,address])=>{ const raw=await client.onchain.networks.pools.ohlcv.getTimeframe("hour",{network:"solana",pool_address:address,aggregate:"1",currency:"token",token:"base",limit:49,include_empty_intervals:false}); return {name,address,base:raw.meta.base.address,quote:raw.meta.quote.address,rows:raw.data.attributes.ohlcv_list.map(([t,o,h,l,c,v])=>[t,c,v])}; })); }'
    reply,_=rpc('tools/call',2,{'name':'execute','arguments':{'code':code,'intent':'Read hourly closes for three public Solana stablecoin pools'}},session=session)
    try: payload=json.loads(reply['content'][0]['text'])
    except (KeyError,IndexError,json.JSONDecodeError):raise ValueError('CoinGecko did not return usable candles') from None
    if not isinstance(payload.get('result'),list):raise ValueError('No pool data returned')
    return dict(source=SOURCE,fetched_at=int(time.time()),pools=payload['result'])
if __name__=='__main__':
    snap=refresh()
    pools,_,shared=calc(snap)
    if len(pools)!=3 or not shared:raise ValueError('Not enough comparable pool hours')
    out=Path(sys.argv[1] if len(sys.argv)>1 else 'snapshot.json')
    out.write_text(json.dumps(snap,indent=2)+'\n')
    print(f'{out}: {len(pools)} verified pools, {len(shared)} comparable hours')
