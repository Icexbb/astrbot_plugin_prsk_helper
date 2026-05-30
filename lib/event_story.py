from ..utils import get_base_url, load_json, save_json


class EventStoryEpisodeReward:
    def __init__(self, storyType: str, resourceBoxId: int) -> None:
        self.storyType = storyType
        self.resourceBoxId = resourceBoxId

    @classmethod
    def from_json(cls, data: dict) -> "EventStoryEpisodeReward":
        return cls(
            storyType=data.get("storyType", ""),
            resourceBoxId=data.get("resourceBoxId", 0),
        )


class EventStoryEpisode:
    def __init__(
        self, id: int, eventStoryId: int, episodeNo: int, title: str,
        assetbundleName: str, scenarioId: str, releaseConditionId: int,
        episodeRewards: list[EventStoryEpisodeReward],
    ) -> None:
        self.id = id
        self.eventStoryId = eventStoryId
        self.episodeNo = episodeNo
        self.title = title
        self.assetbundleName = assetbundleName
        self.scenarioId = scenarioId
        self.releaseConditionId = releaseConditionId
        self.episodeRewards = episodeRewards

    @classmethod
    def from_json(cls, data: dict) -> "EventStoryEpisode":
        return cls(
            id=data.get("id", 0),
            eventStoryId=data.get("eventStoryId", 0),
            episodeNo=data.get("episodeNo", 0),
            title=data.get("title", ""),
            assetbundleName=data.get("assetbundleName", ""),
            scenarioId=data.get("scenarioId", ""),
            releaseConditionId=data.get("releaseConditionId", 0),
            episodeRewards=[
                EventStoryEpisodeReward.from_json(item)
                for item in data.get("episodeRewards", [])
            ],
        )


class EventStory:
    def __init__(
        self, id: int, eventId: int, outline: str,
        bannerGameCharacterUnitId: int, assetbundleName: str,
        eventStoryEpisodes: list[EventStoryEpisode],
    ) -> None:
        self.id = id
        self.eventId = eventId
        self.outline = outline
        self.bannerGameCharacterUnitId = bannerGameCharacterUnitId
        self.assetbundleName = assetbundleName
        self.eventStoryEpisodes = eventStoryEpisodes

    @classmethod
    def from_json(cls, data: dict) -> "EventStory":
        return cls(
            id=data.get("id", 0),
            eventId=data.get("eventId", 0),
            outline=data.get("outline", ""),
            bannerGameCharacterUnitId=data.get("bannerGameCharacterUnitId", 0),
            assetbundleName=data.get("assetbundleName", ""),
            eventStoryEpisodes=[
                EventStoryEpisode.from_json(item)
                for item in data.get("eventStoryEpisodes", [])
            ],
        )


EVENT_STORIES_FILE = "eventStories.json"


async def update_event_stories():
    await save_json(
        f"{get_base_url()}/eventStories.json", EVENT_STORIES_FILE,
    )


async def get_event_stories() -> list[EventStory]:
    data = await load_json(EVENT_STORIES_FILE)
    if not isinstance(data, list):
        return []
    return [EventStory.from_json(item) for item in data]
