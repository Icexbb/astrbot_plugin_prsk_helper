from ..utils import get_base_url, load_json, save_json


class ReleaseCondition:
    def __init__(
        self, id: int, sentence: str, releaseConditionType: str,
        releaseConditionTypeLevel: int = 0,
    ) -> None:
        self.id = id
        self.sentence = sentence
        self.releaseConditionType = releaseConditionType
        self.releaseConditionTypeLevel = releaseConditionTypeLevel

    @classmethod
    def from_json(cls, data: dict) -> "ReleaseCondition":
        return cls(
            id=data.get("id", 0),
            sentence=data.get("sentence", ""),
            releaseConditionType=data.get("releaseConditionType", ""),
            releaseConditionTypeLevel=data.get("releaseConditionTypeLevel", 0),
        )


RELEASE_CONDITIONS_FILE = "releaseConditions.json"


async def update_release_conditions():
    await save_json(
        f"{get_base_url()}/releaseConditions.json", RELEASE_CONDITIONS_FILE,
    )


async def get_release_conditions() -> list[ReleaseCondition]:
    data = await load_json(RELEASE_CONDITIONS_FILE)
    if not isinstance(data, list):
        return []
    return [ReleaseCondition.from_json(item) for item in data]
