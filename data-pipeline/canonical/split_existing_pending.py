"""Finish two previously documented source-split follow-ups."""
import json
import split_batch02 as batch

batch.LABEL='기존 재검토 마무리'
batch.AUDIT=batch.REPORT/'EXISTING_PENDING_SNAPSHOT_2026-10-08.json'
batch.OUTPUT=batch.REPORT/'EXISTING_PENDING_FINISHED_2026-10-08.json'
batch.SPLITS={
 '0b0e8825adef':(
  dict(question='12목을 설치하고 지방관을 파견한 고려의 왕은?'),
  ['7611201'],
  dict(keyword='12목 경학박사 파견',act=None,type='사건',type_sub='활동',date='987',
       question='유학 교육을 위해 지방 12목에 경학박사를 처음 파견한 고려의 왕은?'),
  '12목 설치와 지방관 파견은 983년, 경학박사 파견은 987년으로 행위가 다르다. 학관 파견 선택지만 분리하여 두 카드의 왕 답은 성종으로 유지했다.'),
 'b452fdfee5ae':(
  dict(act='설립',question='1924년 경성 제국 대학이 설립된 일제의 통치 시기는?'),
  ['6137101','6338201','7434201','7535201'],
  dict(keyword='경성 제국 대학 재학·강의',act=None,type='설명',type_sub=None,sub='시대',date=None,
       answer='일제강점기',question='경성 제국 대학이라는 이름의 학교에서 재학·강의하던 큰 시대는?'),
  '설립·개교는 문화통치기이다. 1924~1945년에 이어진 재학·강의는 학교 명칭만으로 문화통치기와 민족말살통치기를 구분하지 못하므로 일제강점기라는 큰 시기로 분리했다. 7535201은 문항의 1925년 맥락에서 더 좁힐 수 있으나 학교 활동 일반 카드에는 그 연도를 몰래 부여하지 않는다.'),
}

if __name__=='__main__':
 if batch.OUTPUT.exists():raise RuntimeError('중복 적용 금지')
 with batch.store.connect(batch.ROOT) as db:
  records=[]
  for cid in batch.SPLITS:
   records.append(dict(card_id=cid,after=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()),
      sources=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))]))
 batch.AUDIT.write_text(json.dumps(dict(records=records),ensure_ascii=False,indent=2)+'\n')
 batch.main()
 report=batch.OUTPUT.with_suffix('.md')
 report.write_text(report.read_text()+'\n## 역사적 사실 확인\n\n- https://encykorea.aks.ac.kr/Article/E0002583\n- https://db.history.go.kr/id/kr_074r_0010_0020_0010\n')
