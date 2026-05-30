"""에이전트가 사용하는 툴(Function Call) 모음.

- fetch_emails:        더미 메일 가져오기
- format_email:        raw 메일 데이터 → 처리하기 편한 Email 포맷으로 변환
- send_reply:          답장 전송 (로컬 sent/ 에 저장)
- update_schedule:     스케줄 업데이트
- check_schedule:      스케줄 충돌 확인
- check_spam / update_spam_list:  스팸 리스트 확인/업데이트
- notify_me:           나에게 알림

병렬 에이전트가 공유 JSON 파일에 동시에 쓰므로 모든 쓰기는 Lock 으로 보호한다.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from . import dummy_data
from .models import Email

# ---------------------------------------------------------------------------
# 로컬 데이터 경로
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parent / "data"
SENT_DIR = DATA_DIR / "sent"
SPAM_DB_PATH = DATA_DIR / "spam_db.json"
SCHEDULE_PATH = DATA_DIR / "schedule.json"
NOTIFY_PATH = DATA_DIR / "notifications.json"

# 공유 자원 보호용 락 (파일별)
_spam_lock = threading.Lock()
_schedule_lock = threading.Lock()
_notify_lock = threading.Lock()
_sent_lock = threading.Lock()


# ---------------------------------------------------------------------------
# 초기화
# ---------------------------------------------------------------------------
def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def init_local_data(reset: bool = True) -> None:
    """로컬 데이터(스팸 DB, 스케줄, sent 폴더, 알림)를 초기화한다."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SENT_DIR.mkdir(parents=True, exist_ok=True)

    if reset or not SPAM_DB_PATH.exists():
        _write_json(SPAM_DB_PATH, dummy_data.SEED_SPAM_DB)
    if reset or not SCHEDULE_PATH.exists():
        _write_json(SCHEDULE_PATH, dummy_data.SEED_SCHEDULE)
    if reset or not NOTIFY_PATH.exists():
        _write_json(NOTIFY_PATH, {"notifications": []})
    if reset:
        for f in SENT_DIR.glob("*.json"):
            f.unlink()


# ---------------------------------------------------------------------------
# 메일 가져오기 + 포맷 변환
# ---------------------------------------------------------------------------
def fetch_emails() -> List[dict]:
    """메일 가져오기 툴. 더미 메일 목록(dummy_data.RAW_EMAILS)을 반환한다."""
    return list(dummy_data.RAW_EMAILS)


def _parse_from(value: str):
    """'이름 <email>' 헤더를 (이름, 이메일)로 분해."""
    m = re.match(r"\s*(.*?)\s*<(.+?)>\s*$", value)
    if m:
        return m.group(1).strip(), m.group(2).strip().lower()
    return value.strip(), value.strip().lower()


def format_email(raw: dict) -> Email:
    """포맷 변환 툴: raw 메일 데이터 → Email 객체."""
    headers = {h["name"].lower(): h["value"] for h in raw["payload"]["headers"]}
    sender_name, sender_email = _parse_from(headers.get("from", ""))

    to_value = headers.get("to", "")
    recipients = to_value if isinstance(to_value, list) else [to_value]

    received = datetime.fromtimestamp(int(raw["internalDate"]) / 1000).isoformat()

    return Email(
        message_id=raw["id"],
        thread_id=raw["threadId"],
        sender_name=sender_name,
        sender_email=sender_email,
        subject=headers.get("subject", ""),
        body=raw.get("payload", {}).get("body", ""),
        recipients=recipients,
        received_at=received,
    )


# ---------------------------------------------------------------------------
# 스팸 리스트 툴
# ---------------------------------------------------------------------------
def check_spam(sender_email: str) -> bool:
    """로컬 스팸 DB에 sender가 이미 등록되어 있으면 True."""
    with _spam_lock:
        db = _read_json(SPAM_DB_PATH)
    return any(s["email"].lower() == sender_email.lower() for s in db["spammers"])


def update_spam_list(sender_email: str, sender_name: str) -> bool:
    """스팸 sender 등록. 신규 등록이면 True, 이미 있으면 False."""
    with _spam_lock:
        db = _read_json(SPAM_DB_PATH)
        if any(s["email"].lower() == sender_email.lower() for s in db["spammers"]):
            return False
        db["spammers"].append({
            "email": sender_email,
            "name": sender_name,
            "added_at": datetime.now().isoformat(timespec="seconds"),
        })
        _write_json(SPAM_DB_PATH, db)
    return True


# ---------------------------------------------------------------------------
# 스케줄 툴
# ---------------------------------------------------------------------------
def check_schedule(date: str, start: str, end: str) -> Optional[dict]:
    """요청 시간대가 기존 일정과 충돌하면 충돌 이벤트를 반환, 없으면 None."""
    with _schedule_lock:
        sched = _read_json(SCHEDULE_PATH)
    for ev in sched["events"]:
        if ev["date"] != date:
            continue
        if start < ev["end"] and ev["start"] < end:  # 시간대 겹침
            return ev
    return None


def update_schedule(title: str, date: str, start: str, end: str) -> dict:
    """스케줄 업데이트 툴: 새 일정 추가."""
    event = {"title": title, "date": date, "start": start, "end": end}
    with _schedule_lock:
        sched = _read_json(SCHEDULE_PATH)
        sched["events"].append(event)
        _write_json(SCHEDULE_PATH, sched)
    return event


# ---------------------------------------------------------------------------
# 답장 툴
# ---------------------------------------------------------------------------
def send_reply(email: Email, body: str) -> Path:
    """답장 전송 툴. 더미이므로 로컬 sent/ 에 발신 메일을 저장한다.

    thread_id 를 사용해 같은 스레드에 답장하는 형태를 흉내 낸다.
    """
    sent_mail = {
        "in_reply_to": email.message_id,
        "thread_id": email.thread_id,
        "to": email.sender_email,
        "to_name": email.sender_name,
        "subject": f"Re: {email.subject}",
        "body": body,
        "sent_at": datetime.now().isoformat(timespec="seconds"),
    }
    path = SENT_DIR / f"{email.thread_id}_{email.message_id}.json"
    with _sent_lock:
        _write_json(path, sent_mail)
    return path


# ---------------------------------------------------------------------------
# 알림 툴
# ---------------------------------------------------------------------------
def notify_me(message: str, level: str = "info") -> None:
    """나에게 알림. notifications.json 에 누적 기록한다."""
    with _notify_lock:
        data = _read_json(NOTIFY_PATH)
        data["notifications"].append({
            "level": level,  # info | action_required
            "message": message,
            "at": datetime.now().isoformat(timespec="seconds"),
        })
        _write_json(NOTIFY_PATH, data)


# ---------------------------------------------------------------------------
# 조회 헬퍼 (리포트용)
# ---------------------------------------------------------------------------
def load_spam_db() -> dict:
    return _read_json(SPAM_DB_PATH)


def load_schedule() -> dict:
    return _read_json(SCHEDULE_PATH)
