from unittest import TestCase
from spectator import extract
from scoreboard import vision_hud, merge_drakes


class DrakeCount(TestCase):
    def test_mixed_sources(self):
        api=[dict(at=700,side=0,element='Fire')]
        ocr=[dict(at=351,side=0,element='Water'),dict(at=702,side=1,element='Fire')]
        hud=vision_hud(dict(drakeRows=api,dragons=[['Fire'],[]]),dict(drakeRows=ocr),{},705)
        self.assertEqual(hud['dragons'],[['Water','Fire'],[]])
        self.assertEqual(merge_drakes(api,ocr,500),[['Water'],[]])

    def test_unknown_type_and_team(self):
        self.assertEqual(merge_drakes([], [dict(at=401,side=1,element=None)],405),[[],['drake']])
        self.assertEqual(merge_drakes([dict(at=400,side=None,element='Fire')],
                        [dict(at=401,side=1,element=None)],405),[[],['Fire']])
        self.assertEqual(merge_drakes([dict(at=400,side=None,element='Fire')],[],405),[[],[]])

    def test_assists(self):
        event=dict(EventName='DragonKill',EventTime=400,DragonType='Air',Assisters=['a'])
        data=dict(gameData=dict(gameTime=401),allPlayers=[dict(team='ORDER',summonerName='a')],
                  events={'Events':[event]})
        self.assertEqual(extract(data)['dragons'],[['Air'],[]])

    def test_late_api_corrects_ocr_during_gap(self):
        from objective_clock import LiveObjectives
        live=LiveObjectives()
        live.project(1,400,dict(observedDrakes=[dict(at=400,side=0,element=None)]))
        hud=live.project(1,403,dict(drakeRows=[dict(at=401,side=1,element='Fire')]))
        self.assertEqual(hud['dragons'],[[],['Fire']])
        self.assertNotIn('dragons',live.project(2,403,{}))

    def test_short_banner_before_timer(self):
        from hud_reader import DrakeTracker
        t=DrakeTracker()
        t.sample({},350,banner=(0,None),first='Water')
        t.sample({},351,first='Water')
        t.sample(dict(dragon=298),352,first='Water')
        self.assertEqual(t.stacks(352),[['Water'],[]])
        t.sample({},700,banner=(1,None))
        t.sample({},701)
        t.sample(dict(dragon=298),702)
        self.assertEqual(len(t.history),2)
        self.assertEqual(t.history[-1]['side'],1)

    def test_operator_credit_and_undo(self):
        from drake_panel import credit
        from objective_clock import LiveObjectives
        c=LiveObjectives()
        rows=credit([],[],(),350,0,'Water')
        self.assertEqual(c.project(0,350,{},rows)['dragons'],[['Water'],[]])
        with self.assertRaises(ValueError):
            credit([],[],rows,355,0,'Water')
        self.assertNotIn('dragons',c.project(0,356,{},()))
        data=dict(drakeRows=[dict(at=700,side=0,element='Fire')])
        self.assertEqual(c.project(0,701,data,rows)['dragons'],[['Water','Fire'],[]])
        with self.assertRaises(ValueError):
            credit(data['drakeRows'],[],rows,705,0,'Fire')
