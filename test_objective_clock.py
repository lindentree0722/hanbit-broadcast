from unittest import TestCase
from objective_clock import ObjectiveClock

class ClockTest(TestCase):
    def test_anchor(self):
        c = ObjectiveClock()
        for t in (600,600,601):
            c.advance(t)
            v=c.sample(t,dict(pit='herald',herald=900-t,dragon=800-t))
            self.assertEqual('dragon' in v,t==601)
        c.advance(603)
        self.assertTrue(c.skip(603))
        self.assertEqual(c.render(603, {})['dragon'],197)
        self.assertEqual(c.sample(603,dict(dragon=10))['dragon'],197)
        c.advance(588)
        self.assertEqual(c.render(588,{}),{})

    def test_baron_and_pause(self):
        c=ObjectiveClock()
        for t in (1400,1401,1401):
            c.advance(t)
            v=c.sample(t,dict(baron=1750-t))
        self.assertEqual(v['baron'],349)
        c.advance(1402,True)
        self.assertFalse(c.locked)

    def test_baron_notice(self):
        from scoreboard import vision_hud
        effects=dict(replay=False,cue=None)
        values=dict(baron=358)
        self.assertNotIn('feed',vision_hud({},values,effects,1420))
        self.assertNotIn('feed',vision_hud(dict(timers={'바론':357}),values,effects,1420))

    def test_matching_samples_refresh_evidence_only(self):
        c = ObjectiveClock()
        for t in range(100, 122):
            c.advance(t)
            if c.skip(t):
                continue
            result = c.sample(t, dict(pit='grubs', dragon=300-t, grubs=480-t,
                                      herald=900-t, baron=1200-t))
            if t == 101:
                initial = c.locked.copy()
            if t >= 101:
                self.assertEqual(result['dragon'],300-t)
                self.assertFalse(c.pending)
                for key in initial:
                    self.assertIs(c.locked[key],initial[key])
        self.assertEqual(len(c.locked),4)
        for t in range(122,133):
            c.advance(t)
        self.assertFalse(c.locked)

    def test_only_confirmed_drift_changes_anchor(self):
        c = ObjectiveClock()
        for t in range(100,102):
            c.advance(t)
            c.sample(t,dict(dragon=300-t))
        for t,target in [(102,301),(103,310),(104,300),(105,310),(106,310)]:
            c.advance(t)
            c.sample(t,dict(dragon=target-t))
            self.assertEqual(c.locked['dragon'],(300,101) if t<106 else (310,106))

    def test_icon_ocr_gaps_and_cycle(self):
        from objective_clock import LiveObjectives
        live=LiveObjectives()
        def show(t,**v):
            return live.project(1,t,dict(vision=v)).get('vision',{}).get('kind')
        self.assertEqual(show(410,kind='Air',dragon=260),'Air')
        self.assertEqual(show(411,dragon=259),'Air')
        self.assertEqual(show(412),'Air')
        self.assertEqual(show(413,kind='Fire',dragon=257),'Air')
        self.assertEqual(show(414,kind='Air',dragon=256),'Air')
        self.assertEqual(show(670),'Air')
        self.assertEqual(show(670,kind='Air',centered=True),'Air')
        self.assertEqual(show(671),'Air')
        self.assertIsNone(show(680,dragon=299))
        self.assertEqual(show(681,kind='Water',dragon=298),'Water')
        self.assertIsNone(live.project(2,682,{}).get('vision'))

    def test_elder_icon_without_ocr(self):
        from objective_clock import LiveObjectives
        live=LiveObjectives()
        self.assertEqual(live.project(0,1500,dict(timers={'장로':200}))['vision']['kind'],'Elder')
