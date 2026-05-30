"""설정 로딩 (.env 지원) — 로컬 llama(Ollama) 전용.

python-dotenv가 설치되어 있으면 사용하고, 없으면 직접 .env를 파싱한다.
분류는 Ollama 로만 수행하며, 서버 연결 실패는 classifier.preflight() 가
시작 시점에 처리한다.
"""
from __future__ import annotations

import os
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(_PROJECT_ROOT / ".env")
        return
    except Exception:
        pass
    # 최소 수동 파서 (python-dotenv 미설치 시)
    env_path = _PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

# 로컬 Ollama 서버 주소
OLLAMA_HOST: str = os.environ.get("OLLAMA_HOST", "http://localhost:11434").strip()

# 분류에 사용할 ollama 모델 (기본: qwen2.5-coder:7b)
LLM_MODEL: str = os.environ.get("LLM_MODEL", "qwen2.5-coder:7b").strip()
