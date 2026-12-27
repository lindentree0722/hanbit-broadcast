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
        with self.assertRaises(ValueError):
            snapshot(data)
