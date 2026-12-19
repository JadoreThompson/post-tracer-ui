from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform import Platform
from ..models.post_status import PostStatus

T = TypeVar("T", bound="PostResponse")


@_attrs_define
class PostResponse:
    """
    Attributes:
        id (UUID):
        campaign_id (UUID):
        platform (Platform):
        url (str):
        status (PostStatus):
        uploaded_at (datetime.datetime):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    campaign_id: UUID
    platform: Platform
    url: str
    status: PostStatus
    uploaded_at: datetime.datetime
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        campaign_id = str(self.campaign_id)

        platform = self.platform.value

        url = self.url

        status = self.status.value

        uploaded_at = self.uploaded_at.isoformat()

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "campaign_id": campaign_id,
                "platform": platform,
                "url": url,
                "status": status,
                "uploaded_at": uploaded_at,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        campaign_id = UUID(d.pop("campaign_id"))

        platform = Platform(d.pop("platform"))

        url = d.pop("url")

        status = PostStatus(d.pop("status"))

        uploaded_at = datetime.datetime.fromisoformat(d.pop("uploaded_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        post_response = cls(
            id=id,
            campaign_id=campaign_id,
            platform=platform,
            url=url,
            status=status,
            uploaded_at=uploaded_at,
            created_at=created_at,
            updated_at=updated_at,
        )

        post_response.additional_properties = d
        return post_response

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
