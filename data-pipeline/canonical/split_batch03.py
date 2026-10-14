"""Separate specific reforms from generic land-allocation descriptions."""
import split_batch02 as batch

batch.LABEL='3차'
batch.AUDIT=batch.REPORT/'RISK_BATCH03_REVIEW_2026-10-08.json'
batch.OUTPUT=batch.REPORT/'RISK_BATCH03_SPLIT_2026-10-08.json'
batch.SPLITS={
 'ea166e7529b7':(
  dict(question='시정 전시과를 처음 제정한 고려의 왕은?'),
  ['6210501'],
  dict(keyword='전시과 제도 마련',act=None,type='설명',type_sub=None,req='해당 시대',sub='시대',
       answer='고려 전기',date=None,question='전시과를 마련하여 관리에게 토지를 지급하던 고려의 큰 시기는?'),
  '최초 제정이라는 구체적인 사료는 경종으로 유지한다. 최초라는 제한이 없는 전시과 마련·지급 선택지는 고려 전기의 제도로 분리하여 다른 왕의 개정 가능성을 배제하지 않는다.'),
 'b89a6bfb49eb':(
  dict(question='1000년 전시과를 개정한 고려의 왕은?'),
  ['7411501'],
  dict(keyword='등급에 따라 전지·시지 지급',act=None,type='설명',type_sub=None,req='해당 제도/기구',sub='제도',
       answer='전시과',date=None,question='관리에게 등급에 따라 전지와 시지를 지급한 고려의 토지 제도는?'),
  '개정 전시과 사료는 목종으로 유지한다. 전지·시지 차등 지급이라는 일반 설명은 제도 이름인 전시과를 유추하는 카드로 분리하여 경종·문종 때의 시행도 잘못 배제하지 않는다.'),
}

if __name__=='__main__':batch.main()
