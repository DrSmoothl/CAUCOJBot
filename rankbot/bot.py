from __future__ import annotations

import time
from typing import Optional, Set

from .clients.base import ChatClient, Message
from .commands import CommandRegistry
from .integrations import codeforces as cf
from loguru import logger


class RankBot:
    def __init__(self, client: ChatClient, poll_interval: float = 1.0,
                 cf_poll_interval: float | None = None,
                 cf_notify_before_hours: float | None = None,
                 notify_groups: list[str] | None = None,
                 notify_friends: list[str] | None = None):
        self.client = client
        self.poll_interval = poll_interval
        # CF 轮询与通知配置
        self.cf_poll_interval = cf_poll_interval or 60.0
        self.cf_notify_before_hours = cf_notify_before_hours or 8.0
        self.notify_groups = notify_groups or []
        self.notify_friends = notify_friends or []
        self._cf_last_tick = 0.0
        self._cf_notified: Set[int] = set()
        self.registry = CommandRegistry()
        # 注册基础命令（示例）
        self.registry.register("ping", self._cmd_ping, "健康检查，返回 pong")
        # Codeforces 命令
        self.registry.register("cf.list", self._cmd_cf_list, "查看比赛列表（最近 10 场）")
        self.registry.register("cf.contest", self._cmd_cf_contest, "查看比赛基本信息：/cf.contest <id>")
        self.registry.register("cf.detail", self._cmd_cf_detail, "查看比赛简要榜单：/cf.detail <id> [topN]")
        self.registry.register("cfsl", self._cmd_cf_shortlist, "简洁比赛列表（最近 10 场）")
        logger.debug(
            "RankBot init: poll_interval={}, cf_poll_interval={}, cf_notify_before_hours={}, watch_groups={}, watch_friends={}",
            self.poll_interval, self.cf_poll_interval, self.cf_notify_before_hours, self.notify_groups, self.notify_friends,
        )

    # --- 命令处理 ---
    def _cmd_ping(self, msg: Message, args: list[str]) -> str:
        return "pong"

    # --- CF 命令实现 ---
    def _cmd_cf_list(self, msg: Message, args: list[str]) -> str:
        try:
            contests = cf.list_contests()
        except Exception as e:
            return f"CF 接口错误：{e}"
        logger.debug("/cf.list fetched contests count={} (showing up to 10)", len(contests))
        # 展示最近 10 条（按时间降序，contest.list 已是时间降序）
        lines = ["CF 比赛列表（最近 10 场）："]
        take = 10
        for c in contests[:take]:
            lines.append(cf.format_contest_verbose(c))
        return "\n".join(lines)

    def _cmd_cf_contest(self, msg: Message, args: list[str]) -> str:
        if not args:
            return "用法：/cf.contest <contestId>"
        try:
            cid = int(args[0])
            c = cf.contest_by_id(cid)
            if not c:
                return f"未找到比赛：{cid}"
            return cf.format_contest_brief(c)
        except Exception as e:
            return f"CF 接口错误：{e}"

    def _cmd_cf_detail(self, msg: Message, args: list[str]) -> str:
        if not args:
            return "用法：/cf.detail <contestId> [topN]"
        try:
            cid = int(args[0])
            topn = int(args[1]) if len(args) > 1 else 5
            s = cf.standings_brief(cid, topn)
            return cf.format_standings_brief(s)
        except Exception as e:
            return f"CF 接口错误：{e}"

    def _cmd_cf_shortlist(self, msg: Message, args: list[str]) -> str:
        try:
            contests = cf.list_contests()
        except Exception as e:
            return f"CF 接口错误：{e}"
        logger.debug("/cfsl fetched contests count={} (showing up to 10)", len(contests))
        lines = ["CF 简洁比赛列表（最近 10 场）："]
        for c in contests[:10]:
            lines.append(cf.format_contest_short(c))
        return "\n".join(lines)

    # --- 主循环 ---
    def run_forever(self) -> None:
        while True:
            now = time.time()
            # 定时查询 CF 比赛并通知
            if now - self._cf_last_tick >= self.cf_poll_interval:
                logger.debug("CF tick trigger: now={}, last_tick={}, interval={}", now, self._cf_last_tick, self.cf_poll_interval)
                self._cf_last_tick = now
                self._tick_cf_and_notify()
            for msg in self.client.get_new_messages():
                logger.debug("Received message: chat={} sender={} text={} ", msg.chat_name, msg.sender, msg.text)
                reply = self.handle_message(msg)
                if reply:
                    target = msg.chat_name or msg.sender
                    logger.debug("Sending reply to {}: {}", target, reply)
                    self.client.send_text(target, reply)
            time.sleep(self.poll_interval)

    # --- 消息处理 ---
    def handle_message(self, msg: Message) -> Optional[str]:
        text = (msg.text or "").strip()
        if not text:
            return None
        # 优先尝试命令
        cmd_resp = self.registry.dispatch(msg, text)
        if cmd_resp is not None:
            logger.debug("Command matched: raw={} response_len={}", text, len(cmd_resp))
            return cmd_resp
        # 通用回复逻辑（当前：简单回声/提示）
        if text in {"hi", "你好", "在吗", "?"}:
            return "你好，我是 RankBot。发送 /help 查看可用命令。"
        # 默认不回
        return None

    # --- CF 通知 ---
    def _tick_cf_and_notify(self) -> None:
        try:
            contests = cf.list_contests()
        except Exception:
            # 静默失败，避免打断主循环
            return
        # 仅 BEFORE 阶段，且在阈值窗口内
        horizon_sec = int(self.cf_notify_before_hours * 3600)
        now = int(time.time())
        to_alert = []
        for c in contests[:20]:  # 限制扫描数量避免过多数据
            try:
                if str(c.get("phase", "")).upper() != "BEFORE":
                    continue
                start_ts = int(c.get("startTimeSeconds"))
            except Exception:
                continue
            remain = start_ts - now
            if 0 < remain <= horizon_sec and int(c.get("id")) not in self._cf_notified:
                to_alert.append((int(c.get("id")), c, remain))

        for cid, c, remain in to_alert:
            msg = self._format_cf_alert(c, remain)
            name = c.get('name') or '<unknown>'
            logger.info("CF 比赛提醒: id={} name={} remain={}秒", cid, name, remain)
            # 发送到配置的群聊与私聊（若未配置，则发送到监听列表）
            targets_groups = self.notify_groups or getattr(self.client, 'watch_groups', []) or []
            targets_friends = self.notify_friends or getattr(self.client, 'watch_friends', []) or []
            for g in targets_groups:
                try:
                    self.client.send_text(g, msg)
                except Exception:
                    pass
            for f in targets_friends:
                try:
                    self.client.send_text(f, msg)
                except Exception:
                    pass
            self._cf_notified.add(cid)

    def _format_cf_alert(self, c: dict, remain_sec: int) -> str:
        name = c.get("name", "<unknown>")
        cid = c.get("id")
        start_ts = c.get("startTimeSeconds")
        start_str = cf._fmt_local_time(start_ts)
        # 转换剩余为天小时分钟
        days = remain_sec // 86400
        r = remain_sec % 86400
        hours = r // 3600
        minutes = (r % 3600) // 60
        return f"[CF提醒] [{cid}] {name}\n开始时间：{start_str}\n距开始：{days}天{hours}小时{minutes}分钟"
