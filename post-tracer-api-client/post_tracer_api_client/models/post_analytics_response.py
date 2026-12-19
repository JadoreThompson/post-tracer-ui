from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform import Platform
from ..models.post_status import PostStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_snapshot_response import PostSnapshotResponse
    from ..models.window_analytics import WindowAnalytics


T = TypeVar("T", bound="PostAnalyticsResponse")


@_attrs_define
class PostAnalyticsResponse:
    """
    Attributes:
        post_id (UUID):
        campaign_id (UUID):
        platform (Platform):
        url (str):
        status (PostStatus):
        uploaded_at (datetime.datetime):
        timeline (list[PostSnapshotResponse]):
        analytics_24h (WindowAnalytics):
        analytics_48h (WindowAnalytics):
        latest (None | PostSnapshotResponse | Unset):
    """

    post_id: UUID
    campaign_id: UUID
    platform: Platform
    url: str
    status: PostStatus
    uploaded_at: datetime.datetime
    timeline: list[PostSnapshotResponse]
    analytics_24h: WindowAnalytics
    analytics_48h: WindowAnalytics
    latest: None | PostSnapshotResponse | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.post_snapshot_response import PostSnapshotResponse  # noqa: PLC0415

        post_id = str(self.post_id)

        campaign_id = str(self.campaign_id)

        platform = self.platform.value

        url = self.url

        status = self.status.value

        uploaded_at = self.uploaded_at.isoformat()

        timeline = []
        for timeline_item_data in self.timeline:
            timeline_item = timeline_item_data.to_dict()
            timeline.append(timeline_item)

        analytics_24h = self.analytics_24h.to_dict()

        analytics_48h = self.analytics_48h.to_dict()

        latest: dict[str, Any] | None | Unset
        if isinstance(self.latest, Unset):
            latest = UNSET
        elif isinstance(self.latest, PostSnapshotResponse):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "post_id": post_id,
                "campaign_id": campaign_id,
                "platform": platform,
                "url": url,
                "status": status,
                "uploaded_at": uploaded_at,
                "timeline": timeline,
                "analytics_24h": analytics_24h,
                "analytics_48h": analytics_48h,
            }
        )
        if latest is not UNSET:
            field_dict["latest"] = latest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_snapshot_response import PostSnapshotResponse  # noqa: PLC0415
        from ..models.window_analytics import WindowAnalytics  # noqa: PLC0415

        d = dict(src_dict)
        post_id = UUID(d.pop("post_id"))

        campaign_id = UUID(d.pop("campaign_id"))

        platform = Platform(d.pop("platform"))

        url = d.pop("url")

        status = PostStatus(d.pop("status"))

        uploaded_at = datetime.datetime.fromisoformat(d.pop("uploaded_at"))

        timeline = []
        _timeline = d.pop("timeline")
        for timeline_item_data in _timeline:
            timeline_item = PostSnapshotResponse.from_dict(timeline_item_data)

            timeline.append(timeline_item)

        analytics_24h = WindowAnalytics.from_dict(d.pop("analytics_24h"))

        analytics_48h = WindowAnalytics.from_dict(d.pop("analytics_48h"))

        def _parse_latest(data: object) -> None | PostSnapshotResponse | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_0 = PostSnapshotResponse.from_dict(data)

                return latest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PostSnapshotResponse | Unset, data)

        latest = _parse_latest(d.pop("latest", UNSET))

        post_analytics_response = cls(
            post_id=post_id,
            campaign_id=campaign_id,
            platform=platform,
            url=url,
            status=status,
            uploaded_at=uploaded_at,
            timeline=timeline,
            analytics_24h=analytics_24h,
            analytics_48h=analytics_48h,
            latest=latest,
        )

        post_analytics_response.additional_properties = d
        return post_analytics_response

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
