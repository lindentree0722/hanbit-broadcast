from unittest import TestCase
from objective_clock import LiveObjectives
from score_editor import Edits
from spectator import extract, ObjectiveLog


class Elder(TestCase):
    def test_assist_and_cache(self):
        e=dict(EventName='DragonKill',DragonType='Elder',Assisters=['B'],EventTime=1800)
        data=dict(allPlayers=[dict(team='CHAOS',summonerName='B'),dict(team='ORDER',summonerName='A')],
                  gameData=dict(gameTime=1801),events={'Events':[e]})
        self.assertEqual(extract(data)['elderBuff']['side'],1)
        log=ObjectiveLog()
        log.combine(data,[e])
        self.assertEqual(log.combine(data,[])[0]['KillerTeam'],'CHAOS')
        e['Assisters'].append('A')
        self.assertNotIn('elderBuff',extract(data))

    def test_expiry_and_reset(self):
        cache=LiveObjectives()
        cache.project(0,1801,dict(elderBuff=dict(side=0,at=1800)))
        self.assertIn('elderBuff',cache.project(0,1949,{}))
        self.assertNotIn('elderBuff',cache.project(0,1950,{}))
        self.assertNotIn('elderBuff',cache.project(1,1840,{}))

    def test_next_auto(self):
        edits=Edits()
        edits.apply(0,1800,dict(elderType='블루',elder='150'))
        hud=dict(elderBuff=dict(side=1,at=2200))
        self.assertEqual(edits.project(0,dict(clock=2201,labels=[]),hud)[1]['elderBuff'],hud['elderBuff'])
