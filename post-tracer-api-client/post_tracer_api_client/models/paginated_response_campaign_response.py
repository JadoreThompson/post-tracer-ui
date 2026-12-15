from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.campaign_response import CampaignResponse


T = TypeVar("T", bound="PaginatedResponseCampaignResponse")


@_attrs_define
class PaginatedResponseCampaignResponse:
    """
    Attributes:
        page (int):
        size (int):
        data (list[CampaignResponse]):
        has_next (bool):
    """

    page: int
    size: int
    data: list[CampaignResponse]
    has_next: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        page = self.page

        size = self.size

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        has_next = self.has_next

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "page": page,
                "size": size,
                "data": data,
                "has_next": has_next,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_response import CampaignResponse  # noqa: PLC0415

        d = dict(src_dict)
        page = d.pop("page")

        size = d.pop("size")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = CampaignResponse.from_dict(data_item_data)

            data.append(data_item)

        has_next = d.pop("has_next")

        paginated_response_campaign_response = cls(
            page=page,
            size=size,
            data=data,
            has_next=has_next,
        )

        paginated_response_campaign_response.additional_properties = d
        return paginated_response_campaign_response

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
