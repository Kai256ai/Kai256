import unittest
from humanity_timeline import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.h=HumanityTimeline(); self.h.add_evidence(Evidence('e','synthetic',True)); self.h.add_evidence(Evidence('u','unverified'))
        self.c=Claim('s','continuity','voice-v1','p',Perspective.USER,continuity=True)
    def add(self,id,stage,value,day=1,e='e',subject='s',scope='voice-v1',participant='p'):
        self.h.add_observation(Observation(id,subject,'continuity',participant,Perspective.USER,stage,value,e,f'2026-12-{day:02}T00:00:00Z',scope))
    def report(self): return self.h.analyze('s',[self.c])
    def verdict(self): return self.report()['claims'][0]['verdict']
    def test_empty(self): self.assertEqual(self.verdict(),'INSUFFICIENT_VISIBILITY')
    def test_refute(self):
        self.add('d',Stage.DECLARATION,True); self.add('a',Stage.IMMEDIATE,False,2); self.assertEqual(self.verdict(),'NO')
    def test_consistent(self):
        self.add('d',Stage.DECLARATION,True); self.add('a',Stage.IMMEDIATE,True,2); self.assertEqual(self.verdict(),'CONSISTENT')
    def test_unverified(self):
        self.add('d',Stage.DECLARATION,True); self.add('a',Stage.IMMEDIATE,False,2,'u'); self.assertEqual(self.verdict(),'INSUFFICIENT_VISIBILITY')
    def test_conflict(self):
        self.add('d',Stage.DECLARATION,True); self.add('a',Stage.IMMEDIATE,False,2); self.add('b',Stage.IMMEDIATE,True,2); self.assertEqual(self.verdict(),'INSUFFICIENT_VISIBILITY')
    def test_scope(self):
        self.add('d',Stage.DECLARATION,True); self.add('a',Stage.IMMEDIATE,False,2,scope='other'); self.assertEqual(self.verdict(),'INSUFFICIENT_VISIBILITY')
    def test_time(self):
        self.add('d',Stage.DECLARATION,True,3); self.add('a',Stage.IMMEDIATE,False,2); self.assertEqual(self.verdict(),'INSUFFICIENT_VISIBILITY')
    def test_improvement(self):
        self.add('b',Stage.BASELINE,False); self.add('a',Stage.IMMEDIATE,True,2); self.assertIn('CONTINUITY_IMPROVEMENT',[s['code'] for s in self.report()['signals']])
    def test_break(self):
        self.add('b',Stage.BASELINE,True); self.add('a',Stage.IMMEDIATE,False,2); self.assertIn('CONTINUITY_BREAK',[s['code'] for s in self.report()['signals']])
    def test_isolation(self):
        self.h.add_contribution(Contribution('other','p',Perspective.USER,'e',costs=('cost',))); self.assertEqual(self.report()['consequence_vector'],[])
    def test_power_unknown(self):
        self.h.add_contribution(Contribution('s','p',Perspective.AI,'e',exposure='high')); self.assertNotIn('POWER_ASYMMETRY',[s['code'] for s in self.report()['signals']])
    def test_graph(self):
        self.h.add_flow(Flow('f','s','user','platform','data','e')); self.h.add_flow(Flow('g','s','platform','model','data','e')); self.assertEqual(len(self.report()['graph']['candidate_paths']),1)
    def test_missing_evidence(self):
        with self.assertRaises(ValueError): self.add('a',Stage.IMMEDIATE,True,e='missing')
    def test_observation_timestamp_is_normalized_to_utc(self):
        row=Observation('utc','s','continuity','p',Perspective.USER,Stage.BASELINE,True,'e','2026-12-10T12:00:00+02:00','voice-v1')
        self.assertEqual(row.at,'2026-12-10T10:00:00+00:00')
    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            Observation('naive','s','continuity','p',Perspective.USER,Stage.BASELINE,True,'e','2026-12-10T12:00:00','voice-v1')
    def test_json(self): self.assertEqual(self.h.to_json('s',[self.c]),self.h.to_json('s',[self.c]))
if __name__=='__main__': unittest.main()