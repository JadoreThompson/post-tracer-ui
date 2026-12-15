from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.http_validation_error import HTTPValidationError
from ...models.paginated_response_post_response import PaginatedResponsePostResponse
from ...models.platform import Platform
from ...models.post_sort_field import PostSortField
from ...models.sort_order import SortOrder
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    campaign_id: None | Unset | UUID = UNSET,
    platform: None | Platform | Unset = UNSET,
    sort_by: PostSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_campaign_id: None | str | Unset
    if isinstance(campaign_id, Unset):
        json_campaign_id = UNSET
    elif isinstance(campaign_id, UUID):
        json_campaign_id = str(campaign_id)
    else:
        json_campaign_id = campaign_id
    params["campaign_id"] = json_campaign_id

    json_platform: None | str | Unset
    if isinstance(platform, Unset):
        json_platform = UNSET
    elif isinstance(platform, Platform):
        json_platform = platform.value
    else:
        json_platform = platform
    params["platform"] = json_platform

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
        "url": "/api/v1/posts/",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> HTTPValidationError | PaginatedResponsePostResponse | None:
    if response.status_code == 200:
        response_200 = PaginatedResponsePostResponse.from_dict(response.json())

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
) -> Response[HTTPValidationError | PaginatedResponsePostResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    campaign_id: None | Unset | UUID = UNSET,
    platform: None | Platform | Unset = UNSET,
    sort_by: PostSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> Response[HTTPValidationError | PaginatedResponsePostResponse]:
    """List Posts

    Args:
        campaign_id (None | Unset | UUID): Only return posts belonging to this campaign.
        platform (None | Platform | Unset): Only return posts published on this platform.
        sort_by (PostSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | PaginatedResponsePostResponse]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        platform=platform,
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
    campaign_id: None | Unset | UUID = UNSET,
    platform: None | Platform | Unset = UNSET,
    sort_by: PostSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> HTTPValidationError | PaginatedResponsePostResponse | None:
    """List Posts

    Args:
        campaign_id (None | Unset | UUID): Only return posts belonging to this campaign.
        platform (None | Platform | Unset): Only return posts published on this platform.
        sort_by (PostSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | PaginatedResponsePostResponse
    """

    return sync_detailed(
        client=client,
        campaign_id=campaign_id,
        platform=platform,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        size=size,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    campaign_id: None | Unset | UUID = UNSET,
    platform: None | Platform | Unset = UNSET,
    sort_by: PostSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> Response[HTTPValidationError | PaginatedResponsePostResponse]:
    """List Posts

    Args:
        campaign_id (None | Unset | UUID): Only return posts belonging to this campaign.
        platform (None | Platform | Unset): Only return posts published on this platform.
        sort_by (PostSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[HTTPValidationError | PaginatedResponsePostResponse]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        platform=platform,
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
    campaign_id: None | Unset | UUID = UNSET,
    platform: None | Platform | Unset = UNSET,
    sort_by: PostSortField | Unset = UNSET,
    sort_order: SortOrder | Unset = UNSET,
    page: int | Unset = 1,
    size: int | Unset = 50,
) -> HTTPValidationError | PaginatedResponsePostResponse | None:
    """List Posts

    Args:
        campaign_id (None | Unset | UUID): Only return posts belonging to this campaign.
        platform (None | Platform | Unset): Only return posts published on this platform.
        sort_by (PostSortField | Unset):
        sort_order (SortOrder | Unset):
        page (int | Unset):  Default: 1.
        size (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        HTTPValidationError | PaginatedResponsePostResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            campaign_id=campaign_id,
            platform=platform,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            size=size,
        )
    ).parsed
