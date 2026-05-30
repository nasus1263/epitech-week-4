# 멀티 에이전트 이메일 처리 시스템

더미 이메일을 **분류**하고 분류별 **액션**까지 수행하는 **멀티 에이전트 + 툴(Function Call)** 시스템 (Python).

## 실행 결과 예시

```text
================================================================
📬 멀티 에이전트 이메일 처리 리포트
================================================================
총 처리 메일: 10건  |  분류 엔진: Ollama (qwen2.5-coder:7b)

🟥 의사결정 필요 항목
   • Q1 마케팅 예산 승인 요청 — 결정 필요 (메일 내용이 예산 승인이 필요한 사항이며, 내일까지 결정을 내려야 하는 내용입니다.)
   • [일정 충돌] 김민수님이 2025-05-31 10:00~11:00 미팅 요청. 기존 일정 '기존 팀 스탠드업'(10:00~11:00)와 충돌.

📅 추가된 일정
   • 일정 추가: 2025-05-31 14:00~15:00 / 발신 저장: thread-1005_msg-1005.json

✉️  자동 답장 완료된 건
   • 이서연 <seoyeon.lee@client.com> | 내일 오후 2시~3시 미팅 가능하신가요?
   • 최영업 <sales@partner.com> | 제품 소개 자료 요청드립니다

🔔 단순 알림 (Simple Notification) — 추가 조치 불필요
   • 주간 서버 점검 완료 보고

🚫 기존 스팸 DB 건 처리 완료
   • winner@free-money.biz (Lottery Center)

🆕 신규 스팸 sender 발견 → 스팸 JSON에 자동 추가됨
   • sales@pillsdiscount.ru (Cheap Pharma)
   • prince@free-money.biz (Prince Scammer)

----------------------------------------------------------------
🧵 에이전트 처리 상세
----------------------------------------------------------------
[agent-0] [thread-1001] Lottery Center <winner@free-money.biz> | 축하합니다! 당신이 100만 달러에 당첨되었습니다!!!
          분류: 스팸 (ollama) | 액션: 기존 스팸 DB 건 — 처리 완료(차단 유지)
[agent-1] [thread-1002] Cheap Pharma <sales@pillsdiscount.ru> | 70% 할인 viagra 특가 세일
          분류: 스팸 (ollama) | 액션: 신규 스팸 sender 발견 → 스팸 JSON에 자동 추가됨
[agent-2] [thread-1003] GitHub <notifications@github.com> | [no-reply] 빌드가 성공적으로 완료되었습니다
          분류: 응답 불필요 (ollama) | 액션: 응답하지 않음
[agent-3] [thread-1004] 박지훈 팀장 <jihoon.park@myteam.com> | Q1 마케팅 예산 승인 요청 — 결정 필요
          분류: 의사결정 필요 (ollama) | 액션: 나에게 알림 (의사결정 필요 메일 도착)
[agent-4] [thread-1005] 이서연 <seoyeon.lee@client.com> | 내일 오후 2시~3시 미팅 가능하신가요?
          분류: 자동 답장 가능 (ollama) | 액션: 자동 답장 완료 (미팅 수락) + 일정 추가
[agent-0] [thread-1006] 김민수 <minsu.kim@client.com> | 내일 오전 10시~11시 통화 가능할까요?
          분류: 의사결정 필요 (ollama) | 액션: 나에게 알림 (일정 충돌 — 의사결정 필요)
[agent-1] [thread-1007] HR팀 <hr@myteam.com> | [공지] 사내 체육대회 안내 (참고용)
          분류: 응답 불필요 (ollama) | 액션: 응답하지 않음
[agent-2] [thread-1008] Prince Scammer <prince@free-money.biz> | 긴급: 유산 상속 안내
          분류: 스팸 (ollama) | 액션: 신규 스팸 sender 발견 → 스팸 JSON에 자동 추가됨
[agent-3] [thread-1009] 정관리 <admin@myteam.com> | 주간 서버 점검 완료 보고
          분류: 의사결정 불필요 (ollama) | 액션: 단순 알림 (추가 조치 불필요)
[agent-4] [thread-1010] 최영업 <sales@partner.com> | 제품 소개 자료 요청드립니다
          분류: 자동 답장 가능 (ollama) | 액션: 자동 답장 완료 (접수 회신)
================================================================
```

## 사용 방법 (Quick Start)

```bash
# 1) 로컬 Ollama 준비 (https://ollama.com)
ollama serve                # 서버 실행
ollama pull qwen2.5-coder:7b  # 분류용 모델 받기 (기본값)

# 2) 의존성 설치
pip install -r requirements.txt

# 3) 환경 변수 템플릿 복사 (필요 시 모델/호스트 수정)
cp .env.example .env        # Windows PowerShell: Copy-Item .env.example .env

# 4) 실행
python main.py
```

**분류 엔진**: 분류는 로컬 llama(Ollama)로 수행합니다. Ollama 구조화 출력(format=JSON 스키마)으로
5분류하며, `auto_reply` 인 경우 답장 초안도 생성합니다. Ollama 서버에 연결할 수 없거나 모델이
설치되어 있지 않으면 **시작 시점에 실패**합니다. 모델/주소는 `.env` 의 `LLM_MODEL`, `OLLAMA_HOST` 로 설정합니다.

### 실행 옵션

```bash
python main.py              # 에이전트 5개로 병렬 처리 (기본)
python main.py --agents 3   # 에이전트 개수 지정
python main.py --no-reset   # 로컬 데이터 초기화 없이 누적 실행
```

## 동작 흐름

1. **메일 가져오기** (`tools.fetch_emails`) — 더미 메일 데이터 반환
2. **포맷 변환** (`tools.format_email`) — raw → `Email` 객체
3. **멀티 에이전트 병렬 처리** (`orchestrator.run`) — `ThreadPoolExecutor` 로 여러 메일을 동시 처리
4. **분류** (`classifier.classify`) — 로컬 **Ollama 구조화 출력**으로 5가지 중 하나로 분류.
   `auto_reply` 인 경우 LLM 이 답장 초안도 함께 생성
5. **분류별 액션** (`agent.process_email`) — 분류표대로 툴 호출
6. **리포트** (`orchestrator.build_report`) — 처리 결과 리포트 출력

## 5가지 분류 & 액션

| 분류 | 액션 |
|---|---|
| 스팸 | 로컬 스팸 DB 확인 → 미등록이면 등록 |
| 응답 불필요 | 응답 안 함 |
| 의사결정 필요 | 나에게 알림 |
| 의사결정 불필요 | 단순 알림 |
| 자동 답장 가능 | 답장 전송 (로컬 `sent/` 저장) |

> 미팅 시간 요청은 **스케줄 충돌**을 확인해서, 비어 있으면 자동 수락 답장 + 일정 추가,
> 충돌이면 **의사결정 필요**로 에스컬레이션하여 나에게 알림.

## 툴 (Function Call)

`email_system/tools.py`
- `fetch_emails` — 더미 메일 가져오기
- `format_email` — raw 메일 → 처리용 포맷 변환
- `send_reply` — 답장 전송 (로컬 sent 저장)
- `update_schedule` / `check_schedule` — 스케줄 업데이트/충돌 확인
- `update_spam_list` / `check_spam` — 스팸 리스트 업데이트/확인
- `notify_me` — 나에게 알림

> 병렬 에이전트가 공유 JSON에 동시에 쓰므로 모든 쓰기는 `threading.Lock` 으로 보호.

## 로컬 데이터 (`email_system/data/`)

- `spam_db.json` — 스팸 sender 목록
- `schedule.json` — 내 일정
- `notifications.json` — 나에게 온 알림 로그
- `sent/` — 발신(답장) 메일 저장소

## 구조

저장소 루트 기준 경로입니다.

```
.
├── main.py                    # 엔트리포인트
├── requirements.txt           # ollama, python-dotenv
└── email_system/
    ├── config.py              # .env 로딩 (OLLAMA_HOST / LLM_MODEL)
    ├── models.py              # Email / Classification / ProcessResult / Category
    ├── dummy_data.py          # 더미 메일 + 시드 데이터
    ├── tools.py               # 툴(Function Call)
    ├── classifier.py          # 분류 엔진 (Ollama 전용)
    ├── agent.py               # 메일 1통 처리 에이전트
    └── orchestrator.py        # 병렬 실행 + 리포트
```
