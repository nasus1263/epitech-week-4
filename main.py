"""멀티 에이전트 이메일 처리 시스템 — 실행 엔트리포인트.

사용법:
    python main.py                # 기본: 에이전트 5개로 병렬 처리
    python main.py --agents 3     # 에이전트 개수 지정
    python main.py --no-reset     # 로컬 데이터(스팸DB/스케줄) 초기화 없이 누적 실행
"""
from __future__ import annotations

import argparse
import sys

# Windows 콘솔(cp949)에서도 이모지/한글이 깨지지 않도록 UTF-8로 출력
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from email_system import orchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="멀티 에이전트 이메일 처리 시스템")
    parser.add_argument("--agents", type=int, default=5, help="병렬 에이전트 개수 (기본 5)")
    parser.add_argument("--no-reset", action="store_true", help="로컬 데이터 초기화 생략")
    args = parser.parse_args()

    try:
        results = orchestrator.run(num_agents=args.agents, reset=not args.no_reset)
    except RuntimeError as exc:
        print(f"[설정 오류] {exc}", file=sys.stderr)
        raise SystemExit(1)
    print(orchestrator.build_report(results))


if __name__ == "__main__":
    main()
