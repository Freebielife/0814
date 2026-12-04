import unittest
from collect import market, fill_valuation, retain_market, apply_archive, apply_market_policy

class CatalogTests(unittest.TestCase):
    def test_stable_quote_and_unverified_circulation(self):
        end=200000
        data={'trades':{'asOf':end,'since':1,'rows':[{'time':end-10,'kind':'buy','pool':'p','quote':'USDT','quoteAmount':'2','tokenAmount':'10000'}]},'holders':{'totalSupply':'1000000'},'rates':{'rows':[[end-100,2]]}}
        row=market(data,{'primary_pool':'p'})
        self.assertAlmostEqual(row['price'],0.0001)
        self.assertAlmostEqual(row['valuation'],200)
        result=apply_market_policy(row,{'market_policy':'circulating_supply_unverified'})
        fill_valuation([result])
        self.assertIsNone(result['valuation'])
        self.assertIsNone(result['supply'])
        self.assertEqual(result['totalSupply'],1000000)
        self.assertEqual(result['fdvUsd'],200)
    def test_archived_market_never_restores_stale_metrics(self):
        entry={'archive':{'reason':'restaking_discontinued','since':'2026-03-20'}}
        row=apply_archive({'repo':'UTON','price':2,'supply':10,'valuation':20,'change':300,'missing':True},entry)
        old={'repo':'UTON','price':2,'supply':10,'valuation':20,'change':300,'logo':'cached'}
        result=retain_market(row,old)
        fill_valuation([result,{'rate':1,'asOf':1}])
        self.assertTrue(result['archived'])
        self.assertEqual(result['logo'],'cached')
        for key in ('price','supply','valuation','change','changeAt'):
            self.assertIsNone(result[key])
    def test_failed_refresh_keeps_historical_verified_delta(self):
        end=200000
        data={'errors':['trades'],'trades':{'asOf':end,'since':1,'rows':[
            {'time':end-90000,'kind':'buy','ton':'1','tokenAmount':'10'},
            {'time':end-100,'kind':'sell','ton':'2','tokenAmount':'10'}]}}
        result=market(data,{})
        self.assertAlmostEqual(result['change'],100)
        self.assertEqual(result['changeAt'],end)
        self.assertTrue(result['changeCached'])

    def test_inactive_market_is_not_missing(self):
        end=200000
        result=market({'trades':{'asOf':end,'since':1,'rows':[
            {'time':end-90000,'kind':'buy','ton':'1','tokenAmount':'10'}]}}, {})
        self.assertEqual(result['change'],0)
        self.assertTrue(result['noTrades24h'])
        self.assertEqual(result['series'],[.1]*25)

    def test_incomplete_window_keeps_last_verified_change(self):
        old={'repo':'X','master':'X','domain':'https://x.ton','asOf':100,'price':2,'supply':10,'change':3}
        row={'repo':'X','master':'X','domain':'https://x.ton','asOf':200,'price':4,'change':None,'partial':True}
        result=retain_market(row,old)
        self.assertEqual(result['price'],4)
        self.assertEqual(result['supply'],10)
        self.assertEqual(result['change'],3)
        self.assertEqual(result['changeAt'],100)
        self.assertTrue(result['changeCached'])
        failed=retain_market({'repo':'X','master':'X','domain':'https://x.ton','missing':True},old)
        self.assertEqual(failed['asOf'],100)
        self.assertTrue(failed['sourceMissing'])

    def test_day_change_and_primary_pool(self):
        end=200000; start=end-86400
        data={'trades':{'asOf':end,'since':start-1,'rows':[
            {'time':start-1,'kind':'buy','ton':'1','tokenAmount':'10','pool':'p'},
            {'time':end,'kind':'sell','ton':'2','tokenAmount':'10','pool':'p'},
            {'time':end,'kind':'buy','ton':'999','tokenAmount':'10','pool':'other'}]},
            'holders':{'totalSupply':'1000'},'rates':{'rows':[[end,2]]}}
        result=market(data,{'primary_pool':'p'})
        self.assertAlmostEqual(result['price'],.2)
        self.assertAlmostEqual(result['change'],100)
        self.assertAlmostEqual(result['valuation'],400)
        self.assertEqual(len(result['series']),25)
        data['trades']['since']=start+1
        self.assertIsNone(market(data,{'primary_pool':'p'})['change'])
        self.assertEqual(market(data,{'primary_pool':'invalid'}),{})

    def test_contemporaneous_rate_only(self):
        entries=[{'repo':'KITO','price':.1,'supply':10,'asOf':200000,'valuation':None},
                 {'repo':'source','rate':2,'asOf':200100},
                 {'repo':'old','price':.1,'supply':10,'asOf':180000,'valuation':None}]
        fill_valuation(entries)
        self.assertEqual(entries[0]['valuation'],2)
        self.assertEqual(entries[0]['valuationRateSource'],'source')
        self.assertIsNone(entries[2]['valuation'])

if __name__=='__main__':unittest.main()
