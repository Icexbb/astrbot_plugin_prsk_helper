"""World Link 活动分段剧情开放时间解析与推送。

关联链路:
  events.json → eventType=="world_bloom"
    └─ eventStories.json → 匹配 eventId
      └─ releaseConditions.json → releaseConditionType=="world_bloom_chapter_start"

sentence 格式: YYYY/MM/DD HH:MMに解放 (JST, 固定 20:00)
releaseConditionId==1 表示"最初から所持"，无需等待。

角色名来自 gameCharacters.json: firstName + givenName。
"""

import json
import re
from datetime import datetime, timezone, timedelta

from ..utils import current_time_millis, get_data_dir, load_json

JST = timezone(timedelta(hours=9))
SENTENCE_PATTERN = re.compile(r"(\d{4}/\d{2}/\d{2} \d{2}:\d{2})に解放")
SCHEDULE_FILE = "world_bloom_schedule.json"


def _parse_sentence(sentence: str) -> int:
    """从 sentence 解析出 JST 时间，返回 UTC 毫秒时间戳。"""
    m = SENTENCE_PATTERN.search(sentence)
    if not m:
        return 0
    dt = datetime.strptime(m.group(1), "%Y/%m/%d %H:%M")
    dt = dt.replace(tzinfo=JST)
    return int(dt.timestamp() * 1000)


def _load_character_map() -> dict[int, str]:
    """从本地 gameCharacters.json 加载 {id: full_name} 映射。"""
    data = load_json("gameCharacters.json")
    if not isinstance(data, list):
        return {}
    return {
        c["id"]: f"{c.get('firstName', '')}{c.get('givenName', '')}"
        for c in data
    }


async def build_schedule() -> list[dict]:
    """从三份本地 JSON 构建 World Link 分段剧情时间表。

    每项字段:
      event_id, event_name, event_start_at, event_aggregate_at,
      release_condition_id, character_id, character_name,
      open_time, episode_ids, notified
    """
    events_data: list[dict] = await load_json("events.json") or []
    stories_data: list[dict] = await load_json("eventStories.json") or []
    conditions_data: list[dict] = await load_json("releaseConditions.json") or []

    char_map = _load_character_map()

    # 1. 筛选 World Link 活动
    bloom_events = {e["id"]: e for e in events_data if e.get("eventType") == "world_bloom"}

    # 2. 建立 releaseCondition → 章节信息的映射（start + aggregate 两种类型）
    cond_map: dict[int, dict] = {}
    for c in conditions_data:
        rc_type = c.get("releaseConditionType", "")
        if rc_type not in ("world_bloom_chapter_start", "world_bloom_chapter_aggregate"):
            continue
        open_time = _parse_sentence(c.get("sentence", ""))
        if not open_time:
            continue
        cond_map[c["id"]] = {
            "event_id": c.get("releaseConditionTypeId", 0),
            "character_id": c.get("releaseConditionTypeId2", 0),
            "is_aggregate": rc_type == "world_bloom_chapter_aggregate",
            "open_time": open_time,
        }

    # 3. 遍历 eventStories，按 releaseConditionId 分组 episode
    chapter_episodes: dict[int, list[int]] = {}
    for story in stories_data:
        event_id = story.get("eventId", 0)
        if event_id not in bloom_events:
            continue
        for ep in story.get("eventStoryEpisodes", []):
            rc_id = ep.get("releaseConditionId", 1)
            if rc_id == 1:
                continue
            chapter_episodes.setdefault(rc_id, []).append(ep["id"])

    # 4. 组装章节列表
    chapters: list[dict] = []
    for rc_id, cond in cond_map.items():
        event = bloom_events.get(cond["event_id"])
        if not event:
            continue
        if cond.get("is_aggregate"):
            char_name = "总集篇"
        else:
            char_name = char_map.get(cond["character_id"], f"角色#{cond['character_id']}")
        chapters.append({
            "event_id": cond["event_id"],
            "event_name": event.get("name", ""),
            "event_start_at": event.get("startAt", 0),
            "event_aggregate_at": event.get("aggregateAt", 0),
            "release_condition_id": rc_id,
            "character_id": cond["character_id"],
            "character_name": char_name,
            "open_time": cond["open_time"],
            "episode_ids": sorted(chapter_episodes.get(rc_id, [])),
            "notified": False,
        })

    chapters.sort(key=lambda c: c["open_time"])
    return chapters


def load_schedule() -> list[dict]:
    """读取已计算的时间表。"""
    data_dir = get_data_dir()
    path = data_dir / SCHEDULE_FILE
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_schedule(schedule: list[dict]) -> None:
    """保存时间表到磁盘。"""
    data_dir = get_data_dir()
    path = data_dir / SCHEDULE_FILE
    with open(path, "w", encoding="utf-8") as f:
        json.dump(schedule, f, ensure_ascii=False, indent=2)


def merge_schedule(existing: list[dict], new_schedule: list[dict]) -> list[dict]:
    """合并新旧时间表，保留已通知标记。"""
    notified_ids: set[int] = set()
    for item in existing:
        if item.get("notified"):
            notified_ids.add(item.get("release_condition_id", 0))

    for item in new_schedule:
        if item["release_condition_id"] in notified_ids:
            item["notified"] = True
    return new_schedule


async def rebuild_schedule() -> list[dict]:
    """重建时间表并持久化，保留已通知标记。"""
    existing = load_schedule()
    new_schedule = await build_schedule()
    merged = merge_schedule(existing, new_schedule)
    save_schedule(merged)
    return merged


async def get_world_bloom_notice() -> list[str]:
    """World Link 分段剧情即时通知（章节开放时触发）。"""
    schedule = load_schedule()
    if not schedule:
        return []

    now = current_time_millis()
    check_interval = 1 * 60 * 1000
    messages: list[str] = []
    updated = False

    for chapter in schedule:
        if chapter.get("notified"):
            continue
        open_time = chapter.get("open_time", 0)
        if open_time <= now < open_time + check_interval:
            event_name = chapter.get("event_name", "")
            char_name = chapter.get("character_name", "")
            episode_count = len(chapter.get("episode_ids", []))
            messages.append(
                f"【World Link 剧情开放】{event_name} "
                f"{char_name} 的分段剧情已开放（{episode_count} 话）"
            )
            chapter["notified"] = True
            updated = True

    if updated:
        save_schedule(schedule)

    if messages:
        messages.insert(0, "=====World Link 剧情提醒=====")

    return messages


async def get_world_bloom_daily() -> list[str]:
    """World Link 剧情每日预告：当前进行中的 World Link 活动下一段剧情何时开放。"""
    schedule = load_schedule()
    if not schedule:
        return []

    now = current_time_millis()
    messages: list[str] = []

    # 找出当前进行中的 World Link 活动
    ongoing_events: dict[int, dict] = {}
    for chapter in schedule:
        eid = chapter.get("event_id", 0)
        if eid in ongoing_events:
            continue
        start_at = chapter.get("event_start_at", 0)
        aggregate_at = chapter.get("event_aggregate_at", 0)
        if start_at <= now < aggregate_at:
            ongoing_events[eid] = {
                "name": chapter.get("event_name", ""),
                "aggregate_at": aggregate_at,
            }

    # 对每个进行中的活动，找最近一个未开放的章节
    for eid, event_info in ongoing_events.items():
        upcoming = [
            c for c in schedule
            if c.get("event_id") == eid
            and c.get("open_time", 0) > now
            and not c.get("notified")
        ]
        if not upcoming:
            continue

        next_chapter = upcoming[0]
        remaining_ms = next_chapter["open_time"] - now
        days = remaining_ms // (24 * 60 * 60 * 1000)
        hours = (remaining_ms % (24 * 60 * 60 * 1000)) // (60 * 60 * 1000)

        if days > 0:
            time_str = f"{days} 天 {hours} 小时后"
        else:
            time_str = f"{hours} 小时后"

        messages.append(
            f"【World Link】「{event_info['name']}」"
            f"下一段剧情（{next_chapter['character_name']}）"
            f"将于 {time_str} 开放"
        )

    if messages:
        messages.insert(0, "=====World Link 剧情预告=====")

    return messages
