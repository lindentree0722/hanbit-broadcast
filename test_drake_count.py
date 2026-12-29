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

    def test_pre_kill_icon_beats_air_banner(self):
        from hud_reader import DrakeTracker
        t = DrakeTracker()
        t.sample(dict(centered=True, kind='Water'), 400)
        t.sample({}, 401, banner=(0, 'Air'))
        t.sample({}, 402, banner=(0, 'Air'))
        t.sample(dict(dragon=298, kind='Earth'), 403)
        self.assertEqual(t.stacks(403), [['Water'], []])

    def test_confirmed_api_survives_gap_and_rewind(self):
        from objective_clock import LiveObjectives
        live = LiveObjectives()
        ocr = [dict(at=401, side=0, element='Air')]
        api = [dict(at=400, side=1, element='Water')]
        live.project(1, 401, dict(observedDrakes=ocr))
        live.project(1, 402, dict(drakeRows=api))
        self.assertNotIn('dragons', live.project(1, 350, {}))
        self.assertEqual(live.project(1, 404, {})['dragons'], [[], ['Water']])
        later = [dict(at=735, side=0, element='Fire')]
        self.assertEqual(live.project(1, 736, dict(observedDrakes=later))['dragons'],
                         [['Fire'], ['Water']])
        self.assertNotIn('dragons', live.project(2, 740, {}))

    def test_partial_api_and_manual_undo(self):
        from objective_clock import LiveObjectives
        live = LiveObjectives()
        api = [dict(at=400, side=1, element='Air')]
        live.project(1, 401, dict(drakeRows=api))
        manual = [dict(at=745, side=0, element='Water')]
        self.assertEqual(live.project(1, 745, {}, manual)['dragons'], [['Water'], ['Air']])
        self.assertEqual(live.project(1, 746, {})['dragons'], [[], ['Air']])

    def test_team_codes_without_killer(self):
        for code,side in [('100',0),(' BLUE ',0),('200',1),('red',1),('chaos',1)]:
            event=dict(EventName='DragonKill',EventTime=400,KillerTeam=code,DragonType='Fire')
            data=dict(gameData=dict(gameTime=401),allPlayers=[],events={'Events':[event]})
            self.assertEqual(extract(data)['dragons'][side],['Fire'])

    def test_one_frame_banner_with_unowned_api(self):
        from hud_reader import DrakeTracker
        t=DrakeTracker()
        t.sample({},400,banner=(1,None))
        rows=[dict(at=400.5,side=None,element='Fire')]
        t.sample({},401,api_rows=rows)
        t.sample({},402,api_rows=rows)
        self.assertEqual(merge_drakes(rows,t.history,402),[[],['Fire']])
        self.assertEqual(len(t.history),1)
        t.sample({},705,banner=(0,None),api_rows=rows)
        self.assertEqual(len(t.history),1)

    def test_no_guess_without_banner(self):
        from hud_reader import DrakeTracker
        t=DrakeTracker()
        rows=[dict(at=400,side=None,element='Fire')]
        t.sample({},401,api_rows=rows)
        self.assertFalse(t.history)

    def test_slow_confirm_after_banner(self):
        from hud_reader import DrakeTracker
        t=DrakeTracker()
        t.sample({},400,banner=(0,None),first='Water')
        for clock in range(401,407):
            t.sample({},clock,first='Water')
        t.sample(dict(dragon=293),407,first='Water')
        self.assertEqual(t.stacks(407),[['Water'],[]])
