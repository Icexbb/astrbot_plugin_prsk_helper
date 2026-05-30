from ..utils import fetch_json, get_base_url


class Version:
    def __init__(self, major: int, minor: int, patch: int, extra: int = 0) -> None:
        self.major = major
        self.minor = minor
        self.patch = patch
        self.extra = extra

    @classmethod
    def from_string(cls, version_str: str) -> "Version":
        parts = version_str.split(".")
        major = int(parts[0] or "0") if len(parts) > 0 else 0
        minor = int(parts[1] or "0") if len(parts) > 1 else 0
        patch = int(parts[2] or "0") if len(parts) > 2 else 0
        extra = int(parts[3] or "0") if len(parts) > 3 else 0
        return cls(major=major, minor=minor, patch=patch, extra=extra)

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}.{self.extra}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return (
            self.major == other.major
            and self.minor == other.minor
            and self.patch == other.patch
            and self.extra == other.extra
        )

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return (
            self.major < other.major
            or (self.major == other.major and self.minor < other.minor)
            or (self.major == other.major and self.minor == other.minor and self.patch < other.patch)
            or (self.major == other.major and self.minor == other.minor and self.patch == other.patch and self.extra < other.extra)
        )

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return (
            self.major > other.major
            or (self.major == other.major and self.minor > other.minor)
            or (self.major == other.major and self.minor == other.minor and self.patch > other.patch)
            or (self.major == other.major and self.minor == other.minor and self.patch == other.patch and self.extra > other.extra)
        )


class SekaiDbVersion:
    def __init__(self, appVersion: Version, assetVersion: Version, dataVersion: Version, multiPlayVersion: str) -> None:
        self.appVersion = appVersion
        self.assetVersion = assetVersion
        self.dataVersion = dataVersion
        self.multiPlayVersion = multiPlayVersion

    @classmethod
    def from_json(cls, data: dict) -> "SekaiDbVersion":
        return cls(
            appVersion=Version.from_string(data.get("appVersion", "")),
            assetVersion=Version.from_string(data.get("assetVersion", "")),
            dataVersion=Version.from_string(data.get("dataVersion", "")),
            multiPlayVersion=str(data.get("multiPlayVersion", "")),
        )

    def __eq__(self, value: object) -> bool:
        if not isinstance(value, SekaiDbVersion):
            return False
        return (
            self.appVersion == value.appVersion
            and self.assetVersion == value.assetVersion
            and self.dataVersion == value.dataVersion
            and self.multiPlayVersion == value.multiPlayVersion
        )

    def __lt__(self, value: object) -> bool:
        if not isinstance(value, SekaiDbVersion):
            return NotImplemented
        return (
            self.appVersion < value.appVersion
            or self.assetVersion < value.assetVersion
            or self.dataVersion < value.dataVersion
            or self.multiPlayVersion < value.multiPlayVersion
        )

    def __gt__(self, value: object) -> bool:
        if not isinstance(value, SekaiDbVersion):
            return NotImplemented
        return (
            self.appVersion > value.appVersion
            or self.assetVersion > value.assetVersion
            or self.dataVersion > value.dataVersion
            or self.multiPlayVersion > value.multiPlayVersion
        )

    def __str__(self) -> str:
        return f"App Version: {self.appVersion}, Asset Version: {self.assetVersion}, Data Version: {self.dataVersion}, Multi Play Version: {self.multiPlayVersion}"

    def to_dict(self) -> dict:
        return {
            "appVersion": str(self.appVersion),
            "assetVersion": str(self.assetVersion),
            "dataVersion": str(self.dataVersion),
            "multiPlayVersion": self.multiPlayVersion,
        }


async def get_version_remote() -> SekaiDbVersion:
    resp = await fetch_json(f"{get_base_url()}/versions.json")
    return SekaiDbVersion.from_json(resp)
