# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

AstrBot 插件，为 PJSK（世界计划 / Project Sekai）游戏提供资讯推送。移植自 nonebot_plugin_sekai_helper，数据源为 [sekai-master-db-diff](https://github.com/Sekai-World/sekai-master-db-diff)。

## 运行与调试

此插件**不能独立运行**，必须通过 AstrBot 框架加载。插件目录位于 AstrBot 的 `data/plugins/` 下，AstrBot 启动时自动发现并加载。

```
# 语法检查 (无外部依赖，仅需 Python stdlib)
python -c "import ast; ast.parse(open('main.py').read())"
```

AstrBot 运行时支持热重载：WebUI → 插件管理 → 找到 `astrbot_plugin_prsk_helper` → 重载插件。

## 架构

### 核心链路

```
main.py (PrskHelper extends Star)
  ├── utils.py          # 模块级全局状态: httpx 客户端、data_dir、base_url
  ├── lib/version.py    # 版本检测 → 数据更新触发器
  ├── lib/event.py      # 活动提醒 (instant: 状态变化, daily: 进行中状态)
  ├── lib/gacha.py      # 卡池提醒 (同上逻辑)
  ├── lib/music.py      # 新谱发布 (仅 instant)
  ├── lib/stamps.py     # 新贴纸 (instant, 含图片 base64)
  ├── lib/world_bloom.py  # World Link 分段剧情 (解析三文件关联链路)
  ├── lib/event_story.py  # 活动剧情数据模型 (仅拉取，不产生通知)
  ├── lib/release_condition.py  # 开放条件数据模型 (仅拉取)
  └── lib/game_character.py     # 角色名映射
```

### 调度与时序

```
scheduler_loop (每 60s)
  └─ now.minute % 10 == 0 时:
       └─ _do_push()
            ├─ _check_version_update() → versions.json 对比本地缓存
            ├─ _update_all_data()     → 若版本变化: 拉取全部 8 个 JSON + 重建 world_bloom 时间表
            └─ _collect_notices()     → 收集通知 → 群发到已订阅 unified_msg_origin 列表
```

### 推送类型

| 触发条件 | `force_daily` | 内容 |
|---|---|---|
| 轮询 (每 10 分钟) | `False` | 仅 instant 通知（状态变化）+ world_bloom instant |
| 12:00 / 18:00 定点 | `False`（lib 内部时间判断） | instant + daily（当前活动/卡池状态） |
| `/prsk check` | `True` | instant + daily + world_bloom daily |
| `/prsk push` | `False` | 等同轮询 |
| `/prsk push-schedule` | `True` | 等同定点 |

### utils.py 全局状态

`utils.py` 使用模块级变量管理共享状态（`_client`, `_data_dir`, `_base_url`），通过 `set_data_dir()` / `get_data_dir()` 等函数访问。`main.py` 在 `initialize()` 中调用这些 setter 完成初始化，所有 lib 模块通过 `from ..utils import get_base_url, load_json, ...` 使用。

### world_bloom 三文件关联

```
events.json → eventType == "world_bloom"
  └─ eventStories.json → 匹配 eventId
       └─ episode.releaseConditionId
            └─ releaseConditions.json → releaseConditionType 为以下两种:
                 - "world_bloom_chapter_start" (63 条, 有 releaseConditionTypeId2=角色ID)
                 - "world_bloom_chapter_aggregate" (15 条, 总集篇, 无角色ID)
```

`sentence` 字段是唯一时间来源，格式固定 `YYYY/MM/DD HH:MMに解放` (JST)。`releaseConditionId == 1` 表示活动一开始即开放，跳过不通知。`rebuild_schedule()` 将关联结果持久化到 `world_bloom_schedule.json`，包含 `notified` 标记防止重复通知。

### 数据文件

运行时数据存储在 `data/plugin_data/astrbot_plugin_prsk_helper/` (由 `StarTools.get_data_dir()` 返回):
- `*.json` — 从 API 拉取的原始数据缓存
- `prsk_config.json` — 群订阅列表 (`{"groups": [...], "sekai_version": {...}}`)
- `world_bloom_schedule.json` — 预计算的 World Link 分段时间表

### 消息构建

`_collect_notices()` 收集各模块通知文本，构建 `MessageChain`，最后 `squash_plain()` 合并纯文本并 `strip()` 首尾空白。图片通知（stamps）以 base64 嵌入。所有 lib 通知函数返回 `list[str]`（纯文本列表）或 `list[dict]`（stamps 的 mixed content）。
