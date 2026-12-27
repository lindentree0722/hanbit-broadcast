from unittest import TestCase
from spectator import merge_events


class SeekDuplicates(TestCase):
    def test_time_drift(self):
        kill=dict(EventName='ChampionKill',EventTime=30,KillerName='A',VictimName='B')
        copy=dict(kill,EventTime=30.724,EventID=51)
        other=dict(kill,VictimName='C')
        self.assertEqual(len(merge_events([copy,kill,other,dict(kill,EventTime=55)])),3)
        self.assertEqual(merge_events([copy,kill],through=30),[kill])

    def test_streak_advances_and_grubs(self):
        a=dict(EventName='Multikill',EventTime=2,KillerName='A',KillStreak=2)
        self.assertEqual(len(merge_events([a,dict(a,EventTime=2.3),
                                          dict(a,KillStreak=3)])),2)
        b=dict(EventName='HordeKill',EventTime=3)
        self.assertEqual(len(merge_events([b,dict(b,EventTime=3.1)])),2)
