from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_dashboard_summary import PostDashboardSummary
    from ..models.post_metrics import PostMetrics


T = TypeVar("T", bound="DashboardResponse")


@_attrs_define
class DashboardResponse:
    """
    Attributes:
        total_posts (int):
        posts_with_metrics (int):
        totals (PostMetrics):
        metrics_24h (PostMetrics):
        metrics_48h (PostMetrics):
        posts (list[PostDashboardSummary]):
        campaign_id (None | Unset | UUID):
    """

    total_posts: int
    posts_with_metrics: int
    totals: PostMetrics
    metrics_24h: PostMetrics
    metrics_48h: PostMetrics
    posts: list[PostDashboardSummary]
    campaign_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total_posts = self.total_posts

        posts_with_metrics = self.posts_with_metrics

        totals = self.totals.to_dict()

        metrics_24h = self.metrics_24h.to_dict()

        metrics_48h = self.metrics_48h.to_dict()

        posts = []
        for posts_item_data in self.posts:
            posts_item = posts_item_data.to_dict()
            posts.append(posts_item)

        campaign_id: None | str | Unset
        if isinstance(self.campaign_id, Unset):
            campaign_id = UNSET
        elif isinstance(self.campaign_id, UUID):
            campaign_id = str(self.campaign_id)
        else:
            campaign_id = self.campaign_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total_posts": total_posts,
                "posts_with_metrics": posts_with_metrics,
                "totals": totals,
                "metrics_24h": metrics_24h,
                "metrics_48h": metrics_48h,
                "posts": posts,
            }
        )
        if campaign_id is not UNSET:
            field_dict["campaign_id"] = campaign_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_dashboard_summary import PostDashboardSummary  # noqa: PLC0415
        from ..models.post_metrics import PostMetrics  # noqa: PLC0415

        d = dict(src_dict)
        total_posts = d.pop("total_posts")

        posts_with_metrics = d.pop("posts_with_metrics")

        totals = PostMetrics.from_dict(d.pop("totals"))

        metrics_24h = PostMetrics.from_dict(d.pop("metrics_24h"))

        metrics_48h = PostMetrics.from_dict(d.pop("metrics_48h"))

        posts = []
        _posts = d.pop("posts")
        for posts_item_data in _posts:
            posts_item = PostDashboardSummary.from_dict(posts_item_data)

            posts.append(posts_item)

        def _parse_campaign_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                campaign_id_type_0 = UUID(data)

                return campaign_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        campaign_id = _parse_campaign_id(d.pop("campaign_id", UNSET))

        dashboard_response = cls(
            total_posts=total_posts,
            posts_with_metrics=posts_with_metrics,
            totals=totals,
            metrics_24h=metrics_24h,
            metrics_48h=metrics_48h,
            posts=posts,
            campaign_id=campaign_id,
        )

        dashboard_response.additional_properties = d
        return dashboard_response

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
