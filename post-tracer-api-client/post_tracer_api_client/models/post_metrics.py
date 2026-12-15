from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostMetrics")


@_attrs_define
class PostMetrics:
    """
    Attributes:
        views (int | Unset):  Default: 0.
        likes (int | Unset):  Default: 0.
        comments (int | Unset):  Default: 0.
        shares (int | Unset):  Default: 0.
        saves (int | Unset):  Default: 0.
    """

    views: int | Unset = 0
    likes: int | Unset = 0
    comments: int | Unset = 0
    shares: int | Unset = 0
    saves: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        views = self.views

        likes = self.likes

        comments = self.comments

        shares = self.shares

        saves = self.saves

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if views is not UNSET:
            field_dict["views"] = views
        if likes is not UNSET:
            field_dict["likes"] = likes
        if comments is not UNSET:
            field_dict["comments"] = comments
        if shares is not UNSET:
            field_dict["shares"] = shares
        if saves is not UNSET:
            field_dict["saves"] = saves

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        views = d.pop("views", UNSET)

        likes = d.pop("likes", UNSET)

        comments = d.pop("comments", UNSET)

        shares = d.pop("shares", UNSET)

        saves = d.pop("saves", UNSET)

        post_metrics = cls(
            views=views,
            likes=likes,
            comments=comments,
            shares=shares,
            saves=saves,
        )

        post_metrics.additional_properties = d
        return post_metrics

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
