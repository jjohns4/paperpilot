"""Tests for the safe provider configuration smoke script."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys


def test_check_provider_config_script_does_not_reveal_secrets() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env.update(
        {
            "QA_PROVIDER": "dashscope",
            "PAPER_MAP_PROVIDER": "dashscope",
            "EMBEDDING_PROVIDER": "dashscope",
            "QA_MODEL": "qwen-plus",
            "PAPER_MAP_MODEL": "qwen-plus",
            "EMBEDDING_MODEL": "text-embedding-v4",
            "EMBEDDING_DIMENSION": "1536",
            "DASHSCOPE_BASE_URL": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "DASHSCOPE_API_KEY": "super-secret-key",
            "PAPERPILOT_OUTBOUND_PROXY": "http://127.0.0.1:7899",
            "PAPERPILOT_TRUST_ENV_PROXY": "false",
        }
    )

    result = subprocess.run(
        [sys.executable, "scripts/check_provider_config.py"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )

    assert "super-secret-key" not in result.stdout
    payload = json.loads(result.stdout)
    assert payload == {
        "qa_provider": "dashscope",
        "paper_map_provider": "dashscope",
        "embedding_provider": "dashscope",
        "qa_model": "qwen-plus",
        "paper_map_model": "qwen-plus",
        "embedding_model": "text-embedding-v4",
        "embedding_dimension": 1536,
        "dashscope_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "dashscope_api_key_present": True,
        "paperpilot_outbound_proxy_configured": True,
        "paperpilot_trust_env_proxy": False,
    }
