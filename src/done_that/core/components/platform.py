from enum import Enum
from abc import ABC, abstractmethod

# class PlatformName(Enum):
#     LOCAL = "local"
#     STEAM = "steam"
#     GOG = "gog"
#     EPIC = "epic"
#     MICROSOFT = "microsoft"


class Platform(ABC):
    platform_name: str
    owned_ids: set

    def __init__(self) -> None:
        self.owned_ids = {
            "",
        }

    def ownership_check(self, ids_on_platform: set[str]) -> bool:
        for id in ids_on_platform:
            result: bool = id in self.owned_ids
            if result:
                return result
        return False

    def mark_as_owned(self, id_on_platform: str | list[str] | set[str]):
        if isinstance(id_on_platform, str):
            self.owned_ids.update([id_on_platform])
        else:
            self.owned_ids.update(id_on_platform)

    def set_ownership(self, id_on_platform: str, owned: bool):
        if owned:
            self.mark_as_owned(id_on_platform)
        else:
            self.owned_ids.discard(id_on_platform)
