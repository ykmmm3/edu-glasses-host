#!/usr/bin/env python3
"""AI 眼镜 · 视觉感知模块 —— 角色 B 主程序。

Gradio Web UI：连接眼镜 → 拍照 → AI 分析（OCR + 场景描述）。

用法:
    PowerShell:  $env:DASHSCOPE_API_KEY="sk-..."
    CMD:         set DASHSCOPE_API_KEY=sk-...
    python vision_app.py          # 启动 Gradio，浏览器打开

依赖:
    pip install gradio openai
"""

from __future__ import annotations

import sys
import traceback
from datetime import datetime
from pathlib import Path

import gradio as gr

# 把仓库根加入 sys.path，方便 import edu_notebook
REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from examples.notebooks.edu_notebook import EduSession, EduSessionError
from vision_ai import analyze
from vision_config import OUTPUT_DIR, PHOTO_TIMEOUT
from vision_history import save_record, load_history, delete_record


class VisionApp:
    """视觉应用：管理眼镜会话 + 拍照 + AI 分析。"""

    def __init__(self) -> None:
        self._session: EduSession | None = None

    # -- 连接 ---------------------------------------------------------------

    def connect(self) -> str:
        """连接眼镜，返回状态文本。"""
        try:
            self._session = EduSession(bt="auto", out_dir=OUTPUT_DIR)
            return f"✅ 已连接：{self._session.banner}"
        except EduSessionError as e:
            return f"❌ 连接失败：{e}\n\n请确认：\n1. 眼镜已开机且在系统蓝牙中已配对\n2. 蓝牙已连接（macOS 需蓝牙权限）"
        except Exception as e:
            return f"❌ 未知错误：{e}"

    # -- 拍照 + 分析 --------------------------------------------------------

    def capture_and_analyze(self) -> tuple[str | None, str, str]:
        """拍照 → AI 分析 → 保存记录 → 返回 (图片路径, OCR 文本, 场景描述)。"""
        if self._session is None:
            return None, "⚠️ 请先点击「连接眼镜」", ""

        try:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = self._session.photo(f"vision_{ts}.jpg", timeout=PHOTO_TIMEOUT)

            # AI 分析
            result = analyze(str(path))

            # 保存到历史记录
            try:
                save_record(str(path), result["ocr_text"], result["description"])
            except Exception:
                pass  # 保存失败不影响主流程

            return str(path), result["ocr_text"], result["description"]

        except EduSessionError as e:
            return None, f"❌ 拍照超时或失败：{e}", ""
        except Exception as e:
            traceback.print_exc()
            return None, f"❌ 分析失败：{e}", ""

    # -- 历史记录 -----------------------------------------------------------

    @staticmethod
    def get_history_list() -> list[tuple[str, int]]:
        """返回格式化的下拉选项列表 [(标签, index), ...]。

        标签格式：「2026-07-15 14:30:25 | 明天记得去取快递...」
        """
        records = load_history()
        options = []
        for r in records:
            ts = r.get("timestamp", "")
            # 取 OCR 前 30 字做预览
            ocr_preview = (r.get("ocr_text") or "").replace("\n", " ")[:30]
            preview = ocr_preview or (r.get("description") or "").replace("\n", " ")[:30]
            label = f"{ts}  |  {preview}" if preview else ts
            options.append((label, r["index"]))
        return options

    @staticmethod
    def load_history_record(index: int) -> tuple[str | None, str, str]:
        """根据 index 加载一条历史记录，返回 (photo_path, ocr_text, description)。"""
        records = load_history()
        for r in records:
            if r["index"] == index:
                photo_path = r.get("photo_path", "")
                # 检查文件是否存在
                if photo_path and Path(photo_path).exists():
                    return photo_path, r.get("ocr_text", ""), r.get("description", "")
                else:
                    return None, f"⚠️ 图片文件已不存在：{photo_path}", r.get("description", "")
        return None, "⚠️ 未找到该记录", ""

    @staticmethod
    def remove_history_record(index: int) -> tuple[gr.Dropdown, str, str, str]:
        """删除一条记录，返回更新后的下拉列表 + 清空显示。"""
        try:
            delete_record(index)
        except Exception:
            pass
        new_options = VisionApp.get_history_list()
        # 清空显示区
        return (
            gr.Dropdown(choices=new_options),
            None,
            "",
            "",
        )


# -- 全局实例 ----------------------------------------------------------------
_app = VisionApp()


# -- UI 构建函数 --------------------------------------------------------------


def build_capture_tab() -> None:
    """构建「拍照分析」标签页内容。"""
    with gr.Row():
        status = gr.Textbox(
            label="🔌 连接状态", value="未连接", scale=3,
            placeholder="点击右侧按钮连接眼镜……",
        )
        connect_btn = gr.Button("🔗 连接眼镜", variant="primary", scale=1)

    photo_btn = gr.Button("📷 拍照 & AI 分析", variant="secondary", size="lg")

    with gr.Row():
        image_display = gr.Image(
            label="最新照片", type="filepath", height=400,
        )
        with gr.Column():
            ocr_out = gr.Textbox(
                label="📝 OCR 文字识别", lines=6, max_lines=12,
                placeholder="拍摄文字后这里会显示提取结果……",
            )
            desc_out = gr.Textbox(
                label="🤖 AI 场景描述", lines=8, max_lines=14,
                placeholder="AI 会描述图片中的场景、物体和关键细节……",
            )

    with gr.Accordion("📖 使用说明", open=False):
        gr.Markdown(
            """
            ### 使用步骤
            1. 确认眼镜已开机，并在系统蓝牙设置中**已配对且已连接**。
            2. 点击 **「连接眼镜」** 建立 SPP 会话。
            3. 点击 **「拍照 & 分析」**——等待约 10-15 秒（相机 ISP 冷启动 + AI 分析），
               结果会同时显示在右侧。

            ### 注意事项
            - 首次拍照 ISP 冷启动较慢（~10 秒），后续拍照会快很多。
            - 暗光/反光场景下 OCR 可能不准确，结果会标注 `[存疑]`。
            - API key 通过环境变量 `DASHSCOPE_API_KEY` 传入，请勿硬编码。
            - WSL2 不支持蓝牙，请在 Windows 原生 Python 下运行。
            - 眼镜 EDU-CTRL 通道为单 host：拍照期间不要同时录音或做其他操作。
            """
        )

    connect_btn.click(fn=_app.connect, inputs=None, outputs=status)
    photo_btn.click(
        fn=_app.capture_and_analyze,
        inputs=None,
        outputs=[image_display, ocr_out, desc_out],
    )


def build_history_tab() -> None:
    """构建「历史记录」标签页内容。"""
    history_dropdown = gr.Dropdown(
        label="📅 选择历史记录",
        choices=VisionApp.get_history_list(),
        value=None,
        interactive=True,
    )

    with gr.Row():
        refresh_btn = gr.Button("🔄 刷新列表", variant="secondary", size="sm")
        delete_btn = gr.Button("🗑️ 删除当前记录", variant="stop", size="sm")

    with gr.Row():
        hist_image = gr.Image(
            label="历史照片", type="filepath", height=400,
        )
        with gr.Column():
            hist_ocr = gr.Textbox(
                label="📝 OCR 文字识别", lines=6, max_lines=12,
            )
            hist_desc = gr.Textbox(
                label="🤖 AI 场景描述", lines=8, max_lines=14,
            )

    # -- 事件绑定 --
    history_dropdown.change(
        fn=VisionApp.load_history_record,
        inputs=history_dropdown,
        outputs=[hist_image, hist_ocr, hist_desc],
    )

    refresh_btn.click(
        fn=lambda: gr.Dropdown(choices=VisionApp.get_history_list()),
        inputs=None,
        outputs=history_dropdown,
    )

    delete_btn.click(
        fn=VisionApp.remove_history_record,
        inputs=history_dropdown,
        outputs=[history_dropdown, hist_image, hist_ocr, hist_desc],
    )


def build_ui() -> gr.Blocks:
    """构建 Gradio 界面：拍照分析 + 历史记录 两个标签页。"""
    with gr.Blocks(title="AI 眼镜 · 视觉感知模块") as demo:
        gr.Markdown(
            "# 👓 AI 智能眼镜 · 视觉感知\n"
            "拍照 → 多模态 AI 分析（OCR 文字提取 + 场景描述）"
        )

        with gr.Tab("📷 拍照分析"):
            build_capture_tab()

        with gr.Tab("📋 历史记录"):
            build_history_tab()

    return demo


# -- 入口 -------------------------------------------------------------------
if __name__ == "__main__":
    css = """
    .ocr-box textarea { font-family: "Microsoft YaHei", "Noto Sans SC", sans-serif; font-size: 14px; }
    .desc-box textarea { font-size: 14px; line-height: 1.6; }
    """
    build_ui().launch(
        server_name="0.0.0.0",
        share=False,
        css=css,
    )
