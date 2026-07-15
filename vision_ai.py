"""视觉 AI 调用层 —— Qwen3.5-Omni-Flash（DashScope OpenAI 兼容接口）。

一次 API 调用同时完成 OCR 文字提取 + 场景描述。
"""

import base64
from openai import OpenAI
from vision_config import DASHSCOPE_API_KEY, DASHSCOPE_WORKSPACE_ID, BASE_URL, MODEL, SYSTEM_PROMPT, MAX_TOKENS, TEMPERATURE

_client = None


def _get_client() -> OpenAI:
    """延迟创建 client（避免 import 时因缺 API key 而崩溃）。"""
    global _client
    if _client is None:
        key = DASHSCOPE_API_KEY
        if not key:
            raise RuntimeError(
                "未设置 DASHSCOPE_API_KEY 环境变量。\n"
                "PowerShell: $env:DASHSCOPE_API_KEY=\"sk-...\"\n"
                "CMD:       set DASHSCOPE_API_KEY=sk-..."
            )
        extra_headers = {}
        if DASHSCOPE_WORKSPACE_ID:
            extra_headers["X-DashScope-WorkSpace"] = DASHSCOPE_WORKSPACE_ID
        _client = OpenAI(api_key=key, base_url=BASE_URL, default_headers=extra_headers)
    return _client


def analyze(image_path: str) -> dict:
    """分析一张图片，返回 {"ocr_text": str, "description": str}。"""
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()

    resp = _get_client().chat.completions.create(
        model=MODEL,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                },
                {"type": "text", "text": SYSTEM_PROMPT},
            ],
        }],
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
    )

    text = resp.choices[0].message.content or ""
    return _parse_response(text)


def _parse_response(text: str) -> dict:
    """解析模型回复中的 OCR 和描述部分。"""
    ocr_text = ""
    desc = ""

    if "---OCR---" in text and "---DESC---" in text:
        try:
            parts = text.split("---OCR---", 1)[1].split("---DESC---", 1)
            ocr_text = parts[0].strip()
            desc = parts[1].strip() if len(parts) > 1 else ""
        except (IndexError, ValueError):
            desc = text.strip()
    else:
        # fallback：格式不符时整个回复当描述
        desc = text.strip()

    return {"ocr_text": ocr_text, "description": desc}


# -- 测试入口（直接运行本文件时用本地图片测试） --------------------------------
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python vision_ai.py <图片路径>")
        sys.exit(1)
    result = analyze(sys.argv[1])
    print("=== OCR ===")
    print(result["ocr_text"] or "(未检测到文字)")
    print("\n=== 场景描述 ===")
    print(result["description"])
