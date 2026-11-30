# K-FinGuide 백엔드

## 팀 설정으로 연결 확인하기

IntelliJ에서 이 폴더를 열고 PowerShell을 실행합니다. 처음에는 아래 설치 명령을 실행합니다.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
& $py -m unittest discover -s tests -v
& $py -m modules.check_http --mode demo --in-process-demo
& $py -m modules.check_http --mode demo --version B --in-process-demo
```

팀 설정은 `.env.example`에 있습니다. 실제 키는 로컬 `.env`에만 입력합니다. 팀의 `SEARCH_*` 및 `TRANSLATOR_*` 변수와 기존 `AZURE_*` 이름을 모두 지원하며 둘 다 채웠으면 기존 이름이 우선입니다. Translator의 팀 엔드포인트에는 기본 주소를 넣고, 사용자 지정 경로에는 기존 `AZURE_TRANSLATOR_URL`로 완전한 번역 URL을 지정합니다. OpenAI 엔드포인트는 리소스의 기본 HTTPS 주소입니다. API 버전이 비어 있으면 v1을 사용합니다.

1. `python -m modules.check_azure`는 설정 유무를 확인합니다. `python -m modules.check_azure --live`는 구성된 서비스별로 번역, 기존 인덱스 조회, JSON 생성, 근거 검사를 한 번씩 요청합니다. 조회용 Search 키를 사용합니다. 검색 점검은 계좌 개설 질문으로 필수 메타데이터가 있는 청크를 찾습니다. 공식 출처 여부는 팀의 승인된 문서 목록과 대조해야 합니다.
2. 네 서비스가 모두 PASS이면 `.env`에 `KFG_MODE=azure`, 32자 이상의 임의 `KFG_SECRET_KEY`, `SERVICE_VERSION=A`를 설정합니다. 로컬 HTTP 실습 중에는 `KFG_COOKIE_SECURE=0`을 지정합니다. 설정 변경 후 서버를 다시 시작합니다.
3. 서버 실행 후 두 번째 터미널에서 `.\.venv\Scripts\python.exe -m modules.check_http --mode azure`로 한·영·중 답변과 단일·복합·범위 밖 질문, 같은 세션의 내역과 요약 카드를 확인합니다. 출력된 사실·수치와 URL·기준일을 실제 원문과 대조합니다.
4. A 확인 후 `KFG_CLASSIFIER_MODULE`에 팀 모델을 불러오는 파이썬 모듈 경로를 넣고 재시작합니다. `classify(korean_question)`는 `label`, `confidence`, `keywords`를 담은 객체 목록을 반환해야 합니다. 같은 명령에 `--version B`를 붙여 비교합니다. 요청 본문에 버전을 지정하면 `SERVICE_VERSION`보다 우선합니다.

현재 검색은 키워드 검색입니다. 임베딩 배포와 Storage 변수는 이번 채팅 경로에서 사용하지 않습니다. 팀 프론트엔드의 개발 프록시는 `/api`를 Flask로 전달하고, 브라우저는 상대 경로를 사용해 세션 쿠키를 유지해야 합니다.

7팀 Flask 백엔드와 프론트엔드·Azure·ML 통합 계약입니다. 기본 실행 모드는 `demo`입니다. 데모는 합성 문서와 고정 응답으로 연결을 검증합니다.

## 1. 질문 API와 프론트엔드 연결

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m waitress --listen=127.0.0.1:8000 --call app:create_app
```

```powershell
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s -c cookies.txt -H "Content-Type: application/json" --data-raw '{"question":"What do I need for account opening?","language":"en","version":"A"}' http://127.0.0.1:8000/api/chat
curl.exe -s -b cookies.txt -X POST http://127.0.0.1:8000/api/summary-card
```

프론트엔드는 같은 오리진에서 `fetch('/api/chat', ...)`로 호출하고 쿠키를 유지합니다. 개발 서버가 별도라면 프론트엔드 개발 프록시를 사용합니다. 관리자 API는 서버에서 `Authorization: Bearer <token>`을 붙여 호출합니다. 관리자 토큰은 브라우저 번들에 포함하지 않습니다.

| 메서드와 경로 | 요청과 응답 |
| --- | --- |
| `GET /health` | 프로세스 상태, 모드, 버전 B 활성 여부 |
| `GET /api/languages` | 화면에서 선택할 언어 코드 목록 |
| `POST /api/chat` | `question` 필수. `language` 생략 시 자동 감지. `version` 기본값 A |
| `GET /api/history` | 쿠키 세션의 최근 50개 문답 |
| `POST /api/summary-card` | 최근 5개 문답 중 근거가 확인된 문답을 사용. `ko`와 사용자 언어별 `purpose`, `documents`, `questions` 배열 |
| `POST /api/reports` | 현재 세션의 `answer_id`, `detail`. 성공 시 201 |
| `GET /api/admin/reports` | 최근 신고와 관련 답변 |
| `PATCH /api/admin/reports/<id>` | `status`는 `open`, `reviewing`, `resolved` |
| `GET /api/admin/logs` | 처리 상태, 단계, 외부 서비스 응답 코드, 지연시간 |
| `GET /api/content/<kind>?language=ko` | `arrival-guide`, `account-use`, `remittance-comparison` |

`/api/chat`은 `id`, `mode`, `version`, `language`, `detected_language`, `answer`, `claims`, `sources`, `classification`, `disclaimer`, `latency_ms`를 반환합니다. `claims[].source_ids`를 `sources[].id`에 연결해 근거를 표시합니다. 출처에는 `title`, `url`, ISO 날짜 `collected_at`, `bank`, `category`, `document_id`가 들어옵니다.

- HTTP 200의 `status`는 `answered`, `no_evidence`, `out_of_scope`, `needs_clarification` 중 하나입니다. 모두 `answer`를 표시합니다.
- HTTP 400은 입력 오류, 401은 관리자 인증 필요, 409는 요약할 답변 부족, 503은 의존 서비스 장애를 뜻합니다. 응답의 `error.code`, `error.message`를 사용합니다.
- 처리 로그에는 요청 본문을 저장하지 않습니다. 대화와 신고에는 마스킹 후 텍스트만 저장합니다. 마스킹은 패턴 기반으로, 배포 전에 팀 테스트셋으로 오탐과 누락을 확인합니다.

## 2. RAG 자료와 Azure 연결

1. 팀이 검토한 한국어 PDF 또는 UTF-8 TXT 파일과 JSON 목록을 준비합니다. 목록의 각 항목에 `file`(목록 파일 기준 상대 경로), `document_id`, `title`, `url`(공식 원문 HTTPS URL), `collected_at`(YYYY-MM-DD), `category`(`account`, `savings`, `remittance`), 선택 사항 `bank`를 넣습니다. 스캔 PDF는 OCR된 텍스트가 필요합니다. Blob·인덱서 사용 시에도 이 필드 이름을 맞춥니다.
2. `flask --app app publish-index manifest.json --new-index kfg-20261129 --dry-run`으로 정제, 분할과 메타데이터를 검증합니다. 검토가 끝나면 작업 환경에 `AZURE_SEARCH_ENDPOINT`와 `AZURE_SEARCH_ADMIN_KEY`를 설정하고 `--dry-run`을 빼서 새 인덱스를 올립니다. 문서 등록·수정·제외는 목록과 원문을 편집해 새 인덱스를 만드는 방식입니다. 새 인덱스를 조회해 확인한 뒤 `AZURE_SEARCH_INDEX`를 전환하며, 이전 이름으로 복원할 수 있습니다.
3. `.env.example`을 `.env`로 복사한 뒤 Azure 연결값을 입력하고 `KFG_MODE=azure`로 시작합니다. 검색 API에는 조회 키를 사용합니다. OpenAI에는 JSON 응답을 지원하는 배포 이름을 입력합니다. Content Safety는 Groundedness 지원 리전이 필요합니다. 실 Azure를 로컬 HTTP에서 점검하는 동안에만 `KFG_COOKIE_SECURE=0`을 지정합니다.
4. 버전 A에서 한국어·영어·중국어 질문으로 원문 언어 답변, 동일 핵심 사실, 출처, 수집일을 확인합니다. 확인 순서는 **Flask 검증·마스킹 → Translator로 감지 및 한국어 변환 → Search → OpenAI → 사실별 Content Safety 검사 → 응답·세션 저장**입니다. 근거 없음, 유효하지 않은 인용과 검사 실패는 답변 유보로 처리하고 외부 오류는 503을 반환합니다.
5. Content Safety의 영어 지원에 맞춰 인용 청크와 사실을 영어로 변환해 검사합니다. 원문·번역에 포함된 금리나 한도 등의 수치 보존과 다국어 일관성을 팀 자료로 검증해야 합니다. 이 Azure 기능의 종료 예정일은 2027-04-30입니다. [Microsoft Groundedness 문서](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/quickstart-groundedness)

## 3. ML 모듈과 버전 B 연결

`KFG_CLASSIFIER_MODULE`에 팀 모듈의 import 경로를 설정합니다. `classify(question_ko)`는 JSON으로 표현할 수 있는 `[{"label":"account","confidence":0.94,"keywords":["계좌","개설"]}]` 형태를 반환합니다. 복합 질문이면 금융 라벨을 여러 개 반환합니다. 신뢰도 0.8 이상인 금융 라벨마다 검색하고 근거를 확인합니다. 금융 라벨이 없으면 `other` 0.8 이상은 범위 밖, 그 외에는 추가 설명을 요청합니다. 버전 A는 같은 입력과 검색 인덱스로 분류 없이 실행됩니다.

## 4. 검증과 배포

| 점검 | 로컬 재현 | 실연동 확인 |
| --- | --- | --- |
| TC-01 중국어 응답·출처·수집일 | 합성 문서로 자동 검사 | 실제 Azure 및 팀 문서 필요 |
| TC-02 언어 간 핵심 정보 일치 | 한·영·중에 동일 문서와 핵심 사실 검사 | 금리·준비물 등 실제 사실 수동 대조 필요 |
| TC-03 외부 호출 전 마스킹 | 호출 인자와 대화 저장에서 시험 여권번호 검사 | 팀 다국어 개인정보 검증셋 필요 |
| TC-04 범위 밖 처리 | 버전 B에서 검색 호출 없음 확인 | 학습 모델과 평가셋 필요 |
| 복합 질문·관리자·요약 카드·장애 처리 | 요청 경로와 반환값 자동 검사 | 프론트 화면과 실서비스 구성 필요 |

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

안내 콘텐츠는 `KFG_CONTENT_PATH`에 `{"arrival-guide":{"ko":[{...}]},"account-use":{...},"remittance-comparison":{...}}` 형식의 팀 검수 JSON을 지정합니다. 항목에 해당 공식 URL과 기준일을 포함합니다. 팀 원본 금융 문서, 콘텐츠, 프론트엔드, 학습 모델이 전달되면 실연동한 후 HTTPS로 배포하고 `KFG_DB_PATH`는 영속 디스크에 지정합니다. SQLite 기반 단일 인스턴스 구성입니다. 관리자 화면의 문서 CRUD API와 Blob 리소스 연결은 팀 저장소 및 환경 통합 단계에 남아 있습니다.
