from enum import StrEnum


class PostStatus(StrEnum):
    ACTIVE = "active"
    ERROR = "error"
    NOT_FOUND = "not_found"

    def __str__(self) -> str:
        return str(self.value)
