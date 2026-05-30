from ..utils import current_time_millis, fetch_img, get_base_url, load_json, save_json


class SekaiStamp:
    check_interval = 1 * 60 * 1000

    def __init__(
        self, id: int, stampType: str, seq: int, name: str,
        assetbundleName: str, balloonAssetbundleName: str,
        characterId1: int, characterId2: int, gameCharacterUnitId: int,
        archivePublishedAt: int, description: str,
    ) -> None:
        self.id = id
        self.stampType = stampType
        self.seq = seq
        self.name = name
        self.assetbundleName = assetbundleName
        self.balloonAssetbundleName = balloonAssetbundleName
        self.characterId1 = characterId1
        self.characterId2 = characterId2
        self.gameCharacterUnitId = gameCharacterUnitId
        self.archivePublishedAt = archivePublishedAt
        self.description = description

    @classmethod
    def from_json(cls, data: dict) -> "SekaiStamp":
        return cls(
            id=data.get("id", 0),
            stampType=data.get("stampType", ""),
            seq=data.get("seq", 0),
            name=data.get("name", ""),
            assetbundleName=data.get("assetbundleName", ""),
            balloonAssetbundleName=data.get("balloonAssetbundleName", ""),
            characterId1=data.get("characterId1", 0),
            characterId2=data.get("characterId2", 0),
            gameCharacterUnitId=data.get("gameCharacterUnitId", 0),
            archivePublishedAt=data.get("archivePublishedAt", 0),
            description=data.get("description", ""),
        )

    @property
    def stamp_url(self) -> str:
        return f"https://storage.sekai.best/sekai-jp-assets/stamp/{self.assetbundleName}/{self.assetbundleName}.png"

    def is_just_published(self) -> bool:
        now = current_time_millis()
        return self.archivePublishedAt <= now < self.archivePublishedAt + self.check_interval

    def instance_notice(self) -> str:
        if not self.is_just_published():
            return ""
        return f"新贴纸上线：{self.name}"


STAMP_DATA_FILE = "stamps.json"


async def update_stamp_data():
    await save_json(f"{get_base_url()}/stamps.json", STAMP_DATA_FILE)


async def ensure_stamp_data():
    try:
        stamp_data = await load_json(STAMP_DATA_FILE)
        if not isinstance(stamp_data, list) or len(stamp_data) == 0:
            raise ValueError("Invalid stamp data")
        return stamp_data
    except Exception:
        await update_stamp_data()
        stamp_data = await load_json(STAMP_DATA_FILE)
        if not isinstance(stamp_data, list) or len(stamp_data) == 0:
            raise ValueError("Invalid stamp data after update")
    return stamp_data


async def get_stamp_notice() -> list:
    """返回通知列表，每个元素是 dict: {"type": "text", "data": str} 或 {"type": "image_bytes", "data": bytes}"""
    result = []
    stamp_data = await ensure_stamp_data() or []
    stamps = [SekaiStamp.from_json(item) for item in stamp_data]
    stamps.sort(key=lambda x: x.id, reverse=True)
    for stamp in stamps:
        notice = stamp.instance_notice()
        if notice:
            result.append({"type": "text", "data": "=====PJSK新贴纸提醒=====\n"})
            result.append({"type": "text", "data": notice + "\n"})
            img_bytes = await fetch_img(stamp.stamp_url)
            result.append({"type": "image_bytes", "data": img_bytes})
            result.append({"type": "text", "data": "\n"})
            break
    return result
