# K-FinGuide 백엔드 API 명세서

기준일: 2026-12-06 · 7팀 Flask 백엔드와 프론트엔드·Azure·ML 연결 계약입니다. dev 파일에 12월 3·4일 백엔드 수정과 팀 프론트를 통합했습니다. 데모 화면 연동은 검증했고, 실제 Azure·ML 연결은 별도 검증 대상입니다.

## 1. 이번 변경과 적용 범위

| 구분 | 최종 반영 내용 |
| --- | --- |
| API 계약 | 기존 API 10개의 URL·JSON 형식을 유지합니다. 관리자 API에 로그인 세션 인증과 CSRF 검사를 추가했습니다. |
| 화면 연결 | `/` 사용자 화면, `/admin` 관리자 화면, `/admin/login` 로그인, `/admin/logout` 로그아웃을 연결했습니다. |
| 공식 지원 언어 | 한국어 `ko`, 영어 `en`, 중국어 간체 `zh-Hans`, 베트남어 `vi`, 러시아어 `ru`. demo/azure 모두 같은 선택 목록을 제공합니다. |
| 안내·오류 문구 | 러시아어 고정 안내를 추가하고 일본어 안내를 제외했습니다. 유효하게 명시한 지원 언어로 API 오류 문구를 표시합니다. |
| 검색 연결 | 실제 인덱스의 `source_id`, `source_url`을 백엔드의 `document_id`, `url`로 변환합니다. 기존 인덱스와 프론트 응답 필드는 유지합니다. |
| 실행 설정 | `requirements.txt`를 생성하고 `.env.example`에 백엔드·Content Safety 설정 9개와 설명을 보완했습니다. |
| 데모 | 베트남어·러시아어의 합성 응답과 카드 표시를 보완했습니다. 실제 번역기·금융 답변 품질을 검증하는 용도는 아닙니다. |
| 실행 안정성 | 외부 HTTP 응답이 중간에 끊겨도 503으로 처리합니다. 잘못 연결된 분류기는 시작할 때 확인하고, 설정 검사가 끝난 뒤 DB를 초기화합니다. |
| 로컬 검증 | 실제 .env와 외부 통신을 격리하는 테스트 실행기를 추가했습니다. 기존 API 10개를 실제 로컬 Waitress 서버에서도 검사합니다. |

사용자가 승인한 팀원 `feature/prompt-rules` 버전의 프롬프트·마스킹을 통합했습니다. 프롬프트 상수와 마스킹 규칙은 변경하지 않았습니다. dev의 독립 생성기 `generator.py`도 보존하기 위해 기존 dev 프롬프트를 `legacy_prompts.py`에 그대로 두고, `prompts.py`에서 호환 함수 두 개만 다시 내보냅니다. 웹 채팅은 기존 `Azure.generate()`의 `claims` 형식을 사용합니다. 실제 ML 코드·모델, RAG 문서·임베딩·인덱스 구축 코드는 변경하지 않았습니다. 언어 미선택 및 자동 감지된 지원 밖 언어의 처리 정책도 기존대로 유지합니다.

통합 기준: dev `46e0db1`, 프론트 `feature/front`의 `a2cd228`, 팀원 프롬프트·마스킹 `feature/prompt-rules`의 `8d67025`, 로컬 12월 4일 백엔드 검증본입니다. 프론트의 사용자 화면·채팅 JS·공통 CSS는 그대로 가져왔고 관리자 HTML·JS에는 로그아웃 버튼, CSRF 전달, 만료 시 로그인 이동만 보완했습니다. PR 병합 대상은 `dev`이며 원격 커밋·병합·푸시는 수행하지 않았습니다.

## 2. 실행과 환경 설정

기본 실행 모드는 `demo`입니다. `demo`는 합성 문서·고정 응답·데모 분류기를 사용합니다. `azure`는 실제 Translator, Search, OpenAI, Content Safety와 연결하므로 요청 비용이 발생할 수 있습니다.

다음은 실행 방법입니다. 의존성은 전용 가상환경에 설치합니다. 검증에서는 실제 `.env`를 읽지 않고, 합성 데이터와 임시 DB를 사용합니다.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
& $py -m waitress --listen=127.0.0.1:8000 --call app:create_app
```

Python 3.10 이상이 필요합니다. 설치 목록은 Flask, python-dotenv, Werkzeug, click, pypdf, waitress 및 dev의 생성기·RAG 도구가 사용하는 openai, azure-core, azure-search-documents입니다. `pypdf`는 앱 생성 중 등록하는 인덱스 CLI에서도 import하므로 현재 구조에서는 데모 실행에도 필요합니다. 표준 라이브러리와 프로젝트 내부 모듈은 설치 목록에 넣지 않습니다. 실행 후 `http://127.0.0.1:8000/`에서 사용자 화면을 확인합니다.

### 백엔드 설정

| 환경변수 | 현재 기본값·필수 조건 |
| --- | --- |
| `KFG_MODE` | 생략 시 `demo`. 허용값은 `demo`, `azure`입니다. |
| `KFG_SECRET_KEY` | Azure 모드에서 32자 이상 필수. 데모에서 비어 있으면 임의 생성하므로 재시작 후 기존 세션 쿠키를 사용할 수 없습니다. |
| `KFG_ADMIN_TOKEN` | 서버 간 Bearer 인증용 선택 설정. Azure 모드에서 설정한다면 32자 이상. 브라우저 로그인 비밀번호와 별개입니다. |
| `KFG_ADMIN_USERNAME` | 관리자 로그인 아이디. 기본값 `admin`. |
| `KFG_ADMIN_PASSWORD_HASH` | 관리자 화면 로그인 사용 시 필수. Werkzeug 해시만 허용. 비어 있으면 로그인 화면은 503이며 기존 Bearer API는 별도로 사용할 수 있습니다. |
| `KFG_ADMIN_SESSION_SECONDS` | 관리자 세션 최대 유지 시간. 기본 1800초, 허용 60~86400초. |
| `KFG_DB_PATH` | 비어 있으면 프로젝트의 `instance/kfg.sqlite3`. 배포 시 유지되는 저장 위치를 지정합니다. |
| `KFG_CONTENT_PATH` | 팀 검수 콘텐츠 JSON 경로. 비어 있으면 안내 콘텐츠 조회는 404입니다. |
| `KFG_COOKIE_SECURE` | Azure 모드에서는 정확히 `0`일 때만 Secure 쿠키를 해제합니다. 기본은 활성화이며 예시값은 `1`입니다. 로컬 HTTP 확인 시에만 `0`을 사용합니다. 데모 모드에서는 비활성화됩니다. |
| `KFG_CLASSIFIER_MODULE` | Azure 버전 B에 사용할 팀 모듈의 import 경로. 미설정 시 Azure 버전 B 요청은 503입니다. 데모는 내장 분류기를 사용합니다. |
| `AZURE_CONTENT_SAFETY_ENDPOINT` | 일반 Azure 실행에서 필수이며 기본값이 없습니다. |
| `AZURE_CONTENT_SAFETY_KEY` | 일반 Azure 실행에서 필수이며 기본값이 없습니다. |
| `SERVICE_VERSION` | 미설정 또는 빈 값이면 `A`. 허용값은 `A`, `B`입니다. 요청에 `version`을 명시하면 그 값이 우선합니다. |

Azure 모드에는 이 밖에도 Translator 키, Search 엔드포인트·인덱스 이름·조회 키, OpenAI 엔드포인트·키·배포 이름이 필요합니다. 실제 키는 로컬 `.env`에만 입력합니다.

앱은 프로젝트의 `app.py` 옆 `.env`만 읽습니다. 테스트·프로그램 연결에서 `create_app(..., load_env=False)`로 파일 로딩을 끌 수 있습니다. 지정한 분류기 모듈이 없거나 `classify(question_ko)`가 호출 가능한 함수가 아니면 시작할 때 명확한 설정 오류를 냅니다. 분류기 경로를 아예 지정하지 않는 경우의 버전 A·B 동작은 위 표와 같습니다.

팀의 `SEARCH_ENDPOINT`, `SEARCH_INDEX`, `SEARCH_KEY`, `TRANSLATOR_KEY`, `TRANSLATOR_REGION` 이름을 지원합니다. 각각의 `AZURE_SEARCH_*`, `AZURE_TRANSLATOR_KEY`, `AZURE_TRANSLATOR_REGION` 이름을 함께 설정했다면 비어 있지 않은 `AZURE_*` 값이 우선합니다. Translator 리전은 리소스 구성에 따라 필요합니다.

`TRANSLATOR_ENDPOINT`는 기본 주소이고, 완전한 번역 URL이 필요할 때는 `AZURE_TRANSLATOR_URL`을 사용합니다. OpenAI는 `AZURE_OPENAI_API_VERSION`이 비어 있으면 v1 경로를 사용합니다. 임베딩 배포와 Storage 설정은 현재 채팅 경로에서 사용하지 않습니다.

### 관리자 로그인 설정

실제 비밀번호·토큰을 코드나 HTML·JS에 넣지 않습니다. 다음 명령은 비밀번호를 화면에 표시하지 않고 입력받아 해시만 출력하며, `.env`를 자동 수정하지 않습니다.

```powershell
.\.venv\Scripts\python.exe -m modules.admin_password
```

출력한 해시를 로컬 `.env`의 `KFG_ADMIN_PASSWORD_HASH`에 넣고 `KFG_ADMIN_USERNAME`을 설정한 뒤 서버를 다시 시작합니다. 재시작 후에도 세션을 유지하려면 `KFG_SECRET_KEY`와 DB 경로를 고정합니다. `/admin`에 접속하면 로그인 화면으로 이동합니다. 테스트에서 사용한 합성 비밀번호는 실제 설정에 포함되지 않습니다.

로그인 후 쿠키에는 임의 세션 식별자가, SQLite에는 식별자의 해시·만료 시각이 저장됩니다. 비밀번호나 API 토큰은 쿠키에 넣지 않습니다. 로그아웃은 DB 세션도 삭제하므로 이전 쿠키를 다시 보내도 인증되지 않습니다. 로그인 설정 변경과 만료도 기존 세션을 무효화합니다. 같은 접속 IP에서 5분 동안 5회 로그인에 실패하면 남은 시간 동안 429와 `Retry-After`를 반환하며 브라우저 쿠키 삭제·앱 재시작으로 제한을 우회할 수 없습니다. 프록시 뒤에서는 실제 접속 IP 전달 정책을 배포 담당자와 확인합니다.

로그인·로그아웃 폼은 CSRF 토큰이 필요합니다. 로그인 쿠키로 관리자 API를 변경할 때는 `X-CSRF-Token`이 필요하며, 관리자 JS가 페이지의 토큰을 전달합니다. 토큰이 없거나 틀리면 403 `csrf_failed`입니다. 서버 간 유효한 Bearer 요청은 기존 방식대로 사용할 수 있습니다. 유효하지 않은 Authorization 헤더가 명시되면 세션이 있어도 401입니다.

## 3. API 전체 목록

화면 경로는 API와 별개입니다. `GET /`는 사용자 HTML, `GET /admin`은 로그인한 관리자의 HTML을 반환합니다. 미로그인 상태의 `/admin`은 `/admin/login`으로 이동합니다. `GET /admin/login`은 로그인 양식, `POST /admin/login`은 아이디·비밀번호·CSRF를 받아 성공 시 303으로 `/admin`에 이동합니다. `POST /admin/logout`은 세션을 폐기하고 303으로 로그인 화면에 이동합니다.

| 메서드와 경로 | 요청·응답 계약 |
| --- | --- |
| `GET /health` | `status`, `mode`, `version_b_available`. 프로세스와 분류기 연결 상태이며 실제 Azure 연결 성공을 뜻하지 않습니다. |
| `GET /api/languages` | 공식 5개 코드와 `auto_detect: true`. |
| `POST /api/chat` | `question` 필수. `language` 생략/null은 자동 감지. `version` 생략 시 서버의 `SERVICE_VERSION` 사용. |
| `GET /api/history` | 현재 쿠키 세션의 최근 50개 문답을 `turns` 배열로 반환합니다. |
| `POST /api/summary-card` | 최근 5개 문답 중 `answered`인 문답으로 카드 생성. `language`, `mode`, `ko` 및 사용자 언어별 내용을 반환합니다. |
| `POST /api/reports` | 현재 세션의 `answer_id`, `detail`로 신고합니다. 성공 시 201과 `id`, `status: "open"`. |
| `GET /api/admin/reports` | 관리자 인증 후 최근 신고와 관련 질문·답변 조회. |
| `PATCH /api/admin/reports/<report_id>` | 관리자 인증 후 `status`를 `open`, `reviewing`, `resolved` 중 하나로 변경. |
| `GET /api/admin/logs` | 관리자 인증 후 최근 처리 로그 조회. |
| `GET /api/content/<kind>?language=ko` | `arrival-guide`, `account-use`, `remittance-comparison`의 등록된 안내 콘텐츠 조회. |

프론트엔드는 같은 오리진의 상대 경로를 사용하고 쿠키를 유지합니다. 개발 서버가 별도라면 개발 프록시로 API뿐 아니라 관리자 로그인 경로와 쿠키도 일관되게 연결해야 합니다. 관리자 화면은 로그인 세션으로 인증하고 서버 간 API는 `Authorization: Bearer <token>`도 지원합니다. 관리자 토큰을 브라우저 번들에 넣지 않습니다.

## 4. 언어 선택 계약

`GET /api/languages`의 응답은 두 모드에서 같습니다.

```json
{
  "languages": ["ko", "en", "zh-Hans", "vi", "ru"],
  "auto_detect": true
}
```

| 입력 상황 | 현재 동작 |
| --- | --- |
| 지원하는 `language`를 명시 | 선택한 언어로 답변합니다. 질문 자체의 감지 언어를 제한하지 않습니다. |
| `language` 생략 또는 `null` | 번역기의 감지 언어를 답변 언어로 사용합니다. |
| 빈 문자열, 잘못된 타입, `ja`, `fr`, `zh`, `zh-CN` 등 명시 | 채팅에서 400 `invalid_language`. 코드 표기는 정확히 일치해야 합니다. |
| 자동 감지 결과가 공식 지원 밖인 경우 | 현재는 별도 거절 없이 기존 답변 생성·안내 번역 경로를 시도합니다. 성공을 보장하는 공식 지원 범위는 아니며 처리 정책 변경은 팀 합의가 필요합니다. |
| 콘텐츠 API의 언어 생략 | `ko`를 사용합니다. |
| 콘텐츠 API에 다른 언어 코드를 지정 | 기존 코드 형식 검사 후 해당 언어 자료를 조회합니다. 채팅과 같은 공식 5개 허용 목록을 적용하지 않으며 자료 유무에 따라 결과가 달라집니다. |

프론트의 언어 선택 목록은 `/api/languages`를 기준으로 구성합니다. 데모의 언어 감지는 합성 예제용 간단한 처리이며 실제 Translator의 감지 품질을 나타내지 않습니다.

## 5. 질문 요청과 응답

### 요청: `POST /api/chat`

```json
{
  "question": "What do I need for account opening?",
  "language": "en",
  "version": "A"
}
```

| 필드 | 조건 |
| --- | --- |
| `question` | 문자열 필수. 앞뒤 공백을 제외한 길이가 1~1000자여야 합니다. 개인정보를 가린 뒤 질문 내용이 남아 있어야 합니다. |
| `language` | 공식 5개 코드 중 하나. 생략/null은 자동 감지이며 빈 문자열은 오류입니다. |
| `version` | `A` 또는 `B`. 생략하면 `SERVICE_VERSION` 설정을 따르고, 그 설정의 기본값이 `A`입니다. `null`이나 빈 문자열은 오류입니다. |

### 응답 예시

아래는 데모 형식을 설명하는 합성 예시입니다. 실제 은행 안내나 실측 응답 기록이 아닙니다.

```json
{
  "id": "00000000000000000000000000000001",
  "mode": "demo",
  "version": "A",
  "status": "answered",
  "language": "en",
  "detected_language": "en",
  "answer": "This demo document lists account opening checklist item A.",
  "claims": [
    {
      "text": "This demo document lists account opening checklist item A.",
      "source_ids": ["account"]
    }
  ],
  "sources": [
    {
      "id": "account",
      "document_id": "account",
      "title": "샘플 · 계좌 개설",
      "url": "https://example.invalid/account",
      "collected_at": "2026-11-28",
      "category": "account",
      "bank": null
    }
  ],
  "classification": [],
  "disclaimer": "AI guidance is for reference. Confirm transaction terms and eligibility with the financial institution.",
  "latency_ms": 12
}
```

`claims[].source_ids`는 `sources[].id`에 연결합니다. `sources[].document_id`는 원문 문서 식별자이며 인용 청크의 `id`와 구분합니다. 출처에는 본문 `content`를 반환하지 않습니다. 화면은 `claims`를 목록으로 표시하고 별도로 출처·수집일·참고 안내를 표시할 수 있습니다.

| HTTP 200의 `status` | 의미 |
| --- | --- |
| `answered` | 검사를 통과한 답변과 인용을 제공합니다. |
| `no_evidence` | 충분한 근거를 확보하지 못했습니다. |
| `out_of_scope` | 지원 업무 범위 밖입니다. |
| `needs_clarification` | 질문을 더 구체적으로 설명해야 합니다. |

모든 상태에서 `answer`를 표시합니다. 답변을 유보하는 상태는 `claims`, `sources`가 빈 배열입니다. `disclaimer`도 함께 반환합니다. 러시아어를 포함한 공식 5개 언어에 근거 부족·범위 밖·추가 설명 요청·참고 안내가 준비되어 있습니다.

## 6. 오류 계약

```json
{
  "error": {
    "code": "invalid_question",
    "message": "Please enter a question of 1 to 1,000 characters."
  }
}
```

| HTTP 상태 | 현재 용도·예시 |
| --- | --- |
| 400 | 잘못된 JSON, 질문, 언어, 버전, 신고 내용·상태 |
| 401 | 관리자 인증 필요 |
| 404 | 현재 세션의 답변, 신고 또는 안내 자료를 찾지 못함 |
| 409 | 요약할 `answered` 문답이 없음 |
| 413 | 요청 본문이 16 KiB 제한을 초과함 |
| 503 | 외부 서비스 장애, 버전 B 분류기 미연결, 안내 콘텐츠 읽기 실패 등 |

프론트의 조건 분기는 `error.code`를 사용하고 `error.message`는 표시용으로 사용합니다. 같은 코드의 메시지가 언어와 상황에 따라 달라질 수 있습니다. 채팅의 외부 서비스 오류에는 추적용 `request_id`가 추가되며, 모든 오류에 이 필드가 있는 것은 아닙니다.

일반 요청은 JSON의 유효한 `language` 선택값으로 오류를 번역합니다. 콘텐츠 조회는 JSON 선택값이 없으면 쿼리의 `language`를 참조합니다. 유효한 명시 선택이 없거나 본문을 읽을 수 없으면 기존 한국어 안내를 유지합니다. 질문 자동 감지 결과를 모든 오류 응답에 자동 적용하는 구조는 아닙니다.

## 7. 대화·요약 카드·신고·콘텐츠

- 대화와 신고는 현재 세션을 기준으로 처리합니다. 다른 세션의 답변 ID로 신고하면 404입니다. 신고 `detail`은 앞뒤 공백을 제외한 길이가 1~1000자인 문자열이어야 하며 마스킹 후 저장합니다.
- 요약 카드는 최근 5개 문답을 조회한 다음 `answered`만 사용합니다. 카드 언어는 그중 마지막 답변의 `language`입니다. 한국어 `ko`와 해당 언어에 `purpose`, `documents`, `questions` 배열을 제공합니다. 마지막 답변이 한국어이면 언어별 항목도 `ko` 하나입니다.
- 데모 카드도 알려진 합성 금융 질문을 선택한 언어의 표현으로 변환합니다. 데모가 알지 못하는 문장은 실제 번역을 보장하지 않습니다.
- 채팅 로그에는 버전·결과 상태·지연시간과 외부 오류 단계·응답 코드를 기록하며 요청 본문은 저장하지 않습니다. 대화·신고에는 마스킹을 적용한 텍스트를 저장합니다. 모든 API 오류를 같은 로그에 기록하는 구조는 아닙니다.
- 안내 콘텐츠는 `KFG_CONTENT_PATH`에 팀 검수 JSON을 지정합니다. 예: `{"arrival-guide":{"ko":[{"title":"검수된 안내"}]},"account-use":{},"remittance-comparison":{}}`. 실제 배포 자료에는 팀이 검수한 공식 URL과 기준일을 포함합니다.

관리자 문서 CRUD API와 Blob Storage 연결은 구현·통합이 남아 있습니다. 현재 저장소는 SQLite를 사용하며 배포 시 DB 경로와 세션 쿠키 구성을 확인해야 합니다.

## 8. Azure·RAG·ML 연결 계약

### 검색 필드 매핑

| 실제 Search 필드 | 백엔드 내부·프론트 API 필드 |
| --- | --- |
| `source_id` | `document_id` |
| `source_url` | `url` |
| `id` | `id` 그대로 유지. 인용 청크 식별자 |

현재 검색은 `title`, `content`의 키워드 검색입니다. `Azure.search()`가 실제 필드를 요청하고 반환 전에 이름을 변환합니다. 제목·본문·수집일·유형 등 기존 검증도 유지합니다. 실제 인덱스의 나머지 필드 형식은 팀 응답 샘플과 실연동 단계에서 확인해야 합니다.

`modules/indexing.py`의 기존 생성 CLI는 `document_id`, `url` 스키마를 사용합니다. 이는 현재 팀 인덱스 계약과 다르므로 RAG 담당자의 검토가 필요합니다. 이 백엔드 변경을 적용하는 데 인덱스를 새로 만들거나 기존 인덱스를 수정할 필요는 없습니다.

### 답변·분류 연결

처리 흐름은 입력 검증·마스킹 → 한국어 번역 → 버전 B이면 분류 → 검색 → 답변 생성 → 근거 검사 → 응답·대화 저장입니다. 근거 검사는 인용 문서와 답변을 영어로 변환해 Content Safety에 전달합니다.

`KFG_CLASSIFIER_MODULE`의 `classify(question_ko)`는 `[{"label":"account","confidence":0.94,"keywords":["계좌","개설"]}]` 형태를 반환합니다. 금융 라벨은 `account`, `savings`, `remittance`이고 범위 밖 라벨은 `other`입니다. 신뢰도 0.8 이상인 금융 유형마다 검색합니다. 금융 라벨이 없으면 `other` 0.8 이상은 범위 밖, 그 외는 추가 설명 요청입니다. 버전 A는 분류 없이 검색합니다.

### 실제 Azure 검증 계획

`python -m modules.check_azure`는 설정 유무만 확인합니다. `--live`를 붙이면 실제 Azure 요청을 실행합니다. 이후 `python -m modules.check_http --mode azure`는 공식 5개 언어의 답변·출처·세션·카드를 확인하는 실연동 검증 명령입니다. 이번 수정에서는 두 실연동 검사를 실행하지 않았습니다.

실연동에서는 5개 언어의 사실·숫자·서류·출처·수집일을 실제 원문과 대조하고, Content Safety 리소스의 지원 구성도 확인해야 합니다. ML 담당자는 실제 모델과 필요한 의존성을 제공하고, 프론트 담당자는 화면 목록·인용·오류·세션 유지를 확인합니다.

## 9. 구현 상태와 검증 기록

2026-12-06의 로컬 검증 결과입니다. Windows / Python 3.12.8 / Flask 3.1.3 / Werkzeug 3.1.9 / Waitress 3.0.2 전용 가상환경에서 확인했습니다.

| 항목 | 실제 확인 범위 |
| --- | --- |
| 기존 연결·언어·설정·API 검사 | 기존 테스트 32개 통과. 이전에는 Flask 미설치로 실행하지 못했던 HTTP 요청·세션·신고 검사도 포함합니다. |
| 명세 API 계약 | `tests/test_api_contract.py` 14개 통과. 버전 기본값·덮어쓰기, 입력 검증, 5개 언어 안내, 최근 50개 내역·앱 재생성 후 세션 복원, 최근 5개 문답의 카드, 신고 상태·권한, 콘텐츠 API, 가짜 Azure REST 응답으로 전체 연결 흐름을 확인했습니다. |
| 설정·연결 오류 | `tests/test_connections.py` 9개 통과. .env 로딩 범위, 분류기 연결, 설정 실패 시 DB 미생성, 잘못된 URL·중단된 HTTP 응답·오류 상태 변환을 확인했습니다. |
| 실제 로컬 HTTP | `tests/test_http_server.py` 2개 통과. 127.0.0.1의 임시 Waitress 서버에서 API 10개, A/B와 5개 언어, 쿠키·신고·관리자·콘텐츠, 연결 오류 503·로그를 확인했습니다. 종료 시 임시 서버를 정리합니다. |
| 관리자 로그인·화면 | `tests/test_admin_auth.py` 10개 통과. 화면·정적 파일, 로그인·권한, CSRF, 만료·로그아웃 후 쿠키 재사용 차단, 재시작·시도 제한, 기존 Bearer 인증을 확인했습니다. |
| dev 통합 | `tests/test_dev_integration.py` 5개 통과. 실제 RAG JSON의 55개 문서가 기존 필드 변환·검증을 통과하고, 인덱스 조회 필드·기존 생성기 import·5개 언어·SDK 의존성을 확인했습니다. 외부 문서나 Azure를 조회한 검증은 아닙니다. |
| 합계 | 자동 테스트 72개 통과. 실제 Azure 서비스 호출은 없습니다. |
| 실제 브라우저 | 임시 데모 서버에서 러시아어 선택 → 질문 → 한국어·러시아어 카드 → 신고 → 관리자 로그인 → 신고·로그 조회 → 상태를 완료로 변경 → 로그아웃까지 확인했습니다. 브라우저 콘솔 오류는 없었습니다. |
| 데모 CLI | 12월 4일 `modules.check_http --mode demo --in-process-demo`의 A/B 모두 통과한 기록을 보존합니다. |
| 설치 의존성 | `pip check` 통과. 시스템 Python은 변경하지 않았습니다. |
| 실제 Azure·공식 답변 품질·실제 ML | 미검증. 현재 dev의 ml 폴더에는 모델·추론 코드가 없습니다. |

2026-12-03에는 오프라인 15개, 12월 4일에는 가상환경 설치 후 57개 테스트를 통과했습니다. 이번에는 그 57개와 신규 15개를 모두 실행했습니다. 과거 붙여넣은 문서의 ‘11개 통과’ 기록은 합산하지 않습니다. 실제 Azure 호출, 배포, Git 커밋·병합·푸시는 수행하지 않았습니다. 제공된 폴더에는 Git 정보가 없으며, 비교용으로 읽은 원격 브랜치의 기준 커밋은 위에 기록했습니다.

프로젝트 폴더에서 다음 명령으로 전체 검증을 재현합니다. 실행기는 실제 `.env` 로딩과 앱 환경변수를 격리하고 외부 소켓 연결을 막습니다. 로컬 HTTP 확인을 위한 127.0.0.1 연결은 사용합니다. `try_prompt.py`, `try_generate.py`, RAG 업로드·검색 평가 스크립트는 실제 Azure에 연결하므로 자동 테스트 대상에서 제외합니다.

```powershell
.\.venv\Scripts\python.exe -B -m tests
```

데모 API 확인 명령도 실제 `.env`를 읽지 않고 임시 DB를 사용합니다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m modules.check_http --mode demo --in-process-demo
.\.venv\Scripts\python.exe -X utf8 -B -m modules.check_http --mode demo --version B --in-process-demo
```

## 10. 담당자 협의와 남은 작업

| 담당 영역 | 남은 확인·작업 |
| --- | --- |
| 마스킹 | `2026-11-28` 단독 날짜는 보존되지만 `2026-11-28 12:30`은 `[ACCOUNT_NUMBER]:30`으로 오탐합니다. 러시아어 민감정보 단어 규칙도 보완이 필요합니다. 기존 담당자 코드와 항목별 토큰을 보존한 상태입니다. |
| 서비스·프론트 | 자동 감지된 지원 밖 언어, 언어 미선택 오류 안내, 콘텐츠 API 언어 제한을 팀이 합의해야 합니다. 현재 정책을 임의로 통일하지 않았습니다. |
| RAG·Azure | 제공된 문서 55개와 인덱스 JSON의 정적 호환성은 확인했습니다. 채팅은 기존 키워드 검색을 유지하며 하이브리드 검색·실제 인덱스 연동은 별도 검증 대상입니다. `rag/search_test.py`는 스크립트용 import, 한국어 category 예시, 일부 메타데이터 누락이 있어 직접 웹 모듈로 import하지 않습니다. |
| ML | 팀 모델 모듈·설치 의존성을 제공하고 실제 A/B 비교를 수행해야 합니다. |
| 통합 | 로컬 화면·API·관리자 인증 검증은 완료했습니다. 실제 관리자 계정 설정, 팀 검수 콘텐츠(`KFG_CONTENT_PATH`), 5개 언어의 실제 Azure 답변, 운영 DB·HTTPS 구성의 확인이 남아 있습니다. |

## 11. 명세 변경 기록

| 기준일 | 문서에 반영한 변경 |
| --- | --- |
| 2026-12-06 | dev와 누적 백엔드, 팀 프론트·프롬프트 수정본 통합. 사용자·관리자 화면 라우트, 관리자 로그인 세션·로그아웃·CSRF, 기존 생성기 호환 import 추가. 자동 테스트 72개와 실제 데모 브라우저 흐름 통과. |
| 2026-12-04 | 명세 API 10개의 로컬 동작을 검증하고 외부 연결 오류·분류기 설정 검사·데모 카드 언어를 보완했습니다. 테스트 57개와 데모 CLI A/B 통과 기록을 반영했습니다. |
| 2026-12-03 | 공식 5개 언어, 오류 안내 언어 선택, Search 내부 필드 변환, 의존성·환경 설정, 실제 검증 범위를 반영했습니다. `version` 생략 시 `SERVICE_VERSION`을 사용한다는 기존 동작을 명확히 적었습니다. API URL·필수 요청 필드·응답 구조와 상태 종류는 유지합니다. |
