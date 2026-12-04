import unittest
from atlas import USDC,USDT,POOLS,calc,parse_pool,render
END=1796392800
def pool(name,rev=False, rows=None):
    return dict(name=name,address=POOLS.get(name,POOLS['Raydium']),base=USDT if rev else USDC,quote=USDC if rev else USDT,
        rows=[[END-3600,1/1.001 if rev else 1.001,10]] if rows is None else rows)
class AtlasTest(unittest.TestCase):
    def test_inverts_quote(self):
        a=parse_pool(pool('Orca',True),END)
        self.assertAlmostEqual(a[END-3600],10)
    def test_current_and_zero_volume_ignored(self):
        p=pool('Raydium',rows=[[END,1.2,2],[END-3600,1,0],[END-7200,1.002,5], [END-49*3600,1,20]])
        self.assertEqual(list(parse_pool(p,END)),[END-7200])
    def test_exact_mint_match(self):
        p=pool('Orca');p['base']=p['quote']
        with self.assertRaises(ValueError):parse_pool(p,END)
    def test_range_only_over_overlapping_hours(self):
        p=pool('PancakeSwap',rows=[[END-3600,1.002,4],[END-7200,1.1,5]])
        _,times,shared=calc(dict(pools=[p,pool('Orca')],fetched_at=END+20))
        self.assertEqual(len(times),48);self.assertEqual(len(shared),1)
        self.assertAlmostEqual(shared[0][1],10)
    def test_duplicate_candle_rejected(self):
        p=pool('Orca');p['rows']*=2
        with self.assertRaises(ValueError):parse_pool(p,END)
    def test_escaping_and_empty_sample(self):
        p=pool('<x>',rows=[])
        page=render(dict(pools=[p],source='<feed>',fetched_at=END))
        self.assertIn('&lt;feed&gt;',page);self.assertIn('&lt;x&gt;',page)
        self.assertIn('No hour had observations',page);self.assertNotIn('<x>',page)
if __name__=='__main__':unittest.main()
