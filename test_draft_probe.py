from unittest import TestCase
from draft_probe import snapshot


class Draft(TestCase):
    def test_red_view(self):
        data={name:[dict(team=team,cellId=i+base,championId=i+base+1) for i in range(5)]
              for name,team,base in [('myTeam',200,5),('theirTeam',100,0)]}
        data['actions']=[[dict(type='pick',actorCellId=5,completed=True,championId=23),
                          dict(type='pick',actorCellId=1,completed=False,championId=22),
                          dict(type='ban',actorCellId=1,completed=True,championId=0)]]
        slots,left=snapshot(data)
        self.assertEqual((slots[5],slots[1],slots[10],left),(6,None,'-',None))
        data['theirTeam'].pop()
        self.assertEqual(snapshot(data)[0],slots)
        data['theirTeam'][0]['cellId']=5
        with self.assertRaises(ValueError):
            snapshot(data)

    def test_three_and_missing_team(self):
        data={'myTeam':[dict(cellId=i) for i in (5,6,7)],
              'theirTeam':[dict(cellId=i) for i in (0,1,2)],
              'actions':[[dict(type='pick',actorCellId=6,completed=True,championId=22),
                          dict(type='ban',actorCellId=1,completed=True,championId=-1),
                          dict(type='pick',actorCellId=2,completed=False,championId=12)]]}
        slots,_=snapshot(data)
        self.assertEqual((slots[6],slots[10],slots[2]),(22,'-',None))
        data['myTeam'][0]['cellId']=3
        with self.assertRaises(ValueError):
            snapshot(data)
