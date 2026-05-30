from ..utils import get_base_url, load_json, save_json

GAME_CHARACTERS_FILE = "gameCharacters.json"


class GameCharacter:
    def __init__(
        self, id: int, seq: int, resourceId: int,
        firstName: str, givenName: str,
        firstNameRuby: str, givenNameRuby: str,
        unit: str,
    ) -> None:
        self.id = id
        self.seq = seq
        self.resourceId = resourceId
        self.firstName = firstName
        self.givenName = givenName
        self.firstNameRuby = firstNameRuby
        self.givenNameRuby = givenNameRuby
        self.unit = unit

    @property
    def full_name(self) -> str:
        return f"{self.firstName}{self.givenName}"

    @classmethod
    def from_json(cls, data: dict) -> "GameCharacter":
        return cls(
            id=data.get("id", 0),
            seq=data.get("seq", 0),
            resourceId=data.get("resourceId", 0),
            firstName=data.get("firstName", ""),
            givenName=data.get("givenName", ""),
            firstNameRuby=data.get("firstNameRuby", ""),
            givenNameRuby=data.get("givenNameRuby", ""),
            unit=data.get("unit", ""),
        )


async def update_game_characters():
    await save_json(
        f"{get_base_url()}/gameCharacters.json", GAME_CHARACTERS_FILE,
    )


async def get_character_map() -> dict[int, "GameCharacter"]:
    """返回 {character_id: GameCharacter} 映射表。"""
    data = await load_json(GAME_CHARACTERS_FILE)
    if not isinstance(data, list):
        return {}
    return {
        c["id"]: GameCharacter.from_json(c)
        for c in data
    }
