"""HTTP Basic Auth for the /admin/* dashboard (same approach as PriceIQ's).

Two checks on every admin request:
1. Username/password match ADMIN_USERNAME / ADMIN_PASSWORD (constant-time).
   An empty ADMIN_PASSWORD switches the dashboard off.
2. Same-origin. Browsers re-send cached Basic credentials automatically, and
   this app's CORS allows any origin with credentials, so without this check
   another website could call the admin API as the logged-in admin.
"""

import secrets
from urllib.parse import urlparse

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.settings import settings

security = HTTPBasic()


def _same_origin(request: Request) -> bool:
    origin = request.headers.get("origin")
    if not origin:
        # No Origin: a plain navigation or a same-origin GET. Fall back to
        # Fetch Metadata, which every current browser sends.
        site = request.headers.get("sec-fetch-site")
        return site in (None, "same-origin", "none")
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
    return urlparse(origin).netloc == host


def verify_admin(request: Request, credentials: HTTPBasicCredentials = Depends(security)) -> str:
    if not settings.ADMIN_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin dashboard is disabled (set ADMIN_PASSWORD)",
        )
    ok_user = secrets.compare_digest(credentials.username.encode(), settings.ADMIN_USERNAME.encode())
    ok_pass = secrets.compare_digest(credentials.password.encode(), settings.ADMIN_PASSWORD.encode())
    if not (ok_user and ok_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    if not _same_origin(request):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-site admin request refused")
    return credentials.username
