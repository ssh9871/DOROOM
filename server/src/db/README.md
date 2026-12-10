# DOROOM DB

PostgreSQL 16 기준. Docker로 DB와 pgAdmin을 한 번에 띄웁니다 (실행 방법은 아래).

## 현재 구조 (12/11, 마이그레이션 129까지)

**테이블 30개 + 주간 랭킹 뷰 1개.** 지금 구조·규칙·바뀐 기록은 `docs/db/DB_current.md` 에 정리.
DB는 `schema_v2.sql` → `seed_and_test_v2.sql` → `migrations/` 순서로 만들어진다. `npm run db:init` 이 아직 안 넣은 마이그레이션만 골라서 순서대로 넣는다 (기존 데이터는 안 지움).

| 파일 | 설명 |
| --- | --- |
| `schema_v2.sql` | v2(11/13) 기본 스키마. 빈 DB에 이것부터 실행 (지금 구조는 아래 마이그레이션까지 적용해야 나옴) |
| `seed_and_test_v2.sql` | 초기 데이터 + 핵심 흐름 검증. schema 다음에 실행 |
| `migrations/` | 001 ~ 129. v2 이후 바뀐 것 전부 (스테이지 12개, 등급 확률, 펫 24종, 스킨, 장비 셀로 바꾸기, 경험치 전승, 안 쓰는 것 정리 …) |
| `erd/ERD_v2_1_overview.png` | 테이블·관계만 (발표용) — 12/11 지금 구조로 다시 뽑음 |
| `erd/ERD_v2_2_detail.png` | 컬럼·타입·키까지 (개발용) — 12/11 지금 구조로 다시 뽑음 |
| `erd/make_erd_v2.py` | 실행 중인 DB에서 ERD PNG를 다시 뽑는 스크립트 (Graphviz 필요). `PGHOST=localhost PGPASSWORD=… PGDATABASE=… python make_erd_v2.py <출력폴더>` |
| `docker-compose.yml` | PostgreSQL 16 + pgAdmin |

지금 구조: `docs/db/DB_current.md`
v1 → v2 바뀐 이유·결정 기록 (11/13 기준): `docs/db/DB_v2_summary.md`, `docs/db/DB_v2_changes_and_decisions.md`
API 명세: `docs/db/API_spec_v1.md`

### 이전 버전 (v1, 중간발표 기준 — 참고용)
`schema.sql`, `test_flows.sql`, `erd/ERD_1_*.png`, `erd/ERD_2_*.png`, `erd/*.mmd` — 더 이상 사용하지 않음.

## 스키마 변경 규칙
- `schema_v2.sql`을 직접 고치지 않습니다. `migrations/` 에 다음 번호로 `NNN_설명.sql` 을 추가합니다 (지금 마지막 129). 바뀐 내용은 `docs/db/DB_current.md` 에도 적습니다.
- `app_user`, `user_pet`, `cell_transaction`, `game_run`은 두 팀이 같이 쓰는 테이블 → 변경 전 양 팀 합의.
- `cell_transaction.reason`에 새 값을 쓰려면 CHECK 제약을 먼저 수정해야 합니다.

## 실행 방법

### 1. 준비 (처음 한 번만)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) 설치 (Windows는 AMD64)
- Windows에서 WSL이 없다고 나오면: PowerShell을 **관리자 권한**으로 열고 `wsl --install` → 재부팅
- Docker Desktop을 실행해서 왼쪽 아래 **Engine running** 확인

### 2. DB 실행
이 `db` 폴더에서 터미널(cmd)을 열고:
```
docker compose up -d
```
> Windows: 폴더 주소창에 `cmd` 입력 후 엔터하면 그 위치로 터미널이 열립니다.

### 3. pgAdmin 접속
- 브라우저에서 `http://localhost:5050`
- 로그인: `admin@doroom.com` / `admin`
- 서버 등록: Host `db`, Port `5432`, DB `doroom`, User `doroom`, Password `doroom`

### 4. 스키마·초기 데이터 넣기
pgAdmin → Query Tool에서 `schema_v2.sql` 전체 실행 → `seed_and_test_v2.sql` 전체 실행.
마지막에 `NOTICE: OK: 중복 보상 차단`이 보이고 잔액 = 내역 합계면 정상.

### 5. 끄기 / 다시 켜기
```
docker compose down      # 끄기 (데이터 유지)
docker compose up -d     # 다시 켜기
```
