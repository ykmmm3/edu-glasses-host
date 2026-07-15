"""拍照历史记录存储模块。

每次拍照+AI 分析后自动保存记录到 JSON 文件，提供加载/删除接口。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from vision_config import HISTORY_FILE, OUTPUT_DIR


def _ensure_dir() -> None:
    """确保 captures 目录存在。"""
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)


def _read() -> list[dict[str, Any]]:
    """读取全部历史记录（底层，不做排序）。"""
    _ensure_dir()
    path = Path(HISTORY_FILE)
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError):
        return []
    return data if isinstance(data, list) else []


def _write(records: list[dict[str, Any]]) -> None:
    """写入全部历史记录。"""
    _ensure_dir()
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


def save_record(photo_path: str, ocr_text: str, description: str) -> dict[str, Any]:
    """保存一条拍照记录，返回刚保存的 record 对象。"""
    record: dict[str, Any] = {
        "index": -1,  # 写入时填充
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "photo_path": str(photo_path),
        "ocr_text": ocr_text,
        "description": description,
    }
    records = _read()
    record["index"] = len(records)
    records.append(record)
    _write(records)
    return record


def load_history() -> list[dict[str, Any]]:
    """加载所有历史记录（按时间倒序，最新的在前）。"""
    records = _read()
    # 重新分配 index（考虑删除后 index 不连续的情况）
    for i, r in enumerate(records):
        r["index"] = i
    records.reverse()  # 最新的在前
    return records


def delete_record(index: int) -> None:
    """删除指定 index 的记录。"""
    records = _read()
    if 0 <= index < len(records):
        records.pop(index)
        _write(records)
