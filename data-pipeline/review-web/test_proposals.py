"""Integration tests always use an isolated copy, never real user cards."""
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
import http.client
import threading
import secrets
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import facts_server as web
import proposal_store as store

class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='historyk-proposal-test-')
        self.root=Path(self.tmp.name)/'data-pipeline'
        (self.root/'canonical').mkdir(parents=True)
        shutil.copyfile(store.master.path(web.ROOT),store.master.path(self.root))
        target=self.root/web.REPORT;target.parent.mkdir(parents=True);shutil.copyfile(web.ROOT/web.REPORT,target)
        shutil.copyfile(web.ROOT.parent/'historyk-review-notes-2026-10-12 (2).json',self.root.parent/'historyk-review-notes-2026-10-12 (2).json')
    def tearDown(self):self.tmp.cleanup()
    def record(self,name='이자겸의 난'):
        return next(r for r in web.pilot(self.root,web.source_questions)['records'] if r['before']['keyword']==name)
    def toggle(self,r,enabled=True):return store.toggle(self.root,r,enabled,r['etag'],r['proposal_signature'])
    def snap(self,cid):
        with store.master.connect(self.root) as db:return store.snapshot(db,cid)
    def test_all_225_and_pending_locked(self):
        p=web.pilot(self.root,web.source_questions)
        self.assertEqual(len(p['records']),225)
        self.assertEqual(len({r['card_id'] for r in p['records']}),225)
        r=self.record('해동삼국')
        with self.assertRaisesRegex(ValueError,'분리'):self.toggle(r)
        self.assertFalse((self.root/'canonical/proposal-backups').exists())
    def test_apply_undo_persists_and_exports(self):
        r=self.record();before=self.snap(r['card_id'])
        with store.master.connect(self.root) as db:
            previous=json.loads(db.execute('select payload from reviews where card_id=?',(r['card_id'],)).fetchone()[0])
        self.toggle(r)
        fresh=self.record();self.assertTrue(fresh['adopted']);self.assertFalse(fresh['conflict'])
        after=self.snap(r['card_id']);self.assertEqual(after['cards'][0]['req'],'해당 시대')
        self.assertTrue(all(x['question']=='어느 왕 때의 일인가?' for x in after['card_answers']))
        self.assertEqual(after['card_sources'],before['card_sources'])
        self.assertEqual(after['distractors'],[])
        store.master.check(self.root)
        with sqlite3.connect(self.root/'output/historyk.db') as db:
            self.assertEqual(db.execute('select req from cards where card_id=?',(r['card_id'],)).fetchone()[0],'해당 시대')
        self.toggle(fresh,False)
        self.assertEqual(before,self.snap(r['card_id']))
        self.assertFalse(self.record()['adopted'])
        store.master.check(self.root)
        with store.master.connect(self.root) as db:
            review=json.loads(db.execute('select payload from reviews where card_id=?',(r['card_id'],)).fetchone()[0])
            self.assertEqual(previous.get('note'),review.get('note'))
            self.assertEqual(previous.get('status'),review.get('status'))
        self.assertTrue((self.root/'canonical/proposal-backups/before-first-adoption.sqlite3').exists())
    def test_stale_request_and_altered_proposal(self):
        r=self.record();self.toggle(r)
        with self.assertRaisesRegex(ValueError,'다른 화면'):self.toggle(r)
        fresh=self.record()
        with self.assertRaisesRegex(ValueError,'제안 내용'):store.toggle(self.root,fresh,False,fresh['etag'],'tampered')
    def test_external_change_prevents_undo(self):
        r=self.record();self.toggle(r)
        with store.master.connect(self.root) as db:db.execute('update cards set question=? where card_id=?',('사용자가 이후에 수정한 질문',r['card_id']))
        fresh=self.record();self.assertTrue(fresh['conflict'])
        with self.assertRaisesRegex(ValueError,'추가 수정'):self.toggle(fresh,False)
        self.assertEqual(self.snap(r['card_id'])['cards'][0]['question'],'사용자가 이후에 수정한 질문')
    def test_exclude_and_undo(self):
        r=self.record('8.15 광복');before=self.snap(r['card_id']);self.toggle(r)
        c=self.snap(r['card_id'])['cards'][0];self.assertTrue(c['excluded']);self.assertIsNone(c['study_order'])
        self.toggle(self.record('8.15 광복'),False);self.assertEqual(before,self.snap(r['card_id']))
    def test_keep_does_not_change_card(self):
        r=next(r for r in web.pilot(self.root,web.source_questions)['records'] if r['action']=='keep')
        before=self.snap(r['card_id']);self.toggle(r);self.assertEqual(before,self.snap(r['card_id']))
    def test_unrelated_card_edit_survives_undo(self):
        r=self.record();self.toggle(r)
        other=self.record('공산 전투');self.toggle(other)
        self.toggle(self.record(),False)
        self.assertTrue(self.record('공산 전투')['adopted'])
        self.assertEqual(self.snap(other['card_id'])['cards'][0]['answer'],'고려 태조')
    def test_export_failure_is_honest_and_retryable(self):
        r=self.record()
        with patch.object(store.master,'export_unlocked',side_effect=OSError('test failure')):
            result=self.toggle(r)
        self.assertTrue(result['adopted']);self.assertIn('test failure',result['export_error'])
        store.master.export(self.root);store.master.check(self.root)
    def test_every_ready_candidate_round_trip(self):
        for r in web.pilot(self.root,web.source_questions)['records']:
            if not r['ready']:continue
            before=self.snap(r['card_id'])
            with patch.object(store.master,'export_unlocked'):
                self.toggle(r)
                fresh=next(x for x in web.pilot(self.root,web.source_questions)['records'] if x['card_id']==r['card_id'])
                self.toggle(fresh,False)
            self.assertEqual(before,self.snap(r['card_id']),r['before']['keyword'])
    def test_http_csrf_and_real_apply_round_trip(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),web.Handler)
        server.root=self.root;server.csrf=secrets.token_urlsafe(32)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        host=f'127.0.0.1:{server.server_port}'
        def request(method,path,body=None,headers=None):
            conn=http.client.HTTPConnection(host)
            try:
                conn.request(method,path,body=body,headers=headers or {})
                response=conn.getresponse();return response.status,json.loads(response.read())
            finally:conn.close()
        try:
            r=self.record();before=self.snap(r['card_id'])
            body=json.dumps({'card_id':r['card_id'],'enabled':True,'etag':r['etag'],'proposal_signature':r['proposal_signature']})
            status,_=request('POST','/api/proposals/adopt',body,{'Content-Type':'application/json'})
            self.assertEqual(status,403);self.assertEqual(before,self.snap(r['card_id']))
            headers={'Content-Type':'application/json','Origin':'http://'+host,'X-Historyk-CSRF':server.csrf}
            bad=dict(headers,Origin='https://attacker.invalid')
            self.assertEqual(request('POST','/api/proposals/adopt',body,bad)[0],403)
            status,p=request('GET','/api/proposals');self.assertEqual(status,200);self.assertEqual(len(p['records']),225)
            status,p=request('POST','/api/proposals/adopt',body,headers);self.assertEqual(status,200);self.assertTrue(p['adopted'])
            r=self.record();body=json.dumps({'card_id':r['card_id'],'enabled':False,'etag':r['etag'],'proposal_signature':r['proposal_signature']})
            status,p=request('POST','/api/proposals/adopt',body,headers);self.assertEqual(status,200);self.assertFalse(p['adopted'])
            self.assertEqual(before,self.snap(r['card_id']))
        finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()
