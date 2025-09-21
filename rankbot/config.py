from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv

try:  # Python 3.11+
    import tomllib  # type: ignore[attr-defined]
except Exception:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]


@dataclass
class BotConfig:
    # 轮询间隔（秒）
    poll_interval: float = 1.0
    # CF 轮询间隔（秒）
    cf_poll_interval: float = 60.0
    # 比赛开始前提醒窗口（小时）
    cf_notify_before_hours: float = 8.0
    # 是否使用 Mock 客户端（方便无微信环境下开发/测试）
    use_mock: bool = False
    # 监听对象拆分：群聊与私聊
    watch_groups: list[str] = field(default_factory=list)
    watch_friends: list[str] = field(default_factory=list)
    # 配置来源
    config_path: str | None = None

    @staticmethod
    def _truthy(val: str | None) -> bool:
        return (val or "").lower() in {"1", "true", "yes", "on"}

    @classmethod
    def load(cls) -> "BotConfig":
        # 1) 读取 .env（可选）
        load_dotenv(override=False)

        # 2) 读取 TOML（默认 rankbot.toml 或 RANKBOT_CONFIG 指定）
        cfg_file = os.getenv("RANKBOT_CONFIG") or "rankbot.toml"
        cfg_path = Path(cfg_file)
        toml_data: Dict[str, Any] = {}
        if cfg_path.exists():
            with cfg_path.open("rb") as f:
                toml_data = tomllib.load(f)

        def get_toml(keys: list[str], default: Any):
            cur = toml_data
            for k in keys:
                if not isinstance(cur, dict) or k not in cur:
                    return default
                cur = cur[k]
            return cur if cur is not None else default

    # 从 TOML 取基础值
        poll_interval = float(get_toml(["rankbot", "poll_interval"], 1.0))
        cf_poll_interval = float(get_toml(["rankbot", "cf_poll_interval"], 60.0))
        cf_notify_before_hours = float(get_toml(["rankbot", "cf_notify_before_hours"], 8.0))
        use_mock = bool(get_toml(["rankbot", "use_mock"], False))
        watch_groups = list(get_toml(["rankbot", "watch_groups"], []))
        watch_friends = list(get_toml(["rankbot", "watch_friends"], []))

        # 3) 环境变量覆盖
        poll_interval = float(os.getenv("RANKBOT_POLL_INTERVAL", poll_interval))
        cf_poll_interval = float(os.getenv("RANKBOT_CF_POLL_INTERVAL", cf_poll_interval))
        cf_notify_before_hours = float(os.getenv("RANKBOT_CF_NOTIFY_BEFORE_HOURS", cf_notify_before_hours))
        use_mock = cls._truthy(os.getenv("RANKBOT_USE_MOCK")) or use_mock

        # 向后兼容（若仍提供旧的逗号分隔变量）
        legacy_targets = os.getenv("RANKBOT_WATCH_TARGETS")
        if legacy_targets:
            for item in [x.strip() for x in legacy_targets.split(",") if x.strip()]:
                # 简单规则：含有“群”字样的归为群聊，否则私聊（仅作为迁移兜底）
                (watch_groups if ("群" in item or "group" in item.lower()) else watch_friends).append(item)

        env_groups = os.getenv("RANKBOT_WATCH_GROUPS")
        if env_groups:
            watch_groups = [x.strip() for x in env_groups.split(",") if x.strip()]
        env_friends = os.getenv("RANKBOT_WATCH_FRIENDS")
        if env_friends:
            watch_friends = [x.strip() for x in env_friends.split(",") if x.strip()]

        return cls(
            poll_interval=poll_interval,
            cf_poll_interval=cf_poll_interval,
            cf_notify_before_hours=cf_notify_before_hours,
            use_mock=use_mock,
            watch_groups=watch_groups,
            watch_friends=watch_friends,
            config_path=str(cfg_path) if cfg_path.exists() else None,
        )
