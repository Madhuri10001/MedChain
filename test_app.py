import unittest
from unittest.mock import patch
import app as web
from blockchain import Blockchain

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.patch = patch.object(web, 'ledger', Blockchain(web.ledger.participants))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.client = web.app.test_client()
    def submit(self, kind='REGISTER', sender='PharmaCo', recipient='PharmaCo', **changes):
        data = dict(type=kind, sender=sender, recipient=recipient, batch_id='B1', medicine='Demo', manufactured='2020-01-01', expiry='2099-01-01', quantity='10')
        data.update(changes)
        return self.client.post('/transactions/new', data=data, follow_redirects=True)
    def mine(self):
        return self.client.post('/mine', follow_redirects=True)
    def test_dashboard(self):
        self.assertIn(b'MedChain Dashboard', self.client.get('/').data)
        self.assertEqual(self.client.get('/static/style.css').status_code, 200)
    def test_full_workflow(self):
        for kind, sender, recipient in [('REGISTER','PharmaCo','PharmaCo'), ('TRANSFER','PharmaCo','Warehouse'), ('TRANSFER','Warehouse','CityPharmacy')]:
            self.assertIn(b'Signed transaction accepted', self.submit(kind,sender,recipient).data)
            self.mine()
        self.assertEqual(web.ledger.state()['B1']['owner'], 'CityPharmacy')
        self.assertIn(b'Registered batch', self.client.get('/?batch=B1').data)
        self.submit('RECALL'); self.mine()
        self.assertIn(b'Recalled', self.client.get('/?batch=B1').data)
        self.assertEqual(self.client.get('/chain').json['length'], 5)
    def test_pending(self):
        self.submit()
        self.assertEqual(len(self.client.get('/transactions/get').json['transactions']), 1)
        self.assertIn(b'Unregistered batch', self.client.get('/?batch=B1').data)
        self.mine()
        self.assertEqual(self.client.get('/transactions/get').json['transactions'], [])
    def test_invalid_quantity(self):
        self.assertIn(b'Invalid quantity', self.submit(quantity='0').data)
        self.assertEqual(web.ledger.transactions, [])
    def test_expired(self):
        self.submit(expiry='2021-01-01'); self.mine()
        self.assertIn(b'Expired', self.client.get('/?batch=B1').data)
    def test_recalled_transfer(self):
        self.submit(); self.mine(); self.submit('RECALL'); self.mine()
        self.assertIn(b'Unauthorized transfer or recalled batch', self.submit('TRANSFER','PharmaCo','Warehouse').data)
    def test_empty_mining(self):
        self.assertIn(b'No pending transactions', self.mine().data)
    def test_peer_sync(self):
        self.client.post('/nodes/register', data={'port':5002})
        peer = Blockchain(web.ledger.participants)
        self.submit(); peer.submit_transaction(web.ledger.transactions[0]); peer.mine()
        with patch('requests.get') as get:
            get.return_value.json.return_value = {'chain':peer.chain}
            self.assertIn(b'Chain updated', self.client.post('/nodes/resolve', follow_redirects=True).data)
        self.assertEqual(len(web.ledger.chain), 2)

if __name__ == '__main__': unittest.main()
