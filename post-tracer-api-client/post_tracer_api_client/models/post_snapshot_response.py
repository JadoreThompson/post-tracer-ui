from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PostSnapshotResponse")


@_attrs_define
class PostSnapshotResponse:
    """
    Attributes:
        id (UUID):
        post_id (UUID):
        captured_at (datetime.datetime):
        views (int):
        likes (int):
        comments (int):
        shares (int):
        saves (int):
    """

    id: UUID
    post_id: UUID
    captured_at: datetime.datetime
    views: int
    likes: int
    comments: int
    shares: int
    saves: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        post_id = str(self.post_id)

        captured_at = self.captured_at.isoformat()

        views = self.views

        likes = self.likes

        comments = self.comments

        shares = self.shares

        saves = self.saves

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "post_id": post_id,
                "captured_at": captured_at,
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        post_id = UUID(d.pop("post_id"))

        captured_at = datetime.datetime.fromisoformat(d.pop("captured_at"))

        views = d.pop("views")

        likes = d.pop("likes")

        comments = d.pop("comments")

        shares = d.pop("shares")

        saves = d.pop("saves")

        post_snapshot_response = cls(
            id=id,
            post_id=post_id,
            captured_at=captured_at,
            views=views,
            likes=likes,
            comments=comments,
            shares=shares,
            saves=saves,
        )

        post_snapshot_response.additional_properties = d
        return post_snapshot_response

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
