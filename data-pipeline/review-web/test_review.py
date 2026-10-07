"""Integration checks on temporary copies; production data is never written."""
import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import server

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for folder in ['sources/original', 'analysis/verified', 'hardcodes']:
            shutil.copytree(server.ROOT / folder, self.root / folder)
        (self.root / 'output').mkdir()
        (self.root / 'sources/images').mkdir(parents=True)
        for file in ['sources/images/IMAGE_MAP.csv','analysis/distractors.json','output/historyk.db']:
            shutil.copyfile(server.ROOT / file, self.root / file)
        questions = server.ROOT / 'analysis/card_questions.json'
        if questions.exists():
            shutil.copyfile(questions, self.root / 'analysis/card_questions.json')
        self.review = server.Review(self.root)
        self.cards = self.review.catalog()['cards']
        self.card = next(c for c in self.cards if c['keyword']=='경주 사심관 임명' and '태조' in c['answer'])

    def tearDown(self):
        self.tmp.cleanup()

    def payload(self, detail, **changes):
        return {'card_id':detail['card']['card_id'],'revision':detail['revision'],
            'values':dict(detail['values'],**changes),'status':'확인 완료','note':'검증용 메모'}

    def test_save_replay_second_edit_and_restore(self):
        d = self.review.detail(self.card['card_id'])
        result = self.review.save(self.payload(d, 요구조건='주도/관련 인물'))
        d2 = self.review.detail(result['card_id'])
        self.assertEqual(d2['card']['req'], '주도/관련 인물')
        self.assertEqual(d2['edit']['status'], '확인 완료')
        self.assertEqual(len(d2['sources']),len(d['sources']))
        result2 = self.review.save(self.payload(d2, 키워드='경주 사심관'))
        d3 = self.review.detail(result2['card_id'])
        for name in ['all.csv','all_wrong.csv']:
            shutil.copyfile(server.ROOT / 'sources/original' / name, self.root / 'sources/original' / name)
        entries = server.read_store(self.root)['entries']
        server.apply_edits(self.root, entries)
        first = (self.root / 'sources/original/all_wrong.csv').read_bytes()
        server.apply_edits(self.root, entries)
        self.assertEqual(first,(self.root / 'sources/original/all_wrong.csv').read_bytes())
        d3 = self.review.detail(result2['card_id'])
        self.review.save(self.payload(d3, **d['values']))
        self.assertEqual(self.review.detail(self.card['card_id'])['values'],d['values'])

    def test_stale_write_and_duplicate_rejected(self):
        d = self.review.detail(self.card['card_id'])
        self.review.save(self.payload(d))
        with self.assertRaisesRegex(ValueError, '다른 화면'):
            self.review.save(self.payload(d))
        other = self.review.detail(next(c for c in self.cards if c['card_id']!=self.card['card_id'])['card_id'])
        d = self.review.detail(self.card['card_id'])
        with self.assertRaisesRegex(ValueError, '이미 있습니다'):
            self.review.save(self.payload(d, **other['values']))

    def test_failed_build_keeps_every_live_file(self):
        d = self.review.detail(self.card['card_id'])
        before = server.revision(self.root)
        with patch.object(server.subprocess, 'run', side_effect=RuntimeError('build failed')):
            with self.assertRaisesRegex(RuntimeError,'build failed'):
                self.review.save(self.payload(d, 키워드='실패 테스트'))
        self.assertEqual(before,server.revision(self.root))

    def test_status_only_does_not_rebuild_or_modify_cards(self):
        d = self.review.detail(self.card['card_id'])
        before = (self.root / 'output/historyk.db').read_bytes()
        with patch.object(server.subprocess,'run', side_effect=AssertionError('unneeded rebuild')):
            self.review.save(self.payload(d))
        self.assertEqual(before,(self.root / 'output/historyk.db').read_bytes())
        self.assertEqual(self.review.detail(self.card['card_id'])['edit']['status'],'확인 완료')

    def test_web_rebuild_preserves_specific_question_and_new_actions(self):
        self.assertIn('비준', server.ACTS)
        self.assertIn('수상', server.ACTS)
        target = next(c for c in self.cards if c['keyword'] == '소 주민 차별')
        question = self.review.detail(target['card_id'])['card']['question']
        self.assertEqual(question, '이 차별에 저항하여 일어난 사건은?')
        d = self.review.detail(self.card['card_id'])
        self.review.save(self.payload(d, 키워드='경주 사심관 임명 검증'))
        self.assertEqual(self.review.detail(target['card_id'])['card']['question'], question)

    def test_cleared_note_is_kept_in_history(self):
        d = self.review.detail(self.card['card_id'])
        first = self.review.save(self.payload(d))
        d2 = self.review.detail(first['card_id'])
        payload = self.payload(d2)
        payload['note'] = ''
        self.review.save(payload)
        edit = self.review.detail(first['card_id'])['edit']
        self.assertEqual(edit['note'], '')
        self.assertEqual(edit['history'][-1]['note'], '검증용 메모')

    def test_shared_decks_updated_without_touching_other_cards(self):
        c = next(c for c in self.cards if c['in_answer_deck'] and c['in_wrong_pool'] and c['keyword']!='[사진]')
        d = self.review.detail(c['card_id'])
        changed = d['values']['키워드'] + ' 검토 테스트'
        self.review.save(self.payload(d, 키워드=changed))
        for name in ['all.csv','all_wrong.csv']:
            with (self.root / 'sources/original' / name).open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(any(r['키워드']==changed for r in rows))
        self.assertEqual(len(self.cards),len(self.review.catalog()['cards']))

    def test_replay_detects_lost_source_and_does_not_write(self):
        d = self.review.detail(self.card['card_id'])
        entries = {'test':{'before':d['values'],'after':d['values'],'maps':['9999999']}}
        before = server.revision(self.root)
        with self.assertRaisesRegex(ValueError,'찾지 못한'):
            server.apply_edits(self.root,entries)
        self.assertEqual(before,server.revision(self.root))

    def test_photo_and_text_sharing_source_stay_separate(self):
        c = next(c for c in self.cards if c['keyword']=='[사진]')
        d = self.review.detail(c['card_id'])
        before = {}
        for name in ['all.csv','all_wrong.csv']:
            with (self.root / 'sources/original' / name).open(encoding='utf-8-sig') as f:
                before[name] = list(csv.DictReader(f))
        entries = {'photo': {'before':d['values'],'after':dict(d['values'],연월일='1234'),
            'maps':[s['map_id'] for s in d['sources']]}}
        server.apply_edits(self.root,entries)
        for name in before:
            with (self.root / 'sources/original' / name).open(encoding='utf-8-sig') as f:
                after = list(csv.DictReader(f))
            for old,new in zip(before[name],after):
                if server.identity(old)!=server.identity(d['values']):
                    self.assertEqual(old,new)

    def test_interrupted_commit_restores_backup_on_restart(self):
        target = self.root / 'sources/original/all.csv'
        before = target.read_bytes()
        backup = self.root / 'analysis/review_backups/test'
        (backup / 'sources/original').mkdir(parents=True)
        shutil.copyfile(target,backup / 'sources/original/all.csv')
        (backup / 'manifest.json').write_text(json.dumps({'sources/original/all.csv':True,'analysis/review_edits.json':False}))
        (self.root / 'analysis/review_pending.json').write_text(json.dumps({'backup':str(backup)}))
        target.write_text('interrupted')
        (self.root / 'analysis/review_edits.json').write_text('{}')
        server.Review(self.root)
        self.assertEqual(before,target.read_bytes())
        self.assertFalse((self.root / 'analysis/review_edits.json').exists())

if __name__ == '__main__':
    unittest.main()
