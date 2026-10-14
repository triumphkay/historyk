#!/bin/sh
# 카드 최종본에서 배포 파일만 내보낸다. 원문·분석으로 카드를 재생성하지 않는다.
set -e
exec python3 "$(dirname "$0")/../../canonical/store.py" export
