from ..utils import current_time_millis, get_base_url, load_json, save_json


class SekaiMusic:
    check_interval = 1 * 60 * 1000

    def __init__(
        self, id: int, seq: int, releaseConditionId: int, categories: list[str],
        title: str, pronunciation: str, creatorArtistId: int, lyricist: str,
        composer: str, arranger: str, dancerCount: int, selfDancerPosition: int,
        assetbundleName: str, liveTalkBackgroundAssetbundleName: str,
        publishedAt: int, releasedAt: int, liveStageId: int, fillerSec: float,
        isNewlyWrittenMusic: bool, isFullLength: bool,
    ) -> None:
        self.id = id
        self.seq = seq
        self.releaseConditionId = releaseConditionId
        self.categories = categories
        self.title = title
        self.pronunciation = pronunciation
        self.creatorArtistId = creatorArtistId
        self.lyricist = lyricist
        self.composer = composer
        self.arranger = arranger
        self.dancerCount = dancerCount
        self.selfDancerPosition = selfDancerPosition
        self.assetbundleName = assetbundleName
        self.liveTalkBackgroundAssetbundleName = liveTalkBackgroundAssetbundleName
        self.publishedAt = publishedAt
        self.releasedAt = releasedAt
        self.liveStageId = liveStageId
        self.fillerSec = fillerSec
        self.isNewlyWrittenMusic = isNewlyWrittenMusic
        self.isFullLength = isFullLength

    @classmethod
    def from_json(cls, data: dict) -> "SekaiMusic":
        return cls(
            id=data.get("id", 0),
            seq=data.get("seq", 0),
            releaseConditionId=data.get("releaseConditionId", 0),
            categories=data.get("categories", []),
            title=data.get("title", ""),
            pronunciation=data.get("pronunciation", ""),
            creatorArtistId=data.get("creatorArtistId", 0),
            lyricist=data.get("lyricist", ""),
            composer=data.get("composer", ""),
            arranger=data.get("arranger", ""),
            dancerCount=data.get("dancerCount", 0),
            selfDancerPosition=data.get("selfDancerPosition", 0),
            assetbundleName=data.get("assetbundleName", ""),
            liveTalkBackgroundAssetbundleName=data.get("liveTalkBackgroundAssetbundleName", ""),
            publishedAt=data.get("publishedAt", 0),
            releasedAt=data.get("releasedAt", 0),
            liveStageId=data.get("liveStageId", 0),
            fillerSec=data.get("fillerSec", 0.0),
            isNewlyWrittenMusic=data.get("isNewlyWrittenMusic", False),
            isFullLength=data.get("isFullLength", False),
        )

    def is_just_published(self) -> bool:
        now = current_time_millis()
        return self.publishedAt <= now < self.publishedAt + self.check_interval

    def instance_notice(self) -> str:
        if self.is_just_published():
            return f"新谱发布「{self.title}」"
        return ""


MUSIC_DATA_FILE = "musics.json"


async def update_music_data():
    await save_json(f"{get_base_url()}/musics.json", MUSIC_DATA_FILE)


async def ensure_music_data():
    try:
        music_data = await load_json(MUSIC_DATA_FILE)
        if not isinstance(music_data, list) or len(music_data) == 0:
            raise ValueError("Invalid music data")
        return music_data
    except Exception:
        await update_music_data()
        music_data = await load_json(MUSIC_DATA_FILE)
        if not isinstance(music_data, list) or len(music_data) == 0:
            raise ValueError("Invalid music data after update")
        return music_data


async def get_music_notice() -> list[str]:
    """返回新谱发布的即时通知。"""
    result: list[str] = []
    music_data = await ensure_music_data() or []
    musics = [SekaiMusic.from_json(item) for item in music_data]
    musics.sort(key=lambda x: x.id, reverse=True)
    for music in musics:
        notice = music.instance_notice()
        if notice:
            result.append(notice)
    if result:
        result.insert(0, "=====PJSK新谱提醒=====")
    return result
