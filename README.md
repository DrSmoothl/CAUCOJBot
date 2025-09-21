# RankBot（基础框架）

一个基于 Wxauto 的自助查分与比赛提醒机器人。此版本仅包含基础框架：
- 初始化 Wxauto 环境（可选 Mock 客户端）
- 基本消息监听（轮询拉取）
- 通用消息回复（打招呼）
- 通用命令处理（/help, /ping）

## 快速开始（使用 uv）

前置：Windows + Python 3.9+

1) 安装 uv

```powershell
# 如未安装 uv，可执行（可选）
pip install uv
```

2) 安装依赖

```powershell
uv sync
```

3) Mock 模式快速体验（无需安装微信）

```powershell
$env:RANKBOT_USE_MOCK = "true"
uv run rankbot
```

你将看到控制台输出模拟的消息发送：
- /help -> 打印命令帮助
- hi -> 打印问候回复

4) 连接 Wxauto（真机）

```powershell
# 取消 Mock
Remove-Item Env:RANKBOT_USE_MOCK -ErrorAction SilentlyContinue

# 可选：限定监听对象（分别设置群聊与私聊，逗号分隔）
$env:RANKBOT_WATCH_GROUPS = "训练群,OJ交流"
$env:RANKBOT_WATCH_FRIENDS = "张三,李四"

uv run rankbot
```

注意：
- 需要已安装微信 PC 客户端并已登录。
- 首次使用 wxauto 可能需要给予可访问性权限。

## 目录结构

- `rankbot/clients/`：聊天客户端抽象与实现（wxauto、mock）
- `rankbot/bot.py`：Bot 主循环与通用消息/命令处理
- `rankbot/commands.py`：命令注册与分发
- `rankbot/main.py`：CLI 入口
- `rankbot/config.py`：配置读取

## 下一步

- 接入查分指令（如 /rank <handle>）
- 比赛提醒计划（定时器/订阅）
- 持久化与更健壮的消息去重
- 单元测试与 CI

## 配置说明

RankBot 的配置优先级（低 -> 高）：
1. TOML 文件（默认 `rankbot.toml`，可通过 `$env:RANKBOT_CONFIG` 指定路径）
2. `.env` 文件（放在项目根目录）
3. 环境变量（最高优先级）

支持的键：
- `poll_interval`：轮询间隔（秒）
- `use_mock`：是否使用 Mock 客户端
- `watch_groups`：要监听的群聊列表
- `watch_friends`：要监听的私聊（联系人）列表

TOML 示例（`rankbot.toml`）：

```toml
[rankbot]
poll_interval = 1.0
use_mock = false
watch_groups = ["训练群", "OJ交流"]
watch_friends = ["张三", "李四"]
```

.env 示例：

```
RANKBOT_USE_MOCK=true
RANKBOT_POLL_INTERVAL=0.5
RANKBOT_WATCH_GROUPS=训练群,OJ交流
RANKBOT_WATCH_FRIENDS=张三,李四
```
