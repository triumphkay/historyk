"""검토 상태·메모 저장 경로 검사. 실제 카드 최종본은 건드리지 않고 임시 복사본에서만 돌린다."""
import json, shutil, sqlite3, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'canonical'))
import store as master
import review_store


class ReviewStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'pipeline'
        (self.root / 'canonical').mkdir(parents=True)
        shutil.copyfile(ROOT / 'canonical/cards.sqlite3', self.root / 'canonical/cards.sqlite3')
        with sqlite3.connect(f'file:{self.root}/canonical/cards.sqlite3?mode=ro', uri=True) as db:
            self.cid = db.execute('select card_id from cards order by card_id limit 1').fetchone()[0]
            self.before = db.execute('select * from cards where card_id=?', (self.cid,)).fetchone()

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        with sqlite3.connect(f'file:{self.root}/canonical/cards.sqlite3?mode=ro', uri=True) as db:
            db.row_factory = sqlite3.Row
            return (json.loads(db.execute('select payload from reviews where card_id=?', (self.cid,)).fetchone()[0]),
                    db.execute('select * from cards where card_id=?', (self.cid,)).fetchone())

    def test_saves_status_note_and_history(self):
        rev = master.revision(self.root)
        out = review_store.set_review(self.root, self.cid, '보류', '원문 확인 필요', rev)
        self.assertEqual(out['status'], '보류')
        self.assertEqual(out['revision'], str(int(rev) + 1))
        entry, _ = self.read()
        self.assertEqual((entry['status'], entry['note']), ('보류', '원문 확인 필요'))
        self.assertEqual(entry['history'][-1]['operation'], 'set_review')

    def test_card_and_distractors_untouched(self):
        with sqlite3.connect(f'file:{self.root}/canonical/cards.sqlite3?mode=ro', uri=True) as db:
            opts = db.execute('select count(*) from distractors where card_id=?', (self.cid,)).fetchone()[0]
        review_store.set_review(self.root, self.cid, '확인 완료', '', master.revision(self.root))
        _, after = self.read()
        self.assertEqual(tuple(after), tuple(self.before))
        with sqlite3.connect(f'file:{self.root}/canonical/cards.sqlite3?mode=ro', uri=True) as db:
            self.assertEqual(db.execute('select count(*) from distractors where card_id=?', (self.cid,)).fetchone()[0], opts)

    def test_stale_revision_rejected(self):
        rev = master.revision(self.root)
        review_store.set_review(self.root, self.cid, '보류', '', rev)
        with self.assertRaises(ValueError):
            review_store.set_review(self.root, self.cid, '확인 완료', '', rev)

    def test_unknown_status_and_card_rejected(self):
        with self.assertRaises(ValueError):
            review_store.set_review(self.root, self.cid, '아무거나', '', master.revision(self.root))
        with self.assertRaises(ValueError):
            review_store.set_review(self.root, 'f' * 12, '보류', '', master.revision(self.root))

    def test_long_note_rejected(self):
        with self.assertRaises(ValueError):
            review_store.set_review(self.root, self.cid, '보류', 'x' * 5001, master.revision(self.root))

    def test_hold_is_an_allowed_status_for_card_edits_too(self):
        self.assertIn('보류', master.STATUSES)

    def test_export_not_required(self):
        """상태 저장은 CSV·앱 DB 를 건드리지 않는다 — 배포 파일이 없어도 성공해야 한다."""
        review_store.set_review(self.root, self.cid, '보류', '', master.revision(self.root))
        self.assertFalse((self.root / 'sources/original/all.csv').exists())


if __name__ == '__main__':
    unittest.main()
