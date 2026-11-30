# 명세: URL 단축기

초안은 에이전트가 쓰고, **본인이 읽고 고칩니다.** 무엇을 고쳤는지는 이슈에 댓글로 남깁니다.
에이전트는 이 파일을 읽고 구현합니다. 여기 적지 않은 것은 에이전트가 마음대로 정합니다.

## 1. 무엇을 만드는가

긴 URL을 입력하면 짧은 base62 코드를 발급하고, 그 코드로 원래 URL에 접근할 수 있는 로컬 URL 단축 서비스다. 데이터 저장과 조회에는 직접 구현한 해시 테이블을 사용한다.

## 2. base62 인코딩

- `src/base62.py`의 `encode(n)`은 0 이상의 정수를 base62 문자열로 바꾼다.
- 숫자 기호의 순서는 `0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ`다. 따라서 `encode(0)`은 `"0"`이고, 음수 입력은 `ValueError`를 발생시킨다.
- `decode(s)`는 비어 있지 않고 위 알파벳만 포함하는 문자열을 정수로 되돌린다. 문자열이 아닌 입력, 빈 문자열이나 알파벳에 없는 문자가 있으면 `ValueError`를 발생시킨다.
- 모든 0 이상의 정수 `n`에 대해 `decode(encode(n)) == n`이어야 한다.

## 3. 해시 테이블

- 저장 자료구조는 직접 구현한 해시 테이블이며, Separate Chaining과 Linear Probing을 모두 제공한다. 기존 `HashTable`은 Separate Chaining으로 유지하고, Linear Probing은 별도의 `LinearProbingHashTable` 클래스로 구현한다.
- 키의 해시는 호너 방식으로 계산한다. 각 문자 코드값을 차례로 반영하여 `h = (31 * h + ord(문자)) % 버킷_수`로 누적한다.
- 두 구현은 `capacity`, `size`, `_index_for`, `put`, `get`, `delete` 주요 인터페이스를 제공한다. 키당 하나의 값을 보관하고 같은 키를 다시 넣으면 값을 갱신한다. 없는 키 조회·삭제는 `KeyError`로 구분한다.
- Separate Chaining은 각 버킷을 연결 리스트로 구성한다. 초기 버킷 수는 8이며 항목 수/버킷 수가 0.75를 초과하면 버킷 수를 두 배로 늘리고 모든 항목을 다시 해싱한다.
- Linear Probing은 충돌 시 다음 슬롯을 순서대로 검사하고 마지막 슬롯 다음에는 0번 슬롯으로 순환한다. 기본 용량은 8이며 적재율이 0.75를 초과하기 전에 용량을 두 배로 늘리고 항목을 다시 배치한다. 삭제한 슬롯은 tombstone으로 표시해 뒤에 있는 키의 검색 경로를 보존한다. tombstone을 재사용할 때는 탐색을 계속해 기존 키가 뒤쪽에 있는지 먼저 확인한다.
- Linear Probing은 `LinearProbingHashTable(initial_capacity=..., auto_resize=False)`로 자동 확장을 끄고 지정 용량을 고정할 수 있다. 고정 용량 테이블이 가득 찬 상태에서 새 키를 넣으면 무한 탐색하지 않고 `OverflowError`를 발생시킨다. 자동 확장이 활성화된 일반 동작은 0.75 초과 시 확장하므로 정상적으로 포화 상태에 도달하지 않는다.
- URL 및 코드의 저장·조회·중복 확인에는 Python `dict`, `set`, 내장 `hash()`를 사용하지 않는다. JSON 요청/응답을 읽고 쓰는 데 필요한 표준 라이브러리 객체는 저장소로 사용하지 않는 한 허용한다.

## 4. 단축기

- `URLShortener(strategy="chaining")`은 기존 동작과 호환되는 기본 설정이다. `strategy="linear_probing"`을 지정하면 URL→코드와 코드→URL 테이블 모두 Linear Probing을 사용한다. 허용되지 않은 전략은 `ValueError`로 거부한다.
- `shorten(url)`은 유효한 URL을 받아 base62 코드를 반환한다. 새 URL에는 1부터 시작하는 증가 정수 ID를 부여하고, 그 ID를 `encode()`해 코드로 사용한다.
- 같은 URL을 다시 단축하면 새 ID를 만들지 않고 처음 발급한 코드를 반환한다. URL 문자열은 입력된 그대로를 키로 사용한다.
- URL과 코드 양방향 조회를 위해 URL→코드와 코드→URL을 각각 직접 구현한 해시 테이블에 저장한다.
- 유효한 URL은 `http` 또는 `https` 스킴과 호스트명을 가져야 한다. 공백이거나 형식이 맞지 않는 URL은 거부한다.
- `expand(code)`는 저장된 코드를 원래 URL로 바꾼다. 형식이 잘못되었거나 존재하지 않는 코드는 `ValueError`를 발생시킨다.
- 저장은 프로세스 메모리에서만 유지하며, 서버를 재시작하면 초기화된다.

## 5. 웹 서버

- 서버는 `make serve`로 실행하며 기본 포트는 8000이다.
- 기본 전략은 Separate Chaining이다. `python3 -m src.server --strategy chaining` 또는 `python3 -m src.server --strategy linear_probing`으로 선택할 수 있고, `make serve STRATEGY=linear_probing`도 지원한다.
- `POST /api/shorten`은 JSON 본문 `{"url": "<원본 URL>"}`을 받는다. 성공하면 HTTP 201과 `{"code": "<코드>", "short_url": "http://localhost:8000/<코드>"}`를 JSON으로 반환한다.
- `GET /<코드>`는 해당 원본 URL로 HTTP 302 리다이렉트를 반환한다.
- `GET /table`은 선택된 자료구조의 상태를 시각화한다. Separate Chaining은 버킷·연결 리스트와 호너 해시 계산을 표시한다. Linear Probing은 슬롯 인덱스, 빈/저장/tombstone 상태, 키와 값, 키의 홈 인덱스 및 홈에서 저장 슬롯까지 실제로 검사하는 슬롯 경로를 표시한다.
- HTML에 표시하는 URL 및 다른 사용자 입력은 HTML escape 처리한다.
- 잘못된 JSON, 누락된 URL, 잘못된 URL 또는 코드 형식에는 HTTP 400을 반환한다. 등록되지 않은 코드는 HTTP 404를 반환한다.
- 요청 경로와 무관한 서버 오류는 성공 응답으로 위장하지 않고 적절한 5xx 상태 코드로 응답한다.

## 6. 경계 사례

- base62: 0, 1, 61, 62, 여러 자리 수, 큰 정수의 인코딩 및 왕복 변환
- base62: 음수 인코딩, 빈 문자열 디코딩, 잘못된 알파벳 문자의 거부
- 해시 테이블: 빈 테이블 조회, 같은 키 갱신, 충돌한 키들의 독립 조회, 삭제 후 조회, 크기 확장 후 기존 항목 조회
- Linear Probing: 마지막 슬롯에서 0번 슬롯으로의 순환, 충돌 경로 중간 항목 삭제 후 뒤쪽 키 조회, tombstone 재사용 시 중복 방지, 고정 용량 포화 시 종료와 `OverflowError`, 적재율 0.75 초과 시 확장
- 단축기: 같은 URL의 반복 단축, 서로 다른 URL의 코드 구분, 잘못된 URL, 등록되지 않은 코드
- URL 검증: `http`/`https`, 호스트명 누락, 공백, 지원하지 않는 스킴
- 서버: 유효한 단축 요청과 리다이렉트, 잘못된 JSON/요청 본문, 잘못된 코드와 없는 코드의 서로 다른 상태 코드

## 7. 탐색 비용 비교 실험

- `make compare`는 `experiments/compare_probing.py`를 실행해 `experiments/comparison_results.csv`와 `experiments/comparison.svg`를 생성한다. 기존 `make experiment`의 Separate Chaining 단독 실험은 유지한다.
- 비교 실험은 용량 4093을 고정하고 적재율 0.1~0.9를 0.1 간격으로 측정한다. Linear Probing은 자동 확장을 끄고, Separate Chaining은 실험용 테이블에서 재확장을 막는다. 각 적재율에서 두 구현은 같은 키 집합과 같은 성공/실패 조회 목록을 사용한다. 난수 시드는 2026이며 탐색 유형 및 적재율별 조회는 각각 10,000회다. 실제 적재율은 정수 항목 수 반올림의 영향을 받으므로 CSV에 목표·실제 적재율을 모두 기록한다.
- 비용 단위는 Separate Chaining의 방문 노드 수(`node_visits`)와 Linear Probing의 검사 슬롯 수(`slot_probes`)다. 실패한 Linear Probing 탐색은 종료 조건으로 확인한 마지막 빈 슬롯도 슬롯 검사에 포함한다. 따라서 그래프는 같은 횟수 단위의 관례적 탐색 비용을 비교하지만, 두 자료구조의 물리적 작업량이나 실행 시간을 직접 동일시하지 않는다.
- 이론값은 균등 해시와 통상적인 분석 가정을 둔 기대값/근사값이다. Separate Chaining은 성공 탐색 `1 + α/2`, 실패 탐색 `α`를 사용한다. Linear Probing은 고전적인 근사식으로 성공 탐색 `½(1 + 1/(1-α))`, 실패 탐색 `½(1 + 1/(1-α)²)`를 사용한다. 이 식들은 무작위·균등한 해시 주소와 이상화된 키 분포를 가정하며, 실제 구현은 결정적 호너 해시와 유한한 고정 키/쿼리 집합을 사용한다. 측정값은 이론식과 일치해야 하는 보장이 아니라 가정의 영향을 비교하는 값이다.
- SVG는 성공 탐색과 실패 탐색을 각각 별도 패널로 표시하고, 각 패널에서 두 구현의 이론값과 실측값을 구분한다. 단위가 서로 다르므로 축의 탐색 비용은 각 패널 안에서 해석한다.
