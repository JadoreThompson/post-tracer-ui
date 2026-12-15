from enum import StrEnum


class PostSortField(StrEnum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    UPLOADED_AT = "uploaded_at"

    def __str__(self) -> str:
        return str(self.value)
