from __future__ import annotations

from typing import Iterable, List

from .base import ChatClient, Message


class WxautoClient(ChatClient):
    """基于 wxauto 的封装。优先使用 StartListening + GetNextNewMessage，回退到 GetAllMessage。"""

    def __init__(self, watch_groups: List[str] | None = None, watch_friends: List[str] | None = None):
        try:
            from wxauto import WeChat
        except Exception as e:  # pragma: no cover - 导入失败时给出清晰提示
            raise RuntimeError(
                "未安装或无法导入 wxauto，请确保在 Windows 上并安装 WeChat PC 客户端与 wxauto 包"
            ) from e

        self.watch_groups = set([w.strip() for w in (watch_groups or []) if w.strip()])
        self.watch_friends = set([w.strip() for w in (watch_friends or []) if w.strip()])
        try:
            self.wx = WeChat()
        except Exception as e:
            raise RuntimeError("初始化微信失败：请确认已启动并登录微信客户端") from e
        self._last_seen = set()  # 简化：使用内容哈希去重，真实项目可用 msgId
        self._listening_started = False

    def _ensure_listening(self) -> None:
        if self._listening_started:
            return
        start = getattr(self.wx, "StartListening", None)
        if callable(start):
            try:
                start()
                self._listening_started = True
            except Exception:
                # 忽略失败，继续使用回退方案
                self._listening_started = False

    def get_new_messages(self) -> Iterable[Message]:
        new_msgs: list[Message] = []

        # 优先监听 API
        self._ensure_listening()
        get_next = getattr(self.wx, "GetNextNewMessage", None)
        if callable(get_next):
            try:
                data = get_next(filter_mute=False)
                # 可能返回 None，或单个 dict
                if isinstance(data, dict):
                    chat_name = str(data.get("chat_name", ""))
                    chat_type = str(data.get("chat_type", ""))
                    is_group = chat_type == "group"
                    msgs = data.get("msg") or []
                    for m in msgs:
                        text = str(getattr(m, "content", getattr(m, "msg", "")))
                        # 尝试提取发送者
                        sender = (
                            getattr(m, "sender", None)
                            or getattr(m, "nickname", None)
                            or getattr(m, "name", None)
                            or chat_name
                        )
                        sender = str(sender)
                        sig = (chat_name, sender, text)
                        if is_group:
                            if self.watch_groups and chat_name not in self.watch_groups:
                                continue
                        else:
                            if self.watch_friends and chat_name not in self.watch_friends:
                                continue
                        if sig in self._last_seen:
                            continue
                        self._last_seen.add(sig)
                        new_msgs.append(
                            Message(sender=sender, text=text, chat_name=chat_name, chat_is_group=is_group)
                        )
                return new_msgs
            except Exception:
                # 监听分支失败时，退回到全量获取
                pass

        # 回退：GetAllMessage（属性或方法，可能返回最近消息）
        msgs_obj = getattr(self.wx, "GetAllMessage", None)
        msgs = []
        try:
            candidate = msgs_obj() if callable(msgs_obj) else msgs_obj
            if isinstance(candidate, list):
                msgs = candidate
            elif isinstance(candidate, tuple):
                msgs = list(candidate)
        except Exception:
            msgs = []

        for m in msgs:
            # m 结构在某些版本中为 dict
            sender = str(m.get("name", "") if isinstance(m, dict) else getattr(m, "name", ""))
            # 文本内容：dict 为 'msg'，对象为 'content' 或 'msg'
            text = (
                str(m.get("msg", "")) if isinstance(m, dict) else str(getattr(m, "content", getattr(m, "msg", "")))
            )
            group_val = (m.get("group") if isinstance(m, dict) else getattr(m, "group", None))
            is_group_flag = (m.get("isGroup") if isinstance(m, dict) else getattr(m, "isGroup", False))
            is_group = bool(is_group_flag or group_val)
            chat = str((group_val or "") or sender)
            sig = (chat, sender, text)
            if is_group:
                if self.watch_groups and chat not in self.watch_groups:
                    continue
            else:
                if self.watch_friends and chat not in self.watch_friends:
                    continue
            if sig in self._last_seen:
                continue
            self._last_seen.add(sig)
            new_msgs.append(Message(sender=sender, text=text, chat_name=chat, chat_is_group=is_group))
        return new_msgs

    def send_text(self, target: str, text: str) -> None:
        # 使用 SendMsg(who=...)，避免切换窗口
        try:
            res = self.wx.SendMsg(msg=text, who=target, clear=True, at=None, exact=False)
            # WxResponse 可作为布尔值
            _ = bool(res)
        except TypeError:
            # 较旧版本签名可能不同
            self.wx.SendMsg(text)
