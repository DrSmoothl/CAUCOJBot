from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
import os
import hashlib
import secrets

import requests


API_BASE = "https://codeforces.com/api"
USER_AGENT = "RankBot/0.1 (+https://example.org)"


class CFError(RuntimeError):
    pass


def _get(method: str, params: Dict[str, Any] | None = None) -> Any:
    url = f"{API_BASE}/{method}"
    headers = {"User-Agent": USER_AGENT}
    # 速率限制：简单的最小间隔（2秒）由调用者保证；这里不强制 sleep，保持轻量
    signed_params = _maybe_sign_request(method, params or {})
    resp = requests.get(url, params=signed_params, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != "OK":
        raise CFError(data.get("comment", "Codeforces API failed"))
    return data.get("result")


def _normalize_value(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def _maybe_sign_request(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Attach apiKey, time, apiSig if CF_API_KEY/CF_API_SECRET are provided.

    Signature: rand + sha512(rand/Method?sortedParams#secret)
    Where sortedParams include ALL parameters (including apiKey,time) except apiSig,
    sorted lexicographically by name then by value.
    """
    api_key = os.getenv("CF_API_KEY")
    api_secret = os.getenv("CF_API_SECRET")
    if not api_key or not api_secret:
        # Anonymous request
        # Ensure values are strings as requests will encode them
        return {k: _normalize_value(v) for k, v in params.items()}

    # Prepare base params (stringified)
    base: Dict[str, str] = {k: _normalize_value(v) for k, v in params.items()}
    base["apiKey"] = api_key
    base["time"] = str(int(time.time()))

    # Sort by (name, value)
    items = sorted(base.items(), key=lambda kv: (kv[0], kv[1]))
    query = "&".join(f"{k}={v}" for k, v in items)

    rand = secrets.token_hex(3)  # 6 hex chars
    payload = f"{rand}/{method}?{query}#{api_secret}"
    sig_hash = hashlib.sha512(payload.encode("utf-8")).hexdigest()
    base["apiSig"] = f"{rand}{sig_hash}"
    return base


def list_contests(gym: bool = False) -> List[Dict[str, Any]]:
    return _get("contest.list", {"gym": str(gym).lower()})


def contest_by_id(contest_id: int) -> Optional[Dict[str, Any]]:
    contests = list_contests()
    for c in contests:
        if int(c.get("id")) == int(contest_id):
            return c
    return None


def standings_brief(contest_id: int, count: int = 5) -> Dict[str, Any]:
    res = _get("contest.standings", {"contestId": contest_id, "from": 1, "count": count, "showUnofficial": "false"})
    return {
        "contest": res.get("contest"),
        "problems": res.get("problems", []),
        "rows": res.get("rows", []),
    }


def format_contest_brief(c: Dict[str, Any]) -> str:
    name = c.get("name", "<unknown>")
    cid = c.get("id")
    phase = c.get("phase")
    start = c.get("startTimeSeconds")
    if start:
        start_ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(start)))
    else:
        start_ts = "TBD"
    return f"[{cid}] {name} | {phase} | {start_ts}"


def format_standings_brief(s: Dict[str, Any]) -> str:
    contest = s.get("contest", {})
    header = f"CF 排名（Top{len(s.get('rows', []))}） - {contest.get('name', '')}"
    lines = [header]
    for row in s.get("rows", []):
        rank = row.get("rank")
        party = row.get("party", {})
        members = ";".join([m.get("handle", "?") for m in party.get("members", [])])
        points = row.get("points")
        lines.append(f"#{rank} {members} - {points}")
    return "\n".join(lines)


# --- New formatters for RankBot commands ---
def _fmt_local_time(ts: int | None) -> str:
    if not ts:
        return "TBD"
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(ts)))
    except Exception:
        return "TBD"


def _fmt_delta_to_start(start_ts: int | None, now: int | None = None) -> str:
    if not start_ts:
        return "未知"
    now_s = int(now if now is not None else time.time())
    diff = int(start_ts) - now_s
    if diff <= 0:
        return "已开始"
    days = diff // 86400
    diff %= 86400
    hours = diff // 3600
    diff %= 3600
    minutes = diff // 60
    return f"{days}天{hours}小时{minutes}分钟"


def format_contest_verbose(c: Dict[str, Any]) -> str:
    """Verbose format required by /cf.list

    [id] name：\n
    是否开始：(是/否)\n
    开始时间：YYYY-MM-DD HH:MM
    """
    cid = c.get("id")
    name = c.get("name", "<unknown>")
    phase = str(c.get("phase", "")).upper()
    started = "否" if phase == "BEFORE" else "是"
    start_ts = _fmt_local_time(c.get("startTimeSeconds"))
    return f"[{cid}] {name}：\n是否开始：{started}\n开始时间：{start_ts}"


def format_contest_short(c: Dict[str, Any]) -> str:
    """Short format required by /cfsl

    [id] name 还有多长时间开始（距现在x天y小时z分钟）
    """
    cid = c.get("id")
    name = c.get("name", "<unknown>")
    phase = str(c.get("phase", "")).upper()
    if phase == "BEFORE":
        remain = _fmt_delta_to_start(c.get("startTimeSeconds"))
        suf = f"在{remain}之后开始"
    else:
        suf = "已开始"
    return f"[{cid}] {name} {suf}"
