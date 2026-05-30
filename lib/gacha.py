from datetime import datetime

from ..utils import current_time_millis, get_base_url, load_json, save_json


class SekaiGachaStatus:
    UNKNOWN = 0
    ONGOING = 1
    ENDED = 2
    UPCOMING = 3


class SekaiGachaCardRarityRate:
    def __init__(self, id: int, groupId: int, cardRarityType: str, lotteryType: str, rate: int) -> None:
        self.id = id
        self.groupId = groupId
        self.cardRarityType = cardRarityType
        self.lotteryType = lotteryType
        self.rate = rate

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaCardRarityRate":
        return cls(
            id=data.get("id", 0),
            groupId=data.get("groupId", 0),
            cardRarityType=data.get("cardRarityType", ""),
            lotteryType=data.get("lotteryType", ""),
            rate=data.get("rate", 0),
        )


class SekaiGachaDetail:
    def __init__(self, id: int, gachaId: int, cardId: int, weight: int, isWish: bool) -> None:
        self.id = id
        self.gachaId = gachaId
        self.cardId = cardId
        self.weight = weight
        self.isWish = isWish

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaDetail":
        return cls(
            id=data.get("id", 0),
            gachaId=data.get("gachaId", 0),
            cardId=data.get("cardId", 0),
            weight=data.get("weight", 0),
            isWish=data.get("isWish", False),
        )


class SekaiGachaBehavior:
    def __init__(self) -> None:
        pass

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaBehavior":
        return cls()


class SekaiGachaPickup:
    def __init__(self, id: int, gachaId: int, cardId: int, gachaPickupType: str) -> None:
        self.id = id
        self.gachaId = gachaId
        self.cardId = cardId
        self.gachaPickupType = gachaPickupType

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaPickup":
        return cls(
            id=data.get("id", 0),
            gachaId=data.get("gachaId", 0),
            cardId=data.get("cardId", 0),
            gachaPickupType=data.get("gachaPickupType", ""),
        )


class SekaiGachaPickupCostume:
    def __init__(self) -> None:
        pass

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaPickupCostume":
        return cls()


class SekaiGachaInformation:
    def __init__(self, gachaId: int, summary: str, description: str) -> None:
        self.gachaId = gachaId
        self.summary = summary
        self.description = description

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGachaInformation":
        return cls(
            gachaId=data.get("gachaId", 0),
            summary=data.get("summary", ""),
            description=data.get("description", ""),
        )


class SekaiGacha:
    check_interval = 1 * 60 * 1000

    def __init__(
        self, id: int, gachaType: str, name: str, seq: int,
        gachaCardRarityRateGroupId: int, startAt: int, endAt: int,
        isShowPeriod: bool, gachaCeilItemId: int, wishFixedSelectCount: int,
        wishLimitedSelectCount: int,
        gachaCardRarityRates: list[SekaiGachaCardRarityRate],
        gachaDetails: list[SekaiGachaDetail],
        gachaBehaviors: list[SekaiGachaBehavior],
        gachaPickups: list[SekaiGachaPickup],
        gachaPickupCostumes: list[SekaiGachaPickupCostume],
        gachaInformation: SekaiGachaInformation,
    ) -> None:
        self.id = id
        self.gachaType = gachaType
        self.name = name
        self.seq = seq
        self.gachaCardRarityRateGroupId = gachaCardRarityRateGroupId
        self.startAt = startAt
        self.endAt = endAt
        self.isShowPeriod = isShowPeriod
        self.gachaCeilItemId = gachaCeilItemId
        self.wishFixedSelectCount = wishFixedSelectCount
        self.wishLimitedSelectCount = wishLimitedSelectCount
        self.gachaCardRarityRates = gachaCardRarityRates
        self.gachaDetails = gachaDetails
        self.gachaBehaviors = gachaBehaviors
        self.gachaPickups = gachaPickups
        self.gachaPickupCostumes = gachaPickupCostumes
        self.gachaInformation = gachaInformation

    @classmethod
    def from_json(cls, data: dict) -> "SekaiGacha":
        return cls(
            id=data.get("id", 0),
            gachaType=data.get("gachaType", ""),
            name=data.get("name", ""),
            seq=data.get("seq", 0),
            gachaCardRarityRateGroupId=data.get("gachaCardRarityRateGroupId", 0),
            startAt=data.get("startAt", 0),
            endAt=data.get("endAt", 0),
            isShowPeriod=data.get("isShowPeriod", False),
            gachaCeilItemId=data.get("gachaCeilItemId", 0),
            wishFixedSelectCount=data.get("wishFixedSelectCount", 0),
            wishLimitedSelectCount=data.get("wishLimitedSelectCount", 0),
            gachaCardRarityRates=[
                SekaiGachaCardRarityRate.from_json(item)
                for item in data.get("gachaCardRarityRates", [])
            ],
            gachaDetails=[
                SekaiGachaDetail.from_json(item)
                for item in data.get("gachaDetails", [])
            ],
            gachaBehaviors=[
                SekaiGachaBehavior.from_json(item)
                for item in data.get("gachaBehaviors", [])
            ],
            gachaPickups=[
                SekaiGachaPickup.from_json(item)
                for item in data.get("gachaPickups", [])
            ],
            gachaPickupCostumes=[
                SekaiGachaPickupCostume.from_json(item)
                for item in data.get("gachaPickupCostumes", [])
            ],
            gachaInformation=SekaiGachaInformation.from_json(
                data.get("gachaInformation", {})
            ),
        )

    @property
    def status(self):
        if self.gachaType == "beginner":
            return SekaiGachaStatus.UNKNOWN
        if self.name == "カラフルパスガチャ":
            return SekaiGachaStatus.UNKNOWN
        if not self.isShowPeriod:
            return SekaiGachaStatus.UNKNOWN
        now = current_time_millis()
        if self.startAt <= now <= self.endAt:
            return SekaiGachaStatus.ONGOING
        elif now < self.startAt:
            return SekaiGachaStatus.UPCOMING
        elif now > self.endAt:
            return SekaiGachaStatus.ENDED
        return SekaiGachaStatus.UNKNOWN

    def just_started(self):
        now = current_time_millis()
        return self.startAt <= now <= self.startAt + self.check_interval

    def just_ended(self):
        now = current_time_millis()
        return self.endAt <= now <= self.endAt + self.check_interval

    def is_ended(self):
        return current_time_millis() >= self.endAt

    def ends_in_days(self):
        now = current_time_millis()
        if self.is_ended():
            return 0
        return (self.endAt - now) // (1000 * 60 * 60 * 24)

    def ends_in_hours(self):
        now = current_time_millis()
        if self.is_ended():
            return 0
        return ((self.endAt - now) % (1000 * 60 * 60 * 24)) // (1000 * 60 * 60)

    def daily_notice(self):
        if self.status == SekaiGachaStatus.ONGOING:
            days = self.ends_in_days()
            hours = self.ends_in_hours()
            if days > 0:
                return f"卡池「{self.name}」还有{days}天结束"
            elif hours > 0:
                return f"卡池「{self.name}」还有{hours}小时结束"
        return ""

    def instant_notice(self):
        if self.just_started():
            return f"卡池「{self.name}」已开启！"
        elif self.just_ended():
            return f"卡池「{self.name}」已结束！"
        return ""


GACHA_DATA_FILE = "gachas.json"


async def update_gacha_data():
    await save_json(f"{get_base_url()}/gachas.json", GACHA_DATA_FILE)


async def ensure_gacha_data():
    try:
        gacha_data = await load_json(GACHA_DATA_FILE)
        if not isinstance(gacha_data, list) or len(gacha_data) == 0:
            raise ValueError("Gacha data is empty or invalid")
    except Exception:
        await update_gacha_data()
        gacha_data = await load_json(GACHA_DATA_FILE)
    return gacha_data


async def get_gacha_notice_instant() -> list[str]:
    gacha_data = await ensure_gacha_data()
    if not isinstance(gacha_data, list):
        return []
    messages = []
    for gacha in gacha_data:
        gacha_obj = SekaiGacha.from_json(gacha)
        notice = gacha_obj.instant_notice()
        if notice:
            messages.append(notice)
    return messages


async def get_gacha_notice_daily() -> list[str]:
    gacha_data = await ensure_gacha_data()
    if not isinstance(gacha_data, list):
        return []
    messages = []
    for gacha in gacha_data:
        gacha_obj = SekaiGacha.from_json(gacha)
        notice = gacha_obj.daily_notice()
        if notice:
            messages.append(notice)
    return messages


async def get_gacha_notice(force_daily: bool = False) -> list[str]:
    """返回卡池即时通知，在 12:00/18:00（或 force_daily=True）时附带当前状态。"""
    result: list[str] = []
    now = datetime.now()

    notices = await get_gacha_notice_instant()
    if notices:
        result.extend(notices)

    if force_daily or (now.hour == 12 and now.minute == 0) or (now.hour == 18 and now.minute == 0):
        daily_notices = await get_gacha_notice_daily()
        if daily_notices:
            result.extend(daily_notices)

    if result:
        result.insert(0, "=====PJSK卡池提醒=====")

    return result
