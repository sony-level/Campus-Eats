import logging
import os

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse

from ..core.config import settings

logger = logging.getLogger("gateway.proxy")

router = APIRouter()

# Build a persistent async client (reused across requests)
_client: httpx.AsyncClient | None = None

# Cache for Cloud Run identity tokens (audience -> token)
_id_token_cache: dict[str, str] = {}


async def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)
    return _client


async def _get_cloud_run_id_token(audience: str) -> str | None:
    """Fetch an identity token from the GCE metadata server (Cloud Run only)."""
    if not os.getenv("K_SERVICE"):
        return None
    try:
        client = await get_client()
        resp = await client.get(
            "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity",
            params={"audience": audience},
            headers={"Metadata-Flavor": "Google"},
            timeout=2.0,
        )
        if resp.status_code == 200:
            return resp.text
    except Exception as e:
        logger.warning(f"Failed to fetch identity token for {audience}: {e}")
    return None


def _find_upstream(path: str) -> tuple[str, str] | None:
    """Match request path to an upstream service. Returns (base_url, prefix)."""
    for svc in settings.service_routes:
        if path == svc.prefix or path.startswith(svc.prefix + "/"):
            return svc.base_url, svc.prefix
    return None


async def _proxy(request: Request, method: str) -> StreamingResponse | JSONResponse:
    path = request.url.path
    match = _find_upstream(path)
    if match is None:
        return JSONResponse(status_code=404, content={"detail": "Service not found"})

    base_url, prefix = match
    # Build upstream URL: keep the full path (downstream services mount on same prefix)
    upstream_url = f"{base_url}{path}"
    if request.url.query:
        upstream_url += f"?{request.url.query}"

    # Forward headers (strip hop-by-hop)
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("Host", None)

    # Inject verified user info if available
    if hasattr(request.state, "user_id") and request.state.user_id:
        headers["X-User-Id"] = str(request.state.user_id)
        headers["X-User-Role"] = str(getattr(request.state, "user_role", "authenticated"))

    # Cloud Run service-to-service authentication
    id_token = await _get_cloud_run_id_token(base_url)
    if id_token:
        headers["Authorization"] = f"Bearer {id_token}"

    # Forward client IP
    client_ip = request.headers.get("X-Forwarded-For") or (request.client.host if request.client else "")
    headers["X-Forwarded-For"] = client_ip
    headers["X-Real-IP"] = client_ip

    body = await request.body()

    try:
        client = await get_client()
        upstream_resp = await client.request(
            method=method,
            url=upstream_url,
            headers=headers,
            content=body if body else None,
        )
    except httpx.RequestError as e:
        logger.error(f"Upstream {method} {upstream_url} failed: {e}")
        return JSONResponse(
            status_code=502,
            content={"detail": f"Upstream service unavailable: {match[0]}"},
        )

    # Forward upstream response headers (filter out transfer-encoding for streaming)
    resp_headers = dict(upstream_resp.headers)
    resp_headers.pop("transfer-encoding", None)
    resp_headers.pop("content-encoding", None)

    return StreamingResponse(
        content=iter([upstream_resp.content]),
        status_code=upstream_resp.status_code,
        headers=resp_headers,
    )


@router.api_route(
    "/v1/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)
async def proxy_all(request: Request, path: str):
    """Catch-all proxy: forwards /v1/* to the matching downstream service."""
    return await _proxy(request, request.method)
