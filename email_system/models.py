"""데이터 모델 정의."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional


class Category(str, Enum):
    """이메일 분류 (5가지)."""

    SPAM = "스팸"
    NO_REPLY = "응답 불필요"
    DECISION_NEEDED = "의사결정 필요"
    DECISION_NOT_NEEDED = "의사결정 불필요"
    AUTO_REPLY = "자동 답장 가능"


@dataclass
class Email:
    """정규화된 이메일 한 통.

    더미 메일 필수 필드: 발신자 이름/이메일, 제목, 내용, 수신자,
    수신 시간, thread ID(답장 전송에 필수).
    """

    message_id: str
    thread_id: str
    sender_name: str
    sender_email: str
    subject: str
    body: str
    recipients: List[str]
    received_at: str  # ISO 형식 문자열

    def short(self) -> str:
        return f"[{self.thread_id}] {self.sender_name} <{self.sender_email}> | {self.subject}"


@dataclass
class Classification:
    """이메일 분류 결과."""

    category: Category
    reason: str = ""        # 분류 근거
    draft_reply: str = ""   # 자동 답장용 LLM 초안 (있으면)
    via: str = "ollama"     # 분류에 사용한 엔진


@dataclass
class ProcessResult:
    """에이전트 한 명이 메일 한 통을 처리한 결과."""

    email: Email
    category: Category
    action: str            # 수행한 액션 요약
    detail: str = ""       # 추가 설명
    notification: str = "" # 나에게 보낸 알림 (있으면)
    reply_sent: bool = False
    new_spam: bool = False
    schedule_added: bool = False
    agent_id: Optional[int] = None
    via: str = "ollama"    # 분류에 사용한 엔진

    def to_dict(self) -> dict:
        d = asdict(self)
        d["category"] = self.category.value
        return d
