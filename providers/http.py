import asyncio

import httpx

from providers.errors import ProviderError


async def request_json(
    client: httpx.AsyncClient,
    provider: str,
    method: str,
    url: str,
    *,
    retry_timeout: bool = False,
    operation: str = "provider request",
    **kwargs,
) -> dict:
    # Retry only explicitly opted-in GETs. Paid flight POSTs are never retried.
    attempts = 2 if retry_timeout and method.upper() == "GET" else 1
    for attempt in range(attempts):
        try:
            response = await client.request(method, url, **kwargs)
            response.raise_for_status()
            break
        except httpx.TimeoutException as exc:
            # Pool exhaustion is local congestion, not a transient upstream failure.
            if isinstance(exc, (httpx.ConnectTimeout, httpx.ReadTimeout)) and attempt + 1 < attempts:
                await asyncio.sleep(0.25)
                continue
            message = f"The {operation} timed out."
            if attempt:
                message += " One retry also failed."
            raise ProviderError(provider, "timeout", message) from None
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            code = "rate_limited" if status == 429 else "http_error"
            raise ProviderError(provider, code, f"The provider returned HTTP {status}.") from None
        except httpx.RequestError:
            raise ProviderError(provider, "unavailable", "Could not reach the provider.") from None

    try:
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError
        return data
    except ValueError:
        raise ProviderError(provider, "invalid_response", "The provider returned invalid JSON data.") from None
