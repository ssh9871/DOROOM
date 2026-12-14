# DOROOM — 도로팜 & 도로랜드 미니게임

IC-PBL 기업연계 프로젝트(㈜도로 **DOROBUS** 과제) 팀 **DOROOM**의 최종 코드입니다.
DOROBUS 사용자가 **펫을 모으고 돌보는 3D 마이룸(도로팜)** 과, 그 펫과 함께 싸우는 **탄막 슈팅 미니게임(도로랜드: 펫 정화 작전)** 을 하나의 계정·재화(셀)·DB로 연결했습니다.

- 화면: 브라우저(PC), TypeScript + Babylon.js(3D) + Canvas(미니게임)
- 서버: Node.js + Express REST API
- DB: PostgreSQL 16 (테이블 30개 + 주간 랭킹 뷰 1개)

---

## 1. 주요 기능

### 도로팜 (펫 마이룸)

| 기능 | 설명 |
| --- | --- |
| 3D 마이룸 · 펫 정원 | 아바타 WASD 이동·점프, 장착한 펫이 따라다님. 포털로 들어가는 펫 정원(세계수 광장·폭포와 연못·개울·레어 펫 전용 별빛 정원)에 보유 펫 전체가 돌아다님 |
| 펫 창 (P) | 보유 펫 도감, 대표 펫 장착·해제, 스킨 바꾸기, 장비 끼우기, 장비를 셀로 바꾸기, 경험치 전승(주는 쪽) |
| 펫 뽑기 | 펫 뽑기(100셀)·장비 뽑기(60셀). 등급 확률 노말 85% · 레어 12% · 레전드 3%, 하루 횟수 제한, 같은 펫이 나오면 등급별 셀 환급 |
| 펫 스킨 | 종마다 스킨 1개(24종). 무술가 판다·월하 구미호 스킨은 걸을 때 파티클 이펙트(대나무 잎·바람 / 여우불·보라 안개·초승달 가루) |
| 펫 상점 · 상호작용 | 사료·쿠키·공·경험치 포션·성장석·입장 버프 구매. 밥 주기·간식·놀아주기·쓰다듬기(하루 1번)로 배고픔·호감도 회복 |
| 펫 성장 | 레벨업(경험치통 Lv.n→n+1 에 n×100), 만렙 노말 10 · 레어 20 · 레전드 30. Lv.10/20/30에 셀 + 성장석으로 성장 → 능력치 1.2 / 1.45 / 1.7배 |
| 경험치 전승 | 펫이 모은 경험치 전부를 같은 등급·윗등급 펫에게 옮김(무료). 보낸 펫은 Lv.1·0단계, 만렙을 넘는 경험치는 미리 경고 |
| 장비 | 모자(체력) · 목걸이(탄속) · 신발(이동 속도) × 노말·레어·레전드. 등급별 장착 칸 1 / 2 / 3칸 |

### 도로랜드 미니게임

| 기능 | 설명 |
| --- | --- |
| 스테이지 모드 | 4개 구역 × 3 = 12개 작전(1-1 ~ 4-3). 스토리 대화, 보스 정화, 첫 클리어·반복 보상 |
| 무한 모드 | 4-3 클리어 후 열림. 구역이 1→2→3→4 순환하며 보스를 정화할수록 점수가 쌓임 |
| 펫 출전 | 출전 펫의 능력치(등급 × 성장 단계 + 장비 + 강화)를 서버가 계산해 전달. 호감도가 높을수록 펫 스킬 쿨타임 감소, 배고픔 30 이상이어야 출전 |
| 능력치 강화 | 셀로 영구 강화: 공격력·최대 체력·이동 속도·탄속(펫) / 발사체 개수·피해량·발사체 크기·체력(미니게임) |
| 입장 버프 | 시작 무적 30초 · 경험치 부스터 · 셀 부스터 |
| 주간 랭킹 | 무한 모드 이번 주 최고 점수 순위. 매주 상위권에 셀 보상(우편)과 1위 칭호 |
| 보상 | 게임 결과에 따라 셀과 출전 펫 경험치 지급 (같은 판 보상 중복 지급 방지) |

### 계정 · 재화

- 테스트 계정(`kim`, `lee`) 선택 로그인 / 회원가입·로그인(JWT, bcrypt)
- 셀(재화)은 모든 증감을 `cell_transaction`에 기록하고 잔액과 항상 일치하도록 한 함수(`addCell`)로만 변경
- 우편함(주간 랭킹 보상 수령), 칭호

---

## 2. 기술 스택

| 구분 | 사용 기술 | 용도 |
| --- | --- | --- |
| 언어 | TypeScript 7.0.2 / JavaScript (Node.js) | 클라이언트 / 서버 |
| 3D 엔진 | Babylon.js 7.54.3 (`@babylonjs/core`, `@babylonjs/loaders`) | 마이룸·펫 정원 렌더링, GLB 모델, 파티클 이펙트 |
| 미니게임 | HTML Canvas 2D | 탄막 슈팅 게임 루프 |
| 빌드 | Vite 8.3.4 | 클라이언트 번들 |
| 서버 | Express 4, pg 8, jsonwebtoken 9, bcryptjs 2, cors, dotenv | REST API, DB 연결, 인증 |
| DB | PostgreSQL 16 | 계정·펫·재화·게임 기록 |
| 실행 환경 | Node.js 24, Docker / Docker Compose, nginx | 개발·빌드·정적 파일 제공 |
| 에셋 도구 | Python 3 (numpy, Pillow, opencv-python), Graphviz | 펫·스킨 GLB 생성, ERD 그림 생성 |

사용한 라이브러리와 버전은 [`requirements.txt`](requirements.txt)에 정리했습니다.

---

## 3. 폴더 구조

```text
DOROOM/
├─ client/                    # 프론트엔드 (TypeScript + Vite)
│  ├─ src/
│  │  ├─ main.ts              # 앱 시작점
│  │  ├─ app/app.ts           # 화면 전환, 마이룸·펫 창·상점 연결
│  │  ├─ api/                 # 서버 API 호출 (auth, pets, shop, skins, minigame)
│  │  ├─ room/                # 3D 마이룸·펫 정원
│  │  ├─ game/                # 미니게임 (게임 루프, 적·탄환, 펫 스킬, 스테이지·무한 모드)
│  │  ├─ ui/                  # 화면 UI (펫 창, 펫 상점, 미니게임 화면, 주간 랭킹, 계정)
│  │  └─ pets/                # 펫 기본 정보, 시연용 지정 뽑기
│  ├─ public/assets/          # GLB 모델, 펫·장비·아이템·미니게임 그림
│  └─ tools/                  # 에셋 준비 도구 (펫 모델 생성 Python 스크립트 등)
├─ server/                    # 백엔드 (Node.js + Express)
│  ├─ src/
│  │  ├─ index.js             # API 진입점, 라우트 등록
│  │  ├─ routes/              # URL ↔ 서비스 연결 (auth, me, pets, gacha, shop, skins, game, ranking …)
│  │  ├─ services/            # 비즈니스 로직 (셀, 펫, 돌봄, 장비, 뽑기, 스킨, 경험치 전승, 게임)
│  │  ├─ batch/               # 매일 배고픔 감소, 매주 랭킹 보상
│  │  ├─ middleware/          # 인증(JWT), 에러 응답
│  │  └─ db/                  # 스키마, 초기 데이터, 마이그레이션 001~129, ERD
│  └─ scripts/                # DB 초기화, API 점검(smoke), 테스트용 펫 지급
├─ shared/types.ts            # 클라이언트·서버 공용 데이터 타입
├─ docs/                      # 기획서, 미니게임 문구, DB 문서, API 명세, 검증 기록
├─ art/                       # 미니게임 원본 그림(aseprite)
├─ Dockerfile, compose.yaml   # 웹 빌드·nginx 실행
├─ requirements.txt           # 사용 라이브러리 목록
└─ README.md
```

---

## 4. 코드 설명

### 클라이언트 (`client/src`)

| 위치 | 하는 일 |
| --- | --- |
| `app/app.ts` | 메인 → 마이룸 / 미니게임 화면 전환, 펫 창·상점·마이룸을 서로 연결해 상태를 맞춤 |
| `room/room.ts` | Babylon.js 씬 생성, 아바타 이동·카메라, 대표 펫 추종, 펫 정원 진입 |
| `room/movement.ts`, `petRoomMap.ts` | 이동·점프·충돌 계산, 펫 정원 지형 높이와 못 가는 곳 (Babylon 없이 테스트 가능) |
| `room/petYard.ts`, `petPicture.ts` | 펫 정원에 보유 펫 배치 (GLB 모델 또는 그림 빌보드) |
| `room/petSanctuary.ts`, `worldTree.ts`, `petPond.ts`, `petStream.ts`, `petStarGarden.ts` | 펫 정원 풍경 (세계수, 연못, 개울, 별빛 정원) |
| `room/petSkinEffect.ts` | 스킨 이펙트. 캔버스로 그린 텍스처를 파티클로 뿌리고, 매 프레임 펫 위치·방향을 받아 걸을 때만 뒤쪽으로 흩날림 |
| `ui/petWindow.ts` | 펫 창(P): 도감, 장착, 스킨, 장비, 셀로 바꾸기, 경험치 전승(주는 쪽) |
| `ui/petShop.ts` | 펫 상점: 뽑기, 스킨, 상점, 성장(포션·성장석·경험치 전승 받기), 상호작용 |
| `ui/gameScreen.ts`, `petGear.ts`, `weeklyRanking.ts` | 미니게임 메인·모드 선택·작전 지도·펫 설정·결과·주간 랭킹 화면 |
| `game/Game.ts` | 미니게임 루프: 웨이브·보스·탄환·충돌·점수 |
| `game/Player.ts`, `Pet.ts`, `petCatalog.ts` | 플레이어 능력치(서버 전투 능력치 → 게임 수치 변환), 펫 스킬과 호감도별 쿨타임 |
| `game/stages.ts`, `endless.ts` | 스테이지 12개 편성, 무한 모드 구역 순환 규칙 |
| `api/*.ts` | 서버 REST API 호출 (JWT 토큰 포함) |

### 서버 (`server/src`)

| 위치 | 하는 일 |
| --- | --- |
| `services/cellService.js` | 셀 증감의 유일한 입구. 잔액 행 잠금(`FOR UPDATE`) 후 잔액과 기록을 같은 트랜잭션에 저장 |
| `services/petService.js` | 펫 목록·상세, 경험치·레벨업, 전투 능력치(등급 기본값 × 성장 배율 + 장비 + 강화), 출전 조건 |
| `services/petCareService.js` | 밥·간식·놀아주기·쓰다듬기, 경험치 포션, 성장하기(셀 + 성장석) |
| `services/expTransferService.js` | 경험치 전승 미리 보기·실행 |
| `services/gachaService.js` | 등급 확률 → 등급 내 균등 추첨, 하루 횟수, 중복 환급 |
| `services/petEquipmentService.js`, `inventoryService.js` | 장비 장착·해제·셀로 바꾸기, 가방 |
| `services/skinService.js` | 스킨 구매·장착 |
| `services/gameService.js` | 게임 시작(버프 결제·중복 요청 방지), 종료 검증·보상·경험치, 스테이지 클리어 |
| `batch/dailyHunger.js`, `weeklyRanking.js` | 매일 00시 배고픔 감소, 매주 랭킹 보상 우편 |
| `db/pool.js`, `scripts/dbInit.js` | DB 연결·트랜잭션, 스키마 + 마이그레이션 자동 적용 |

### API (요약)

| 그룹 | 주요 엔드포인트 |
| --- | --- |
| 인증 · 내 정보 | `POST /auth/signup`, `/auth/login`, `/auth/demo-login`, `GET /me`, `/me/cells`, `/me/titles` |
| 펫 | `GET /pets`, `/pets/:id`, `/pets/:id/combat-stats`, `POST /pets/:id/feed·pat·use-potion·evolve`, `GET·POST /pets/transfer-exp(/preview)` |
| 장비 · 스킨 · 상점 | `PUT·DELETE /pets/:id/equipments/:slotNo`, `POST /equipments/salvage`, `GET /skins`, `PUT /pets/:id/skin`, `GET /shop/items`, `POST /shop/buy` |
| 뽑기 | `GET /gacha/pools`, `POST /gacha/pools/:id/draw`, `GET /gacha/history` |
| 미니게임 | `GET /stages`, `POST /game/start`, `/game/:runId/finish`, `/game/:runId/abort`, `GET /stat-upgrades`, `POST /stat-upgrades/:code`, `GET /ranking`, `GET /mails` |

전체 명세는 [`docs/db/API_spec_v1.md`](docs/db/API_spec_v1.md)에 있습니다. 응답 형식은 `{ ok: true, data }` / `{ ok: false, error: { code, message } }` 입니다.

---

## 5. 데이터베이스

- PostgreSQL 16, **테이블 30개 + 뷰 1개**(`v_weekly_ranking`, `game_run`에서 바로 주간 순위 계산)
- CHECK 제약 58개(음수·범위·허용 값), 외래키 44개(CASCADE / RESTRICT / SET NULL로 삭제 동작 구분)
- 보상 중복 지급·대표 펫 2마리·게임 시작 중복 결제는 부분 유니크 인덱스로 DB에서 막음
- 스키마 변경은 `server/src/db/migrations/`에 순번 파일(001~129)로 추가하고 `npm run db:init`이 아직 적용 안 된 것만 넣음

자세한 구조와 규칙: [`docs/db/DB_current.md`](docs/db/DB_current.md)
ERD: [`server/src/db/erd/ERD_v2_1_overview.png`](server/src/db/erd/ERD_v2_1_overview.png)(관계) · [`ERD_v2_2_detail.png`](server/src/db/erd/ERD_v2_2_detail.png)(컬럼)

---

## 6. 실행 방법

Node.js 24와 Docker Desktop이 필요합니다. 아래 명령은 Windows PowerShell 기준이며, 처음 실행할 때 패키지를 내려받을 인터넷 연결이 필요합니다.

### 처음 한 번 설정

```powershell
# 1) 서버 패키지 설치 + 환경 파일
cd server
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
cd ..

# 2) PostgreSQL 시작
docker compose -f server/src/db/docker-compose.yml up -d db
docker compose -f server/src/db/docker-compose.yml exec db pg_isready -h 127.0.0.1 -U doroom -d doroom

# 3) 테이블·초기 데이터·마이그레이션 적용 (accepting connections 가 뜬 뒤)
cd server
npm run db:init
cd ..
```

`server/.env`의 `DATABASE_URL`은 docker-compose의 DB 계정(doroom/doroom)과 맞춰져 있습니다. 테스트 계정 선택을 쓰려면 `DEMO_ACCOUNT_LOGIN=true`가 필요합니다.

### 실행

```powershell
docker compose -f server/src/db/docker-compose.yml up -d db   # DB
docker compose up -d --build                                  # 웹 (http://127.0.0.1:8080)
cd server
npm run start                                                 # API (http://localhost:3000)
```

브라우저에서 [http://127.0.0.1:8080](http://127.0.0.1:8080)을 열고 `kim` 또는 `lee`를 선택합니다. [http://localhost:3000/health](http://localhost:3000/health)에서 `"ok": true`가 보이면 API와 DB가 연결된 상태입니다.

개발 중에는 `client` 폴더에서 `npm install` 후 `npm run dev`(Vite 개발 서버), `server` 폴더에서 `npm run dev`(파일 저장 시 자동 재시작)를 쓸 수 있습니다.

```powershell
# 종료
docker compose down
docker compose -f server/src/db/docker-compose.yml stop db
```

---

## 7. 테스트

| 명령 | 내용 |
| --- | --- |
| `cd client && npm test` | 마이룸 이동·충돌, 펫 데이터, 미니게임(스테이지·전투·스킬·정산·강화·랭킹) 테스트 |
| `cd client && npm run typecheck` | TypeScript 타입 검사 (Docker 빌드에도 포함) |
| `cd server && npm run smoke` | 서버를 켠 상태에서 가입·로그인 → 셀 증감과 잔액 = 기록 합계 → 펫 경험치·전투 능력치·출전 조건 → 가방 → 우편 수령(중복 차단) → 스테이지 잠금·해금 → 게임 시작·종료·보상(조작·중복 정산 차단) → 무한 모드·강화·랭킹까지 API를 실제로 호출해 ✅/❌ 출력 |

---

## 8. 팀 구성과 역할

| 이름 | 역할 |
| --- | --- |
| 양창규 | 도로팜(펫 마이룸) 구현 — 펫 창·상점·성장·경험치 전승·스킨 이펙트, DB 설계·정리 |
| 남궁길 | 도로팜(펫 마이룸) 구현 — 펫 돌봄·펫 정원·펫/스킨 그림 |
| 신석훈 | 미니게임 스테이지 모드 구현 |
| 도기범 | 미니게임 무한 모드 구현 |
| 박상욱 | 테스트 및 피드백 |
| 염유민 | 발표자료 제작 및 발표 |
