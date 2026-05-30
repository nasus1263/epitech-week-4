"""이메일 분류 엔진 — 로컬 llama(Ollama) 전용.

분류는 Ollama 구조화 출력(format=JSON 스키마)으로 수행한다.
Ollama 서버에 연결할 수 없거나 모델이 없으면 preflight() 가 시작 시점에 실패시킨다.

5가지 분류:
  1. 스팸 메일
  2. 응답이 불필요한 메일
  3. 의사결정이 필요한 메일
  4. 의사결정이 필요하지 않은 메일
  5. 자동 답장이 가능한 메일
"""
from __future__ import annotations

import json
import re
import threading
from typing import Optional, Tuple

from . import config
from .models import Category, Classification, Email

# ---------------------------------------------------------------------------
# 미팅 시간대 추출 (스케줄 충돌 확인에 필요 — 결정적 정규식)
# ---------------------------------------------------------------------------
TIME_RANGE_RE = re.compile(r"(\d{1,2}):(\d{2})\s*[~\-]\s*(\d{1,2}):(\d{2})")
MEETING_KEYWORDS = ["미팅", "통화", "회의", "가능하신가요", "가능하실까요", "가능할까요"]
TOMORROW = "2025-05-31"  # 더미 기준 '내일'


def _contains(text: str, words) -> bool:
    return any(w.lower() in text.lower() for w in words)


def extract_meeting_slot(email: Email) -> Optional[Tuple[str, str, str]]:
    """미팅 요청 시간대 추출. (date, start, end) 또는 None."""
    text = f"{email.subject} {email.body}"
    if not _contains(text, MEETING_KEYWORDS):
        return None
    m = TIME_RANGE_RE.search(text)
    if not m:
        return None
    start = f"{int(m.group(1)):02d}:{m.group(2)}"
    end = f"{int(m.group(3)):02d}:{m.group(4)}"
    return TOMORROW, start, end


# ---------------------------------------------------------------------------
# LLM 분류 (Ollama 구조화 출력)
# ---------------------------------------------------------------------------
_KEY_TO_CATEGORY = {
    "spam": Category.SPAM,
    "no_reply": Category.NO_REPLY,
    "decision_needed": Category.DECISION_NEEDED,
    "decision_not_needed": Category.DECISION_NOT_NEEDED,
    "auto_reply": Category.AUTO_REPLY,
}

_SYSTEM_PROMPT = """당신은 이메일을 정확히 한 가지로 분류하는 비서입니다.
반드시 주어진 JSON 스키마에 맞는 JSON 만 출력하세요.

분류 기준:
- spam: 광고/사기/피싱/불필요한 홍보 메일.
- no_reply: 발신 전용이거나 회신이 금지/불필요하다고 명시된 자동 알림.
- decision_needed: 내가 승인/선택/결정을 내려야 하는 메일(예: 예산안 선택, 결재).
- decision_not_needed: 단순 공지/보고/참고용이라 별도 조치가 필요 없는 메일.
- auto_reply: 정형화된 요청(미팅 시간 문의, 자료 요청 등)으로 정중히 자동 답장이 가능한 메일.

auto_reply 로 분류하면 draft_reply 에 한국어 답장 초안을 작성하세요.
그 외 분류는 draft_reply 를 비워 두세요."""

# Ollama format= 에 넘길 JSON 스키마
_CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": list(_KEY_TO_CATEGORY.keys()),
        },
        "reason": {"type": "string"},
        "draft_reply": {"type": "string"},
    },
    "required": ["category", "reason"],
}

_client = None
_client_lock = threading.Lock()


def _get_client():
    """Ollama 클라이언트를 lazy 하게 생성한다."""
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                import ollama  # 지연 임포트
                _client = ollama.Client(host=config.OLLAMA_HOST)
    return _client


def _user_content(email: Email) -> str:
    return (
        f"발신자: {email.sender_name} <{email.sender_email}>\n"
        f"제목: {email.subject}\n"
        f"본문: {email.body}"
    )


def _to_classification(data: dict) -> Classification:
    category = _KEY_TO_CATEGORY.get(data.get("category", ""), Category.DECISION_NOT_NEEDED)
    return Classification(
        category=category,
        reason=data.get("reason", ""),
        draft_reply=data.get("draft_reply", "") or "",
        via="ollama",
    )


def _parse_json(content: str) -> dict:
    """모델 출력에서 JSON 객체를 견고하게 파싱한다.

    deepseek-r1 같은 추론 모델은 <think>...</think> 를 덧붙일 수 있으므로 제거하고,
    직접 파싱이 안 되면 첫 번째 {...} 블록을 추출해 파싱한다.
    """
    text = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise


def _classify_ollama(email: Email) -> Classification:
    """로컬 llama(Ollama) 모델로 분류. 구조화 출력(format=schema)으로 JSON 강제."""
    client = _get_client()
    resp = client.chat(
        model=config.LLM_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": _user_content(email)},
        ],
        format=_CLASSIFY_SCHEMA,   # JSON 스키마로 출력 강제
        # 추론 모델(deepseek-r1 등)의 think + 한글 출력이 잘리지 않도록 충분한 여유를 둔다.
        options={"temperature": 0, "num_predict": 8192, "num_ctx": 16384},
    )
    # ollama 응답은 버전에 따라 속성/딕셔너리 접근이 다를 수 있어 모두 대응
    message = getattr(resp, "message", None) or resp["message"]
    content = getattr(message, "content", None) or message["content"]
    return _to_classification(_parse_json(content))


# ---------------------------------------------------------------------------
# 공개 API
# ---------------------------------------------------------------------------
def _available_model_names(listing) -> set:
    models = getattr(listing, "models", None)
    if models is None and isinstance(listing, dict):
        models = listing.get("models", [])
    names = set()
    for m in models or []:
        for attr in ("model", "name"):
            n = getattr(m, attr, None) or (m.get(attr) if isinstance(m, dict) else None)
            if n:
                names.add(n)
    return names


def _model_present(target: str, names: set) -> bool:
    if target in names:
        return True
    if ":" in target:           # 태그 명시 시 정확히 일치해야 함
        return False
    # 태그 미명시: 'llama3.1' 이 'llama3.1:latest' 등과 일치하도록 base 비교
    return any(n.split(":")[0] == target for n in names)


def preflight() -> None:
    """Ollama 연결과 모델 존재를 시작 시점에 확인한다. 실패 시 RuntimeError.

    LLM(ollama) 공급이 없으면(서버 미실행 또는 모델 미설치) 여기서 시작이 실패한다.
    """
    try:
        listing = _get_client().list()
    except Exception as exc:
        raise RuntimeError(
            f"Ollama 서버에 연결할 수 없습니다 ({config.OLLAMA_HOST}). "
            f"`ollama serve` 실행을 확인하세요. 원인: {type(exc).__name__}: {exc}"
        )
    names = _available_model_names(listing)
    if not _model_present(config.LLM_MODEL, names):
        raise RuntimeError(
            f"Ollama 모델 '{config.LLM_MODEL}' 을(를) 찾을 수 없습니다. "
            f"`ollama pull {config.LLM_MODEL}` 로 설치하세요. "
            f"사용 가능 모델: {sorted(names) or '없음'}"
        )


def classify(email: Email) -> Classification:
    """이메일 한 통을 Ollama 로 5가지 중 하나로 분류한다."""
    return _classify_ollama(email)
