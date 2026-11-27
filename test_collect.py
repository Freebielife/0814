import unittest
from collect import market, fill_valuation

class CatalogTests(unittest.TestCase):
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
