"""大模型基础调用 demo（不依赖数据库，独立可跑）。

用法（在 backend 目录下）：
    python scripts/demo_llm.py                 # 用 .env 里配置的模型
    python scripts/demo_llm.py --provider mock # 没有密钥时先验证链路
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from core.config import settings  # noqa: E402
from services.llm.factory import available_providers, get_llm_client  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default=None, help="用于本次调用的模型提供方")
    parser.add_argument("--question", default="用一句话介绍你能帮零售门店运营做什么")
    args = parser.parse_args()

    provider = args.provider or settings.LLM_PROVIDER
    print("== 大模型调用 demo ==")
    print(f"提供方：{provider}（可选：{', '.join(available_providers())}）")
    print(f"模型：{settings.LLM_MODEL}")
    print(f"接口地址：{settings.LLM_BASE_URL}")
    print(f"API Key：{'已配置' if settings.LLM_API_KEY else '未配置'}")

    if provider != "mock" and not settings.LLM_API_KEY:
        print("\n[提示] 还没有填写 LLM_API_KEY，无法真正请求 DeepSeek。")
        print("      先在 .env 里填 LLM_API_KEY，再重新运行本脚本。")
        print("      现在先用 mock 模式验证调用链路：\n")

    client = get_llm_client(provider if (settings.LLM_API_KEY or provider == "mock") else "mock")
    messages = [
        {"role": "system", "content": "你是零售企业内部的 AI 运营助手，回答简洁。"},
        {"role": "user", "content": args.question},
    ]

    try:
        result = client.chat(messages)
    except Exception as exc:
        print(f"[失败] 调用出错：{type(exc).__name__}: {exc}")
        return 1

    print(f"\n--- 模型返回（provider={result.provider}, model={result.model}）---")
    print(result.content)
    if result.usage:
        print(f"\nToken 用量：{result.usage}")
    print("\n调用成功，链路正常。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
