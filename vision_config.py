"""视觉模块配置 —— 角色 B：视觉与 OCR 全栈。

API key 通过环境变量 DASHSCOPE_API_KEY 传入，不要硬编码。
"""

import os

# -- 模型配置 ----------------------------------------------------------------
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_WORKSPACE_ID = os.getenv("DASHSCOPE_WORKSPACE_ID", "")
BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
MODEL = "qwen3.5-omni-flash"

# -- 拍照参数 ----------------------------------------------------------------
PHOTO_TIMEOUT = 30          # 拍照超时（秒），含 ISP 冷启动
OUTPUT_DIR = "captures"     # 图片保存目录
HISTORY_FILE = "captures/history.json"  # 拍照历史记录

# -- API 调用参数 ------------------------------------------------------------
MAX_TOKENS = 1024
TEMPERATURE = 0.3           # 低温度让 OCR 输出更稳定

# -- System Prompt -----------------------------------------------------------
SYSTEM_PROMPT = """你是 AI 眼镜的视觉助手。请完成以下两项任务：

1. 【OCR 文字提取】提取图片中出现的所有文字，按原文顺序输出。
   中英文混合时各自保持原文。无文字或无法辨识时回复「无文字」。
   如文字模糊、倾斜或被遮挡，请在对应的文字后标注 [存疑]。

2. 【图片描述】描述这张图片的内容：
   - 场景类型（室内/室外/书本/屏幕/物体/人物等）
   - 主要物体或内容
   - 关键细节（颜色、文字、布局等）
   用中文回复，控制在 200 字以内。

请严格按以下格式回复，不要添加额外说明：
---OCR---
<文字内容，或「无文字」>
---DESC---
<描述内容>"""
