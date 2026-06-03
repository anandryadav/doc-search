from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_tenant(x_tenant_id: str | None = Header(default=None, alias="X-Tenant-Id")) -> str:
    if not x_tenant_id or not x_tenant_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-Id header is required",
        )
    return x_tenant_id.strip()


def authorize_tenant(
    tenant_id: str,
    x_api_key: str | None,
) -> str:
    tenant_keys = get_settings().tenant_api_keys
    if not tenant_keys:
        return tenant_id
    expected_key = tenant_keys.get(tenant_id)
    if not expected_key or x_api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid tenant credentials",
        )
    return tenant_id


def require_authorized_tenant(
    tenant_id: str | None = Header(default=None, alias="X-Tenant-Id"),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> str:
    if not tenant_id or not tenant_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-Id header is required",
        )
    return authorize_tenant(tenant_id.strip(), x_api_key)
