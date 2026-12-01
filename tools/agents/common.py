from __future__ import annotations
import json, os, re
from datetime import datetime, timezone, timedelta
from pathlib import Path

UTC7 = timezone(timedelta(hours=7))

def now_log() -> str:
    return datetime.now(UTC7).strftime('%Y-%m-%d %H:%M:%S %p (UTC+7)')

def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def norm(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip().casefold()

def log_line(content):
    return f'{now_log()} - [{content}]'
