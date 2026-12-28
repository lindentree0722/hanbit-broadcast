from unittest import TestCase
from unittest.mock import patch
from postgame_probe import summarize, report


class Postgame(TestCase):
    def test_coverage(self):
        data=dict(teams=[dict(teamId=i,players=[dict(championId=j+1,summonerName='secret',
            stats={'GOLD_EARNED':'500','TOTAL_DAMAGE_DEALT_TO_CHAMPIONS':0})
            for j in range(5)]) for i in (200,100)])
        with patch('postgame_probe.read',return_value=data):
            r=report()
        self.assertEqual((r['gold'],r['damage'],r['cs']),(10,10,0))
        self.assertNotIn('secret',str(summarize(data)))
        data['teams'][0]['players'].pop()
        self.assertEqual(list(map(len,summarize(data))),[5,4])
        data["teams"][0]["players"].clear()
        with self.assertRaises(ValueError):
            summarize(data)

    def test_offline_match_coverage(self):
        rows=[dict(teamId=i,championId=103,goldEarned=1234,totalMinionsKilled=22,
                   neutralMinionsKilled=3,kills=1,deaths=2,assists=0,item0=3078,
                   totalDamageDealtToChampions=999,puuid='private') for i in (100,200)]
        data={'info':{'participants':rows}}
        self.assertTrue(report(data)['complete'])
        self.assertEqual(summarize(data)[0][0]['cs'],25)
        self.assertNotIn('private',str(report(data)))
        del rows[1]['goldEarned']
        self.assertFalse(report(data)['complete'])
        self.assertEqual(report(data)['teamGold'],[1234,None])
