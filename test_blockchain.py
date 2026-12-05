import unittest,copy
from Crypto.PublicKey import RSA
from blockchain import Blockchain,sign
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys={n:RSA.generate(2048) for n in ['M','D','P']}
    def setUp(self):
        self.b=Blockchain({n:{'role':r,'public_key':self.keys[n].publickey().export_key()} for n,r in zip('MDP',['manufacturer','distributor','pharmacy'])})
    def tx(self,kind='REGISTER',sender='M',recipient='M'):
        t=dict(type=kind,sender=sender,recipient=recipient,batch_id='B1',medicine='Demo',manufactured='2026-01-01',expiry='2028-01-01',quantity=10); t['signature']=sign(self.keys[sender],t); return t
    def test_flow(self):
        for t in [self.tx(),self.tx('TRANSFER','M','D'),self.tx('TRANSFER','D','P')]: self.b.submit_transaction(t); self.b.mine()
        self.assertEqual(self.b.state()['B1']['owner'],'P'); self.assertTrue(self.b.valid_chain(self.b.chain))
    def test_duplicate(self):
        self.b.submit_transaction(self.tx())
        with self.assertRaises(ValueError): self.b.submit_transaction(self.tx())
    def test_signature(self):
        t=self.tx(); t['quantity']=99
        with self.assertRaises(ValueError): self.b.submit_transaction(t)
    def test_tamper(self):
        self.b.submit_transaction(self.tx()); self.b.mine(); c=copy.deepcopy(self.b.chain); c[1]['transactions'][0]['quantity']=99
        self.assertFalse(self.b.valid_chain(c))
    def test_unauthorized(self):
        self.b.submit_transaction(self.tx()); self.b.mine()
        with self.assertRaises(ValueError): self.b.submit_transaction(self.tx('TRANSFER','D','P'))
    def test_recall(self):
        self.b.submit_transaction(self.tx()); self.b.mine(); self.b.submit_transaction(self.tx('RECALL')); self.b.mine(); self.assertTrue(self.b.state()['B1']['recalled'])
if __name__=='__main__': unittest.main()
