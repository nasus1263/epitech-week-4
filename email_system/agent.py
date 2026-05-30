"""에이전트: 이메일 한 통을 받아 분류하고 분류별 액션을 수행한다.

각 에이전트는 서로 다른 이메일에 붙어 동시에 같은 로직을 실행한다
(태스크가 다른 게 아니라, 처리할 메일이 여러 개라서 병렬).

분류는 classifier.classify() 가 담당한다.
"""
from __future__ import annotations

from . import classifier, tools
from .models import Category, Email, ProcessResult


def _default_reply(email: Email, note: str = "") -> str:
    """LLM 초안이 없을 때 쓰는 기본 답장 템플릿."""
    return (
        f"안녕하세요 {email.sender_name}님,\n\n"
        f"보내주신 메일 잘 확인했습니다.\n"
        f"{note}\n감사합니다.\n— 자동 응답 에이전트"
    )


def process_email(email: Email, agent_id: int) -> ProcessResult:
    """분류 → 분류별 액션 수행 → 결과 반환."""
    clf = classifier.classify(email)
    category = clf.category
    res = ProcessResult(email=email, category=category, action="",
                        agent_id=agent_id, via=clf.via)

    # ---- 1) 스팸: 로컬 스팸 DB 확인 → 미등록이면 등록 --------------------
    if category == Category.SPAM:
        if tools.check_spam(email.sender_email):
            res.action = "기존 스팸 DB 건 — 처리 완료(차단 유지)"
            res.detail = f"{email.sender_email} 는 이미 스팸 DB에 등록됨"
        else:
            tools.update_spam_list(email.sender_email, email.sender_name)
            res.new_spam = True
            res.action = "신규 스팸 sender 발견 → 스팸 JSON에 자동 추가됨"
            res.detail = f"{email.sender_email} 등록 ({clf.reason})"
        return res

    # ---- 2) 응답 불필요: 아무것도 안 함 ---------------------------------
    if category == Category.NO_REPLY:
        res.action = "응답하지 않음"
        res.detail = f"발신 전용 / 회신 불필요 메일 ({clf.reason})"
        return res

    # ---- 5) 자동 답장 가능 --------------------------------------------
    if category == Category.AUTO_REPLY:
        slot = classifier.extract_meeting_slot(email)
        if slot is not None:
            date, start, end = slot
            conflict = tools.check_schedule(date, start, end)
            if conflict:
                # 일정 충돌 → 의사결정 필요로 에스컬레이션, 나에게 알림
                res.category = Category.DECISION_NEEDED
                msg = (f"[일정 충돌] {email.sender_name}님이 {date} {start}~{end} 미팅 요청. "
                       f"기존 일정 '{conflict['title']}'({conflict['start']}~{conflict['end']})와 충돌.")
                tools.notify_me(msg, level="action_required")
                res.notification = msg
                res.action = "나에게 알림 (일정 충돌 — 의사결정 필요)"
                res.detail = msg
                return res
            # 충돌 없음 → 일정 추가 + 수락 답장 전송
            tools.update_schedule(f"{email.sender_name} 미팅", date, start, end)
            res.schedule_added = True
            note = f"요청하신 {date} {start}~{end} 일정 가능합니다. 해당 시간으로 확정하겠습니다.\n"
            body = clf.draft_reply or _default_reply(email, note)
            path = tools.send_reply(email, body)
            res.reply_sent = True
            res.action = "자동 답장 완료 (미팅 수락) + 일정 추가"
            res.detail = f"일정 추가: {date} {start}~{end} / 발신 저장: {path.name}"
            return res

        # 일반 요청 메일 → 자동 답장 전송 (LLM 초안 우선)
        body = clf.draft_reply or _default_reply(email, "요청하신 내용은 확인 후 처리하겠습니다.\n")
        path = tools.send_reply(email, body)
        res.reply_sent = True
        res.action = "자동 답장 완료 (접수 회신)"
        res.detail = f"발신 저장: {path.name}"
        return res

    # ---- 3) 의사결정 필요: 나에게 알림 --------------------------------
    if category == Category.DECISION_NEEDED:
        msg = f"[의사결정 필요] {email.sender_name}님: {email.subject}"
        tools.notify_me(msg, level="action_required")
        res.notification = msg
        res.action = "나에게 알림 (의사결정 필요 메일 도착)"
        res.detail = f"{email.subject} ({clf.reason})"
        return res

    # ---- 4) 의사결정 불필요: 단순 알림 --------------------------------
    if category == Category.DECISION_NOT_NEEDED:
        msg = f"[단순 알림] {email.sender_name}님의 '{email.subject}' 메일이 있었습니다. 추가 조치 불필요."
        tools.notify_me(msg, level="info")
        res.notification = msg
        res.action = "단순 알림 (추가 조치 불필요)"
        res.detail = f"{email.subject} ({clf.reason})"
        return res

    return res
