# 구현 현황 및 검증 계획: URL 단축기

## 구현 순서 및 완료 현황

각 모듈은 관련 테스트로 동작을 확인하며 구현했다. 현재 구현과 검증 내용은 다음과 같다.

1. **Base62 및 Separate Chaining — 완료**
   - `src/base62.py`의 `encode(n)`·`decode(s)`와 `tests/test_base62.py`의 경계·왕복 테스트를 유지한다.
   - `src/hash_table.py`의 `HashTable`은 호너 해시, 초기 용량 8, 적재율 0.75 초과 시 두 배 확장 및 재해싱을 사용한다. `tests/test_hash_table.py`에서 삽입·조회·갱신·충돌·삭제·확장을 검증한다.
2. **Linear Probing — 완료**
   - 별도 `LinearProbingHashTable`을 추가했다. 기존 `HashTable`과 주요 조회·삽입·삭제 인터페이스를 공유한다.
   - 충돌 시 선형 순회와 순환 탐색을 수행하고, 삭제는 tombstone으로 표시한다. tombstone 뒤의 동일 키 여부를 먼저 확인해 중복 저장을 막는다.
   - 기본 동작은 적재율 0.75 초과 시 용량을 두 배로 확장한다. 실험용으로 `initial_capacity`와 `auto_resize=False`를 제공하며 고정 용량 포화 시 `OverflowError`를 발생시킨다.
   - `tests/test_linear_probing.py`에서 일반 연산, 충돌·순환, tombstone 삭제/재사용, 없는 키, 자동 확장·데이터 보존, 고정 용량 포화를 검증한다.
3. **URL 단축기 전략 선택 — 완료**
   - `URLShortener(strategy="chaining")`을 기본으로 유지하고 `strategy="linear_probing"`을 추가했다. 선택한 구조를 URL→코드 및 코드→URL 테이블 양쪽에 적용한다. 미지원 값은 `ValueError`로 거부한다.
   - `tests/test_shortener.py`에서 두 전략의 단축·복원 결과 일치, 기본값, 미지원 전략과 기존 URL 검증·중복 처리를 검증한다.
4. **웹 서버 및 시각화 — 완료**
   - `src/server.py`는 `--strategy chaining|linear_probing`을 제공하고 기본값을 Separate Chaining으로 유지한다.
   - `/table`은 Separate Chaining의 기존 버킷·연결 리스트 화면을 유지한다. Linear Probing에서는 슬롯 상태, 키/값, 홈 인덱스, 실제 검사 경로와 tombstone을 표시한다. HTML 사용자 데이터는 escape 처리한다.
   - `tests/test_server.py`에서 기본 CLI 선택과 Linear Probing 선택, 표 렌더링·충돌 경로·tombstone·escaping을 테스트한다. 기존 폼, API, 리다이렉션 테스트도 유지한다.
5. **성능 비교 실험 — 완료**
   - 기존 `experiments/probe_experiment.py`와 `make experiment`은 Separate Chaining 단독 실험으로 유지한다.
   - `experiments/compare_probing.py`는 용량 4093, 시드 2026, 적재율 0.1~0.9, 각 유형별 10,000회 조회로 두 구현을 같은 키·쿼리 데이터에서 비교한다. 선형 탐지는 자동 확장을 비활성화하고, 체이닝은 실험용 서브클래스로 용량을 고정한다.
   - `experiments/comparison_results.csv`에는 적재율·구현·탐색 유형·이론값·실측값·측정 단위 등을 저장한다. `experiments/comparison.svg`는 성공/실패 탐색을 별도 패널로 표시한다.
   - 검증 시 같은 실험을 반복 실행해 CSV와 SVG 체크섬이 동일했다. α=0.9에서 체이닝의 성공/실패 평균 노드 방문은 약 1.448/0.898, 선형 탐지의 평균 슬롯 검사는 약 4.436/41.873이었다. 이 결과는 해당 시드·키/쿼리 집합의 측정값이며 일반적인 실행 시간 측정은 아니다.
6. **Makefile 및 문서 — 완료**
   - `make compare`와 `make serve STRATEGY=...`를 추가하고 기본 전략을 `chaining`으로 유지했다. 명세와 구현 완료 현황도 갱신했다.
   - 2쪽 이내 PDF 보고서는 비교 CSV/SVG와 실험 가정·해석을 사용해 최종 편집 및 PDF 내보내기가 필요하다.

## 모듈별 역할

| 경로 | 역할 |
| --- | --- |
| `src/base62.py` | 0 이상의 정수와 명세의 base62 문자열을 서로 변환한다. |
| `src/hash_table.py` | 호너 해시 기반 Separate Chaining 및 Linear Probing을 제공하고, 삽입·조회·갱신·삭제·확장을 처리한다. |
| `src/shortener.py` | URL 검증, 순차 ID 발급, 중복 URL 처리, 선택된 두 방향 해시 테이블 관리, 코드 확장 기능을 제공한다. |
| `src/server.py` | 전략을 선택해 HTTP 요청을 처리하고, 단축 결과 JSON·리다이렉션·자료구조별 `/table` 시각화를 제공한다. |
| `experiments/probe_experiment.py` | Separate Chaining의 탐색 비용을 기존 적재율 구간에서 이론값과 비교한다. |
| `experiments/compare_probing.py` | 두 구현을 같은 조건에서 성공/실패 탐색 비용으로 비교하고 CSV/SVG를 생성한다. |
| `Makefile` | 테스트, 서버, 기존 실험, 비교 실험 및 캐시 정리 명령을 제공한다. |

## 테스트 계획

- `tests/test_base62.py`: 0, 알파벳 경계, 여러 자리 및 큰 정수의 인코딩·디코딩 왕복; 음수; 문자열이 아닌 값; 빈 문자열; 잘못된 문자.
- `tests/test_hash_table.py`, `tests/test_linear_probing.py`: 두 테이블의 인터페이스 및 예외, 충돌, 삭제, 크기 변경, 확장, 순환 탐색, tombstone, 고정 용량 포화.
- `tests/test_shortener.py`: ID 기반 base62 코드 생성; 동일 URL 재요청 시 동일 코드; 두 전략의 동일 결과 및 기본 전략; URL 검증; 잘못되거나 등록되지 않은 코드 및 미지원 전략 처리.
- `tests/test_server.py`: 성공 시 HTTP 201과 JSON 필드; 단축 코드 경로의 HTTP 302 리다이렉트; 잘못된 JSON·필수 필드 누락·잘못된 URL의 HTTP 400; 미등록 코드의 HTTP 404; CLI 전략 선택; 두 `/table` 레이아웃 및 escaping.
- 최신 전체 테스트 실행 결과: `python3 -m unittest discover -s tests -v`에 해당하는 전체 테스트 38개 통과. Makefile 수정 후 다시 전체 테스트로 회귀를 확인한다.

## 탐색 비용 비교의 해석

Separate Chaining은 노드 방문 수, Linear Probing은 검사 슬롯 수를 기록한다. 실패한 선형 탐색에서 마지막 빈 슬롯을 검사 횟수에 포함하므로, 두 값은 구조별 관례적 탐색 비용이지 동일한 CPU 작업량이나 벽시계 실행 시간은 아니다. 이론식은 균등 해시와 이상화된 키 분포에 대한 기대값/근사값이다. 실제 실험은 결정적 호너 해시와 유한한 고정 샘플을 사용하므로, 측정값은 이론식의 검증 가능한 절대 보장이 아니라 모델과 구현 간 차이를 보여준다.

## 저장 자료구조 제약

URL 및 코드의 저장·조회·중복 확인에는 직접 구현한 Separate Chaining 또는 Linear Probing 해시 테이블만 사용한다. 파이썬 `dict`, `set`, 내장 `hash()` 또는 해시값 기반 코드 생성을 사용하지 않는다. JSON 입출력 및 실험 결과 형식 처리는 표준 라이브러리를 사용하되, JSON 객체를 URL/코드 저장소로 사용하지 않는다.
