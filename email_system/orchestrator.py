"""오케스트레이터: 멀티 에이전트 병렬 실행 + 리포트 생성."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List

from . import agent, classifier, config, tools
from .models import Category, ProcessResult


def run(num_agents: int = 5, reset: bool = True) -> List[ProcessResult]:
    """메일을 가져와 여러 에이전트로 '병렬' 처리한다.

    num_agents 개의 워커가 동시에 서로 다른 메일을 잡아 처리한다.
    """
    classifier.preflight()  # Ollama 연결 불가 시 시작 시점에 실패
    tools.init_local_data(reset=reset)

    raw_list = tools.fetch_emails()
    emails = [tools.format_email(r) for r in raw_list]

    results: List[ProcessResult] = []
    with ThreadPoolExecutor(max_workers=num_agents) as pool:
        futures = {
            pool.submit(agent.process_email, email, idx % num_agents): email
            for idx, email in enumerate(emails)
        }
        for fut in as_completed(futures):
            results.append(fut.result())

    # 수신 시간 순으로 정렬해 보기 좋게
    results.sort(key=lambda r: r.email.received_at)
    return results


def build_report(results: List[ProcessResult]) -> str:
    """처리 결과 리포트 문자열 생성."""
    decision = [r for r in results if r.category == Category.DECISION_NEEDED]
    auto_replies = [r for r in results if r.reply_sent]
    schedule_added = [r for r in results if r.schedule_added]
    simple_notes = [r for r in results if r.category == Category.DECISION_NOT_NEEDED]
    existing_spam = [r for r in results if r.category == Category.SPAM and not r.new_spam]
    new_spam = [r for r in results if r.new_spam]

    lines: List[str] = []
    add = lines.append

    engine = f"Ollama ({config.LLM_MODEL})"

    add("=" * 64)
    add("📬 멀티 에이전트 이메일 처리 리포트")
    add("=" * 64)
    add(f"총 처리 메일: {len(results)}건  |  분류 엔진: {engine}")
    add("")

    add("🟥 의사결정 필요 항목")
    if decision:
        for r in decision:
            add(f"   • {r.detail}")
    else:
        add("   없음")
    add("")

    add("📅 추가된 일정")
    if schedule_added:
        for r in schedule_added:
            add(f"   • {r.detail}")
    else:
        add("   없음")
    add("")

    add("✉️  자동 답장 완료된 건")
    if auto_replies:
        for r in auto_replies:
            add(f"   • {r.email.sender_name} <{r.email.sender_email}> | {r.email.subject}")
    else:
        add("   없음")
    add("")

    add("🔔 단순 알림 (Simple Notification) — 추가 조치 불필요")
    if simple_notes:
        for r in simple_notes:
            add(f"   • {r.email.subject}")
    else:
        add("   없음")
    add("")

    add("🚫 기존 스팸 DB 건 처리 완료")
    if existing_spam:
        for r in existing_spam:
            add(f"   • {r.email.sender_email} ({r.email.sender_name})")
    else:
        add("   없음")
    add("")

    add("🆕 신규 스팸 sender 발견 → 스팸 JSON에 자동 추가됨")
    if new_spam:
        for r in new_spam:
            add(f"   • {r.email.sender_email} ({r.email.sender_name})")
    else:
        add("   없음")
    add("")

    # 처리 상세 (에이전트별 로그)
    add("-" * 64)
    add("🧵 에이전트 처리 상세")
    add("-" * 64)
    for r in results:
        add(f"[agent-{r.agent_id}] {r.email.short()}")
        add(f"          분류: {r.category.value} ({r.via}) | 액션: {r.action}")
    add("=" * 64)

    return "\n".join(lines)
