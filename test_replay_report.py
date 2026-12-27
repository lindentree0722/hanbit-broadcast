from unittest import TestCase
import json
from replay_report import analyze,KINDS


class Report(TestCase):
    def read(self,*rows):
        return analyze(iter([json.dumps(dict(version=1,order=KINDS)),
                             *(json.dumps(r) for r in rows)]))

    def test_drift(self):
        row=dict(t=50,kills=[27,7],merged=[0,0,0,0,34,5,7],
                 all=[0,0,0,0,39,6,10],extra=[0,0,0,0,39,6,10],
                 overlay=dict(clock=40),secret='private')
        r=self.read(row,dict(row,t=51),dict(row,t=33,overlay=dict(clock=21,replay=True)))
        self.assertEqual(r['counts']['rewinds'],1)
        self.assertEqual(r['counts']['all_max_duplicate_kills'],5)
        self.assertEqual(r['windows'],[dict(issue='clock_offset_over_2s',start=50,end=51,samples=2)])
        self.assertNotIn('private',str(r))

    def test_missing(self):
        r=self.read(None,dict(waiting=True),dict(t=-1))
        self.assertIsNone(r['peak_counts'])
        self.assertEqual(r['counts']['unreadable'],2)
        self.assertEqual(r['counts']['waiting'],1)

    def test_unknown_schema(self):
        with self.assertRaises(ValueError):
            analyze(iter(['{}']))

    def test_deadlines(self):
        zero=[0]*7
        def row(t,left):
            return dict(t=t,kills=[0,0],all=zero,extra=zero,merged=zero,
                        overlay=dict(clock=t,vision=dict(herald=left)))
        result=self.read(row(400,412),row(401,411),row(402,422),row(380,433))
        self.assertEqual(result['windows'],[dict(issue='herald_deadline_jump',
                         start=402,end=402,samples=1)])
