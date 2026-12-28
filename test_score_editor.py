import unittest
import json
from urllib.request import urlopen
from scoreboard import BroadcastServer
from score_editor import Edits


class ScoreEdits(unittest.TestCase):
    def setUp(self):
        self.e=Edits()
        self.s=dict(clock=100,labels=['B','R','Final'],blue_kills=1,red_kills=2)
        self.h=dict(towers=[1,2],gold=[500,400],dragons=[['Fire'],[]],
                    vision=dict(kind='Air',dragon=50),timers={'용':50})

    def test_fields_and_restore(self):
        self.e.apply(0,100,dict(name0='ABC',kills1='0',towers0='0',gold1='999',
            grubs0='2',grubs1='1',dragons0='없음',dragons1='화염 바람'))
        s,h=self.e.project(0,self.s,self.h)
        self.assertEqual(s['labels'],['ABC','R','Final'])
        self.assertEqual(s['red_kills'],0)
        self.assertEqual(h['towers'],[0,2])
        self.assertEqual(h['gold'],[500,999])
        self.assertEqual(h['grubs'],[2,1])
        self.assertEqual(h['dragons'],[[],['Fire','Air']])
        self.assertEqual(self.h['dragons'],[['Fire'],[]])
        self.assertEqual(self.e.project(1,self.s,self.h),(self.s,self.h))
        self.e.apply(0,101,{'grubs0':'2'})
        self.assertEqual(self.e.project(0,self.s,self.h)[1]['towers'],[1,2])
        self.e.apply(0,102,{})
        self.assertEqual(self.e.project(0,self.s,self.h),(self.s,self.h))

    def test_clock(self):
        fields=dict(clock='10:00',dragonType='바다',dragon='2:30',pitType='전령',
                    pit='50',elderType='레드',elder='1:20')
        self.e.apply(0,100,fields)
        self.e.apply(0,105,dict(fields,kills1='2'))
        s,h=self.e.project(0,dict(self.s,clock=110),self.h)
        self.assertEqual(s['clock'],610)
        self.assertEqual(h['vision'],dict(kind='Water',dragon=140,pit='herald',herald=40,centered=False))
        self.assertEqual(h['elderBuff'],dict(side=1,at=530))
        self.assertEqual(self.e.project(0,dict(self.s,clock=300),self.h)[1]['vision']['dragon'],0)

    def test_invalid(self):
        self.e.apply(1,0,{'kills0':'1'})
        for key,value in [('clock','2:60'),('towers0','12'),('grubs1','-1'),('dragons0','오타'),('elder','3')]:
            with self.assertRaises(ValueError):
                self.e.apply(1,0,{key:value})
            self.assertEqual(self.e.read(1),{'kills0':'1'})

    def test_overlay(self):
        server=BroadcastServer(port=0,reader=lambda:None)
        server.web.start()
        self.addCleanup(server.close)
        server.state.accept(dict(clock=120,blue_kills=1,red_kills=0),0,self.h)
        server.http.edits.apply(0,120,dict(kills0='5',grubs1='2'))
        def read():
            with urlopen(server.address+'/overlay',timeout=2) as response:
                return json.load(response)
        self.assertEqual(read()['score']['blue_kills'],5)
        self.assertEqual(read()['hud']['grubs'],[None,2])
        self.assertEqual(server.state.snapshot()['frame']['blue_kills'],1)
        server.state.hide()
        self.assertIsNone(read()['score'])
