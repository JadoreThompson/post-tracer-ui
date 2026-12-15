from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_sort_field import CampaignSortField
from ...models.http_validation_error import HTTPValidationError
from ...models.paginated_response_campaign_response import PaginatedResponseCampaignResponse
from ...models.sort_order import SortOrder
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    name: None | str | Unset = UNSET,
    sort_by: CampaignSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_name: None | str | Unset
    if isinstance(name, Unset):
        json_name = UNSET
    else:
        json_name = name
    params["name"] = json_name

    json_sort_by: str | Unset = UNSET
    if not isinstance(sort_by, Unset):
        json_sort_by = sort_by.value

    params["sort_by"] = json_sort_by

    json_sort_order: str | Unset = UNSET
    if not isinstance(sort_order, Unset):
        json_sort_order = sort_order.value

    params["sort_order"] = json_sort_order

    params["page"] = page

    params["size"] = size

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/campaigns/",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> HTTPValidationError | PaginatedResponseCampaignResponse | None:
    if response.status_code == 200:
        response_200 = PaginatedResponseCampaignResponse.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = HTTPValidationError.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[HTTPValidationError | PaginatedResponseCampaignResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: None | str | Unset = UNSET,
    sort_by: CampaignSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> Response[HTTPValidationError | PaginatedResponseCampaignResponse]:
    """List Campaigns

    Args:
        name (None | str | Unset): Case-insensitive substring match on the campaign name.
        sort_by (CampaignSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | PaginatedResponseCampaignResponse]
    """

    kwargs = _get_kwargs(
        name=name,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    name: None | str | Unset = UNSET,
    sort_by: CampaignSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> HTTPValidationError | PaginatedResponseCampaignResponse | None:
    """List Campaigns

    Args:
        name (None | str | Unset): Case-insensitive substring match on the campaign name.
        sort_by (CampaignSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | PaginatedResponseCampaignResponse
    """

    return sync_detailed(
        client=client,
        name=name,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    name: None | str | Unset = UNSET,
    sort_by: CampaignSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> Response[HTTPValidationError | PaginatedResponseCampaignResponse]:
    """List Campaigns

    Args:
        name (None | str | Unset): Case-insensitive substring match on the campaign name.
        sort_by (CampaignSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | PaginatedResponseCampaignResponse]
    """

    kwargs = _get_kwargs(
        name=name,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    name: None | str | Unset = UNSET,
    sort_by: CampaignSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> HTTPValidationError | PaginatedResponseCampaignResponse | None:
    """List Campaigns

    Args:
        name (None | str | Unset): Case-insensitive substring match on the campaign name.
        sort_by (CampaignSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | PaginatedResponseCampaignResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            name=name,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            size=size,
        )
    ).parsed
