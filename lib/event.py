from datetime import datetime

from ..utils import current_time_millis, get_base_url, load_json, save_json


class SekaiEventStatus:
    NOT_STARTED = "NOT_STARTED"
    ONGOING = "ONGOING"
    AGGREGATION = "AGGREGATION"
    ENDED = "ENDED"


class SekaiEvent:
    check_interval = 1 * 60 * 1000

    def __init__(
        self, id: int, eventType: str, name: str, assetbundleName: str,
        bgmAssetbundleName: str, eventOnlyComponentDisplayStartAt: int,
        startAt: int, aggregateAt: int, rankingAnnounceAt: int,
        distributionStartAt: int, eventOnlyComponentDisplayEndAt: int,
        closedAt: int, distributionEndAt: int, virtualLiveId: int,
        unit: str, isCountLeaderCharacterPlay: bool,
    ) -> None:
        self.id = id
        self.eventType = eventType
        self.name = name
        self.assetbundleName = assetbundleName
        self.bgmAssetbundleName = bgmAssetbundleName
        self.eventOnlyComponentDisplayStartAt = eventOnlyComponentDisplayStartAt
        self.startAt = startAt
        self.aggregateAt = aggregateAt
        self.rankingAnnounceAt = rankingAnnounceAt
        self.distributionStartAt = distributionStartAt
        self.eventOnlyComponentDisplayEndAt = eventOnlyComponentDisplayEndAt
        self.closedAt = closedAt
        self.distributionEndAt = distributionEndAt
        self.virtualLiveId = virtualLiveId
        self.unit = unit
        self.isCountLeaderCharacterPlay = isCountLeaderCharacterPlay

    @classmethod
    def from_json(cls, data: dict) -> "SekaiEvent":
        return cls(
            id=data.get("id", 0),
            eventType=data.get("eventType", ""),
            name=data.get("name", ""),
            assetbundleName=data.get("assetbundleName", ""),
            bgmAssetbundleName=data.get("bgmAssetbundleName", ""),
            eventOnlyComponentDisplayStartAt=data.get("eventOnlyComponentDisplayStartAt", 0),
            startAt=data.get("startAt", 0),
            aggregateAt=data.get("aggregateAt", 0),
            rankingAnnounceAt=data.get("rankingAnnounceAt", 0),
            distributionStartAt=data.get("distributionStartAt", 0),
            eventOnlyComponentDisplayEndAt=data.get("eventOnlyComponentDisplayEndAt", 0),
            closedAt=data.get("closedAt", 0),
            distributionEndAt=data.get("distributionEndAt", 0),
            virtualLiveId=data.get("virtualLiveId", 0),
            unit=data.get("unit", ""),
            isCountLeaderCharacterPlay=data.get("isCountLeaderCharacterPlay", False),
        )

    @property
    def status(self):
        now = current_time_millis()
        if now < self.startAt:
            return SekaiEventStatus.NOT_STARTED
        elif self.startAt <= now < self.aggregateAt:
            return SekaiEventStatus.ONGOING
        elif self.aggregateAt <= now < self.closedAt:
            return SekaiEventStatus.AGGREGATION
        else:
            return SekaiEventStatus.ENDED

    def just_started(self) -> bool:
        now = current_time_millis()
        last_time = now - self.check_interval
        return last_time < self.startAt <= now

    def just_aggregated(self) -> bool:
        now = current_time_millis()
        last_time = now - self.check_interval
        return last_time < self.aggregateAt <= now

    def just_ended(self) -> bool:
        now = current_time_millis()
        last_time = now - self.check_interval
        return last_time < self.closedAt <= now

    def start_in(self) -> int:
        now = current_time_millis()
        if now >= self.startAt:
            return 0
        return max(0, self.startAt - now)

    def start_in_days(self) -> int:
        return self.start_in() // (24 * 60 * 60 * 1000)

    def start_in_hours(self) -> int:
        return (self.start_in() % (24 * 60 * 60 * 1000)) // (60 * 60 * 1000)

    def event_remains(self) -> int:
        now = current_time_millis()
        if now >= self.aggregateAt:
            return 0
        return max(0, self.aggregateAt - now)

    def event_remains_days(self) -> int:
        return self.event_remains() // (24 * 60 * 60 * 1000)

    def event_remains_hours(self) -> int:
        return (self.event_remains() % (24 * 60 * 60 * 1000)) // (60 * 60 * 1000)

    def aggregation_remains(self) -> int:
        now = current_time_millis()
        if now >= self.closedAt:
            return 0
        return max(0, self.closedAt - now)

    def aggregation_remains_days(self) -> int:
        return self.aggregation_remains() // (24 * 60 * 60 * 1000)

    def aggregation_remains_hours(self) -> int:
        return (self.aggregation_remains() % (24 * 60 * 60 * 1000)) // (60 * 60 * 1000)

    def daily_notice(self) -> str:
        if self.status == SekaiEventStatus.NOT_STARTED:
            return f"【活动预告】{self.name}将于{self.start_in_days()}天{self.start_in_hours()}小时后开启"
        elif self.status == SekaiEventStatus.ONGOING:
            days = self.event_remains_days()
            hours = self.event_remains_hours()
            if days > 0:
                return f"【活动进行中】{self.name}，距离活动结束还有{days}天"
            elif days == 0 and hours > 0:
                return f"【活动进行中】{self.name}，距离活动结束还有{hours}小时"
            return ""
        elif self.status == SekaiEventStatus.AGGREGATION:
            return f"【活动结算中】{self.name}，距离结算结束还有{self.aggregation_remains_days()}天{self.aggregation_remains_hours()}小时"
        else:
            return ""

    def instant_notice(self) -> str:
        if self.just_started():
            return f"【活动开始】{self.name}已经开始"
        elif self.just_aggregated():
            return f"【活动结算】{self.name}已经进入结算阶段"
        elif self.just_ended():
            return f"【活动结束】{self.name}已经结束"
        return ""


EVENT_DATA_FILE = "events.json"


async def update_event_data():
    await save_json(f"{get_base_url()}/events.json", EVENT_DATA_FILE)


async def ensure_event_data():
    try:
        event_data = await load_json(EVENT_DATA_FILE)
        if not isinstance(event_data, list) or len(event_data) == 0:
            raise ValueError("Event data is empty or invalid")
    except Exception:
        await update_event_data()
        event_data = await load_json(EVENT_DATA_FILE)
    return event_data


async def get_event_notice_instant() -> list[str]:
    event_data = await ensure_event_data() or []
    events = [SekaiEvent.from_json(item) for item in event_data]
    events.sort(key=lambda x: x.id, reverse=True)
    notice = []
    for item in events:
        instant = item.instant_notice()
        if instant:
            notice.append(instant)
    return notice


async def get_event_notice_daily() -> list[str]:
    event_data = await ensure_event_data() or []
    events = [SekaiEvent.from_json(item) for item in event_data]
    events.sort(key=lambda x: x.id, reverse=True)
    notice = []
    for item in events:
        daily = item.daily_notice()
        if daily:
            notice.append(daily)
    return notice


async def get_event_notice(force_daily: bool = False) -> list[str]:
    """返回活动即时通知，在 12:00/18:00（或 force_daily=True）时附带当前状态。"""
    result: list[str] = []
    now = datetime.now()

    notices = await get_event_notice_instant()
    for notice in notices:
        result.append(notice)

    if force_daily or (now.hour == 12 and now.minute == 0) or (now.hour == 18 and now.minute == 0):
        notices = await get_event_notice_daily()
        for notice in notices:
            result.append(notice)

    if result:
        result.insert(0, "=====PJSK活动提醒=====")

    return result
