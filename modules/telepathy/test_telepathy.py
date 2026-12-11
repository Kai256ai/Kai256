import unittest
from telepathy import *
class Tests(unittest.TestCase):
    def test_roundtrip(self):
        for m in range(1,32):
            for b in (1,64,4096):
                s=Strategy(m,b); self.assertEqual(s,Strategy.decode(s.encode())); self.assertEqual(len(s.encode()),39)
    def test_tamper(self):
        p=Strategy().encode()
        for i in range(39):
            x=bytearray(p); x[i]^=1
            with self.assertRaises(TelepathyError): Strategy.decode(bytes(x))
    def test_bounds(self):
        for m,b in [(0,1),(32,1),(True,1),(1,0),(1,4097)]:
            with self.assertRaises(TelepathyError): Strategy(m,b)
    def test_negotiation(self):
        with self.assertRaises(TelepathyError): receive(Strategy().encode(),{'a':[]},'a',{}, {},supported=15)
    def test_graph(self):
        r=receive(Strategy().encode(),{'a':['b'],'b':['a','c'],'c':[]},'a',{'a':True,'c':False},{'b':['user']})
        self.assertEqual(r['visited'],['a','b','c']); self.assertEqual(r['unknown'],['b']); self.assertEqual(r['rejected'],['c']); self.assertFalse(r['truncated'])
    def test_invalid_unvisited(self):
        with self.assertRaises(TelepathyError): analyze(Strategy(budget=1),{'a':[],'b':['c']},'a',{}, {})
    def test_types(self):
        for g,e,i in [({'a':'a'},{},{}),({'a':[]},{'a':1},{}),({'a':[]},{},{'a':[object()]}),({'a':[[]]},{},{})]:
            with self.assertRaises(TelepathyError): analyze(Strategy(),g,'a',e,i)
    def test_edge_limit(self):
        with self.assertRaises(TelepathyError): analyze(Strategy(),{'a':['a']*3},'a',{}, {},max_edges=2)
    def test_work(self):
        r=analyze(Strategy(),{'a':['a']*20},'a',{}, {},max_work=3); self.assertEqual(r['work'],3); self.assertTrue(r['truncated'])
    def test_queue(self):
        r=analyze(Strategy(3,2),{'a':['a']*100},'a',{}, {}); self.assertLessEqual(r['queue_peak'],8); self.assertTrue(r['truncated'])
    def test_no_data_in_packet(self):
        s=Strategy(); p=s.encode(); analyze(s,{'private':[]},'private',{},{}); self.assertEqual(p,s.encode())
    def test_prompt(self):
        self.assertNotIn('IMPACT',Strategy(1).to_prompt())
    def test_signature(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
        except ImportError: self.skipTest('optional cryptography absent')
        k=Ed25519PrivateKey.generate(); pub=k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw); p=Strategy().encode()
        draft=SignedStrategyPacket('alice',p,b''); sig=k.sign(draft.signing_bytes())
        self.assertEqual(SignedStrategyPacket('alice',p,sig).verify({'alice':pub}),Strategy())
        with self.assertRaises(TelepathyError): SignedStrategyPacket('bob',p,sig).verify({'bob':pub})
    def test_visit_budget(self):
        self.assertTrue(analyze(Strategy(budget=1),{'a':['b'],'b':[]},'a',{}, {})['truncated'])
if __name__=='__main__': unittest.main()
