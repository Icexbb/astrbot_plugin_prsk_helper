# astrbot_plugin_prsk_helper

PJSK（世界计划 / プロセカ / Project Sekai）资讯推送插件。自动追踪游戏数据更新，向已订阅群聊推送活动、卡池、乐曲、贴纸和 World Link 分段剧情提醒。

移植自 nonebot_plugin_sekai_helper。

## 指令

所有指令以 `/prsk` 开头，除 `status` 外均需群管理员权限。

| 指令 | 说明 |
|------|------|
| `/prsk subscribe` | 在当前群聊订阅推送 |
| `/prsk unsubscribe` | 在当前群聊取消订阅 |
| `/prsk status` | 查看订阅状态、数据版本、已订阅群数 |
| `/prsk fetch` | 强制从数据源重新拉取全部数据 |
| `/prsk check` | 在当前会话查看完整资讯（含每日状态，仅自己可见） |
| `/prsk push` | 向所有已订阅群聊执行一次轮询推送（仅即时通知） |
| `/prsk push-schedule` | 向所有已订阅群聊执行一次定点推送（含活动/卡池完整状态） |

## 推送类型

| 类型 | 触发条件 | 内容 |
|------|----------|------|
| 即时通知 | 状态变化（活动开始/结束、卡池开启/关闭、新谱发布、新贴纸上线、World Link 章节开放） | 变化事件 |
| 定点推送 | 每日 12:00 / 18:00 | 当前进行中的活动、卡池状态 + World Link 下段剧情预告 |
| 轮询推送 | 每 10 分钟 | 仅即时通知 |

## 数据来源

数据来自 [sekai-world/sekai-master-db-diff](https://github.com/Sekai-World/sekai-master-db-diff)，拉取以下 JSON：

| 文件 | 用途 |
|------|------|
| `events.json` | 活动定义（含 World Link 活动） |
| `gachas.json` | 卡池信息 |
| `musics.json` | 乐曲/谱面数据 |
| `stamps.json` | 贴纸数据 |
| `eventStories.json` | 活动剧情（含分段 episode） |
| `releaseConditions.json` | 剧情开放条件（World Link 的唯一时间来源） |
| `gameCharacters.json` | 角色名（firstName + givenName） |
| `versions.json` | 游戏数据版本号（用于检测更新） |

## 配置

在 AstrBot WebUI 插件管理面板中可配置：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `base_url` | string | `https://sekai-world.github.io/sekai-master-db-diff` | 数据 API 地址 |
| `proxy` | string | 空 | HTTP 代理，如 `http://127.0.0.1:7890` |

## 文件结构

```
astrbot_plugin_prsk_helper/
├── main.py              # 插件入口 (Star)，指令处理，调度器
├── utils.py             # HTTP 客户端，JSON 读写，全局状态
├── _conf_schema.json    # 配置 Schema
├── metadata.yaml        # 插件元数据
└── lib/
    ├── event.py         # 活动数据模型 + 提醒
    ├── gacha.py         # 卡池数据模型 + 提醒
    ├── music.py         # 乐曲数据模型 + 提醒
    ├── stamps.py        # 贴纸数据模型 + 提醒（含图片）
    ├── world_bloom.py   # World Link 分段剧情解析 + 提醒
    ├── game_character.py   # 角色名映射
    ├── event_story.py      # 活动剧情数据模型
    ├── release_condition.py # 开放条件数据模型
    └── version.py       # 游戏版本检测
```

## 数据存储

运行时数据存储在 AstrBot 的 `data/plugin_data/astrbot_plugin_prsk_helper/`：

- 原始数据缓存：`events.json`, `gachas.json`, `musics.json`, `stamps.json`, `eventStories.json`, `releaseConditions.json`, `gameCharacters.json`
- `prsk_config.json`：群订阅列表与数据版本记录
- `world_bloom_schedule.json`：预计算的 World Link 分段时间表（含通知标记）

## 依赖

- `httpx`：异步 HTTP 客户端
- AstrBot >= 4.0.0
