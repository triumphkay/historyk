"""Source-scoped consolidation regression tests; no operational files are used."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from card_consolidation import FIELDS, consolidate, identity


class ConsolidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'analysis').mkdir()
        (self.root / 'sources/original').mkdir(parents=True)

    def row(self, keyword='협정', maps='1 2', **patch):
        return dict({'고유넘버': 'K0001', '키워드': keyword, '행위': '',
                     '타입': '제도>조약', '요구조건': '해당 시대/국가',
                     '세부': '-', '정답': '정부 A', '연월일': '',
                     '매핑 ID': maps, '출제형태': '텍스트만', '이미지': '',
                     '학습제외': '', '학습등급': '필수'}, **patch)

    def setup_files(self, rows, wrong, rules):
        for name, data in [('all.csv', rows), ('all_wrong.csv', wrong)]:
            with (self.root / 'sources/original' / name).open('w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=list(self.row()))
                w.writeheader()
                w.writerows(data)
        (self.root / 'analysis/card_consolidation.json').write_text(json.dumps({'rules': rules}))

    def read(self, name='all.csv'):
        with (self.root / 'sources/original' / name).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def snapshot(self):
        return [(self.root / 'sources/original' / n).read_bytes() for n in ('all.csv', 'all_wrong.csv')]

    def rule(self, before, maps, **after):
        fields = {k: before[k] for k in FIELDS}
        fields.update(after)
        return {'identities': [identity(before)], 'maps': maps, 'after': fields}

    def test_split_keeps_new_sources_and_other_clues(self):
        row = self.row(maps='1 2 3')
        other = self.row('별개 단서', maps='1', 고유넘버='K0002')
        self.setup_files([row, other], [], [
            self.rule(row, ['1'], 행위='체결'),
            self.rule(row, ['2'], 행위='비준', 정답='정부 B')])
        consolidate(self.root)
        rows = self.read()
        self.assertEqual(len(rows), 4)
        self.assertEqual(len({r['고유넘버'] for r in rows}), 4)
        self.assertIn(other, rows)
        self.assertEqual({r['행위']: r['매핑 ID'] for r in rows if r['키워드'] == '협정'},
                         {'체결': '1', '비준': '2', '': '3'})
        first = self.snapshot()
        consolidate(self.root)
        self.assertEqual(first, self.snapshot())

    def test_merge_retains_image_across_decks(self):
        text = self.row('진묘수', maps='1')
        photo = self.row('석수', maps='2', 고유넘버='W0001', 이미지='stone.png', 출제형태='이미지만')
        self.setup_files([text], [photo], [self.rule(photo, ['2'], 키워드='진묘수')])
        consolidate(self.root)
        for name in ('all.csv', 'all_wrong.csv'):
            r = self.read(name)[0]
            self.assertEqual(r['이미지'], 'stone.png')
            self.assertEqual(r['출제형태'], '둘 다')

    def test_conflict_does_not_write_either_deck(self):
        a = self.row('대상', maps='1', 이미지='a.png')
        b = self.row('이름', maps='2', 이미지='b.png', 고유넘버='W0001')
        self.setup_files([a], [b], [self.rule(b, ['2'], 키워드='대상')])
        before = self.snapshot()
        with self.assertRaises(ValueError):
            consolidate(self.root)
        self.assertEqual(before, self.snapshot())


if __name__ == '__main__':
    unittest.main()
