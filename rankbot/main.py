from __future__ import annotations

import sys

from .bot import RankBot
from .config import BotConfig
from .logging_setup import setup_logging


def _make_client(cfg: BotConfig):
    if cfg.use_mock:
        from .clients.mock_client import MockClient
        client = MockClient(watch_groups=cfg.watch_groups, watch_friends=cfg.watch_friends)
        # 放一条种子消息，便于快速体验
        from .clients.base import Message
        client.seed(Message(sender="Alice", text="/help", chat_name="训练群", chat_is_group=True))
        client.seed(Message(sender="Bob", text="hi", chat_name="张三", chat_is_group=False))
        return client
    else:
        from .clients.wxauto_client import WxautoClient
        return WxautoClient(watch_groups=cfg.watch_groups, watch_friends=cfg.watch_friends)


def main(argv: list[str] | None = None) -> int:
    _ = argv or sys.argv[1:]
    cfg = BotConfig.load()
    setup_logging()
    client = _make_client(cfg)
    bot = RankBot(
        client=client,
        poll_interval=cfg.poll_interval,
        cf_poll_interval=cfg.cf_poll_interval,
        cf_notify_before_hours=cfg.cf_notify_before_hours,
        notify_groups=cfg.watch_groups,
        notify_friends=cfg.watch_friends,
    )
    from loguru import logger

    logger.info("RankBot 已启动 {}", "(Mock)" if cfg.use_mock else "(Wxauto)")
    logger.info("监听群聊: {}", ", ".join(cfg.watch_groups) if cfg.watch_groups else "<全部>")
    logger.info("监听私聊: {}", ", ".join(cfg.watch_friends) if cfg.watch_friends else "<全部>")
    try:
        bot.run_forever()
    except RuntimeError as e:
        logger.error("启动失败：{}", e)
        logger.info("如果未启动微信，请先打开微信；或设置 RANKBOT_USE_MOCK=true 以使用 Mock 模式。")
        return 1
    except KeyboardInterrupt:
        logger.info("RankBot 已停止")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
