from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_metrics import PostMetrics


T = TypeVar("T", bound="WindowAnalytics")


@_attrs_define
class WindowAnalytics:
    """
    Attributes:
        window_hours (int):
        target_at (datetime.datetime):
        sampled_at (datetime.datetime | None | Unset):
        metrics (None | PostMetrics | Unset):
        delta (None | PostMetrics | Unset):
        error_hours (float | None | Unset):
    """

    window_hours: int
    target_at: datetime.datetime
    sampled_at: datetime.datetime | None | Unset = UNSET
    metrics: None | PostMetrics | Unset = UNSET
    delta: None | PostMetrics | Unset = UNSET
    error_hours: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.post_metrics import PostMetrics  # noqa: PLC0415

        window_hours = self.window_hours

        target_at = self.target_at.isoformat()

        sampled_at: None | str | Unset
        if isinstance(self.sampled_at, Unset):
            sampled_at = UNSET
        elif isinstance(self.sampled_at, datetime.datetime):
            sampled_at = self.sampled_at.isoformat()
        else:
            sampled_at = self.sampled_at

        metrics: dict[str, Any] | None | Unset
        if isinstance(self.metrics, Unset):
            metrics = UNSET
        elif isinstance(self.metrics, PostMetrics):
            metrics = self.metrics.to_dict()
        else:
            metrics = self.metrics

        delta: dict[str, Any] | None | Unset
        if isinstance(self.delta, Unset):
            delta = UNSET
        elif isinstance(self.delta, PostMetrics):
            delta = self.delta.to_dict()
        else:
            delta = self.delta

        error_hours: float | None | Unset
        if isinstance(self.error_hours, Unset):
            error_hours = UNSET
        else:
            error_hours = self.error_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_hours": window_hours,
                "target_at": target_at,
            }
        )
        if sampled_at is not UNSET:
            field_dict["sampled_at"] = sampled_at
        if metrics is not UNSET:
            field_dict["metrics"] = metrics
        if delta is not UNSET:
            field_dict["delta"] = delta
        if error_hours is not UNSET:
            field_dict["error_hours"] = error_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_metrics import PostMetrics  # noqa: PLC0415

        d = dict(src_dict)
        window_hours = d.pop("window_hours")

        target_at = datetime.datetime.fromisoformat(d.pop("target_at"))

        def _parse_sampled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sampled_at_type_0 = datetime.datetime.fromisoformat(data)

                return sampled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sampled_at = _parse_sampled_at(d.pop("sampled_at", UNSET))

        def _parse_metrics(data: object) -> None | PostMetrics | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                metrics_type_0 = PostMetrics.from_dict(data)

                return metrics_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PostMetrics | Unset, data)

        metrics = _parse_metrics(d.pop("metrics", UNSET))

        def _parse_delta(data: object) -> None | PostMetrics | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                delta_type_0 = PostMetrics.from_dict(data)

                return delta_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PostMetrics | Unset, data)

        delta = _parse_delta(d.pop("delta", UNSET))

        def _parse_error_hours(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        error_hours = _parse_error_hours(d.pop("error_hours", UNSET))

        window_analytics = cls(
            window_hours=window_hours,
            target_at=target_at,
            sampled_at=sampled_at,
            metrics=metrics,
            delta=delta,
            error_hours=error_hours,
        )

        window_analytics.additional_properties = d
        return window_analytics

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
