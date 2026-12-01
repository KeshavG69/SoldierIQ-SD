"""
Admin dashboard — served at /admin/users (same approach as PriceIQ).

A standalone page (static/admin-users.html) plus a JSON API under
/admin/api/users, all behind HTTP Basic Auth (ADMIN_USERNAME / ADMIN_PASSWORD,
see app/admin_auth.py). Lists EVERY user in the Keycloak realm across all
organizations, and can create, edit, enable/disable, reset or change a
password, sign out, change org roles, and delete.

Everything goes through the backend's Keycloak service account (`_kc_admin`),
never the Keycloak master-admin credentials.

Passwords are always set with `temporary: false`: login is a password grant
with no Keycloak-hosted pages, so a "temporary" password (UPDATE_PASSWORD
required action) would make the user's login fail outright.

All routes are excluded from the OpenAPI schema.
"""

import asyncio
import secrets
import string
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field

from app.admin_auth import verify_admin
from orgs.dependencies import _resolve_role
from orgs.keycloak_orgs import get_orgs_client, KeycloakOrgsError
from routers.auth import provision_account
from app.logger import logger

_STATIC = Path(__file__).resolve().parent.parent / "static"
_ROLE_RANK = {"admin": 3, "system_owner": 2, "user": 1}

router = APIRouter(prefix="/admin", include_in_schema=False, dependencies=[Depends(verify_admin)])


# ------------------------------------------------------------------ models

class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    firstName: str = Field(..., min_length=1)
    lastName: str = Field(..., min_length=1)
    # Empty -> a strong password is generated and returned once.
    password: Optional[str] = None


class UpdateUserRequest(BaseModel):
    email: Optional[EmailStr] = None
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    enabled: Optional[bool] = None


class SetPasswordRequest(BaseModel):
    # Empty -> generate one and return it once ("reset").
    password: Optional[str] = None


class OrgRoleChange(BaseModel):
    role: str  # "admin" | "system_owner" | "user"


# ----------------------------------------------------------------- helpers

def _is_system_account(u: Dict) -> bool:
    """keycloak-orgs synthetic org admins and client service accounts aren't
    people — hide them and refuse to act on them."""
    username = (u.get("username") or "").lower()
    email = (u.get("email") or "").lower()
    return (
        username.startswith("org-admin-")
        or email.startswith("org-admin-")
        or username.startswith("service-account-")
        or bool(u.get("serviceAccountClientId"))
    )


def _generate_password(length: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in pw) and any(c.isupper() for c in pw)
                and any(c.isdigit() for c in pw) and any(c in "!@#$%^&*-_" for c in pw)):
            return pw


def _summary(u: Dict) -> Dict:
    return {
        "id": u.get("id"),
        "username": u.get("username") or "",
        "email": u.get("email") or "",
        "firstName": u.get("firstName") or "",
        "lastName": u.get("lastName") or "",
        "name": f"{u.get('firstName') or ''} {u.get('lastName') or ''}".strip() or (u.get("username") or "—"),
        "enabled": u.get("enabled", True),
        "status": "active" if u.get("enabled", True) else "disabled",
        "email_verified": u.get("emailVerified", False),
        "created_at": u.get("createdTimestamp"),  # epoch ms
    }


def _kc_error(action: str, e: KeycloakOrgsError) -> HTTPException:
    logger.error(f"[admin] {action} failed: {e}")
    if e.status_code == 404:
        return HTTPException(status_code=404, detail="User not found")
    if e.status_code == 409:
        return HTTPException(status_code=409, detail="A user with that username or email already exists")
    if e.status_code == 400:
        # Keycloak password-policy and validation errors come back as 400.
        return HTTPException(status_code=400, detail=f"Keycloak rejected the request: {e.message}")
    return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Could not {action}: {e.message}")


async def _get_person(user_id: str) -> Dict:
    """Fetch a user, 404 if missing, 400 if it's a system account."""
    try:
        u = (await get_orgs_client()._kc_admin("GET", f"/users/{user_id}")).json()
    except KeycloakOrgsError as e:
        raise _kc_error("load user", e)
    if _is_system_account(u):
        raise HTTPException(status_code=400, detail="That is a system account and can't be managed here")
    return u


async def _user_orgs(user_id: str) -> List[Dict]:
    """[{id, name, role}] for every org the user belongs to."""
    kc = get_orgs_client()
    try:
        orgs = await kc.list_user_orgs(user_id)
    except KeycloakOrgsError as e:
        logger.warning(f"[admin] list orgs for {user_id} failed: {e}")
        return []

    async def one(o: Dict) -> Dict:
        role = "user"
        try:
            role = _resolve_role([r.get("name") for r in await kc.get_user_org_roles(user_id, o.get("id"))])
        except KeycloakOrgsError:
            pass
        return {"id": o.get("id"), "name": o.get("displayName") or o.get("name") or "—", "role": role}

    return list(await asyncio.gather(*(one(o) for o in orgs)))


async def _sign_out(user_id: str) -> None:
    try:
        await get_orgs_client()._kc_admin("POST", f"/users/{user_id}/logout")
    except KeycloakOrgsError as e:
        logger.warning(f"[admin] logout {user_id} failed: {e}")


# ------------------------------------------------------------------- page

@router.get("/users")
def admin_dashboard():
    return FileResponse(_STATIC / "admin-users.html", headers={"Cache-Control": "no-store"})


# -------------------------------------------------------------------- API

@router.get("/api/users")
async def list_users():
    """Every real user in the realm, with their organizations and top role."""
    kc = get_orgs_client()
    raw: List[Dict] = []
    first = 0
    try:
        while True:
            batch = (await kc._kc_admin(
                "GET", "/users", params={"first": first, "max": 500, "briefRepresentation": "true"},
            )).json()
            raw.extend(batch)
            if len(batch) < 500:
                break
            first += 500
    except KeycloakOrgsError as e:
        raise _kc_error("list users", e)

    people = [u for u in raw if not _is_system_account(u)]
    sem = asyncio.Semaphore(10)

    async def enrich(u: Dict) -> Dict:
        async with sem:
            orgs = await _user_orgs(u["id"])
        row = _summary(u)
        row["organizations"] = orgs
        row["org_name"] = orgs[0]["name"] if orgs else "—"
        row["role"] = max((o["role"] for o in orgs), key=lambda r: _ROLE_RANK.get(r, 0), default="none")
        return row

    users = await asyncio.gather(*(enrich(u) for u in people))
    users.sort(key=lambda r: r.get("created_at") or 0, reverse=True)
    return {"users": users, "total": len(users)}


@router.post("/api/users", status_code=status.HTTP_201_CREATED)
async def create_user(payload: CreateUserRequest):
    """Create a user with their own personal organization (same as signup)."""
    kc = get_orgs_client()
    try:
        exists = await kc.find_user(username=payload.username) or await kc.find_user(email=payload.email)
    except KeycloakOrgsError as e:
        raise _kc_error("check existing users", e)
    if exists:
        raise HTTPException(status_code=409, detail="A user with that username or email already exists")

    generated = not payload.password
    password = payload.password or _generate_password()
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    try:
        user_id, org_id, org_name = await provision_account(
            username=payload.username, email=payload.email,
            first_name=payload.firstName, last_name=payload.lastName, password=password,
        )
    except KeycloakOrgsError as e:
        raise _kc_error("create user", e)
    logger.info(f"[admin] created user {payload.username} ({user_id})")
    # The generated password is shown to the admin once; never stored.
    return {"id": user_id, "organization_name": org_name, "password": password if generated else None}


@router.get("/api/users/{user_id}")
async def get_user(user_id: str):
    """One user with their organizations and number of active sessions."""
    u = await _get_person(user_id)
    sessions: Optional[int] = None
    try:
        sessions = len((await get_orgs_client()._kc_admin("GET", f"/users/{user_id}/sessions")).json())
    except KeycloakOrgsError:
        pass
    detail = _summary(u)
    detail.update({"organizations": await _user_orgs(user_id), "active_sessions": sessions})
    return detail


@router.patch("/api/users/{user_id}")
async def update_user(user_id: str, payload: UpdateUserRequest):
    """Edit name / email, or enable / disable the account."""
    u = await _get_person(user_id)
    changes = payload.model_dump(exclude_none=True)
    if not changes:
        return _summary(u)
    # Keycloak's PUT replaces the representation, so send the full user back.
    body = {k: u.get(k) for k in ("username", "email", "firstName", "lastName", "enabled", "emailVerified", "attributes") if k in u}
    body.update(changes)
    try:
        await get_orgs_client()._kc_admin("PUT", f"/users/{user_id}", json=body)
    except KeycloakOrgsError as e:
        raise _kc_error("update user", e)
    if payload.enabled is False:
        await _sign_out(user_id)  # a disabled user shouldn't keep a live session
    logger.info(f"[admin] updated {u.get('username')}: {sorted(changes)}")
    u.update(changes)
    return _summary(u)


@router.post("/api/users/{user_id}/password")
async def set_password(user_id: str, payload: SetPasswordRequest):
    """Set a new password (or generate one) and sign the user out everywhere."""
    u = await _get_person(user_id)
    generated = not payload.password
    password = payload.password or _generate_password()
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    try:
        await get_orgs_client()._kc_admin(
            "PUT", f"/users/{user_id}/reset-password",
            json={"type": "password", "value": password, "temporary": False},
        )
    except KeycloakOrgsError as e:
        raise _kc_error("set password", e)
    await _sign_out(user_id)
    logger.info(f"[admin] set a new password for {u.get('username')}")
    return {"message": "Password updated", "password": password if generated else None}


@router.post("/api/users/{user_id}/logout")
async def sign_out_everywhere(user_id: str):
    """End every session the user has."""
    await _get_person(user_id)
    try:
        await get_orgs_client()._kc_admin("POST", f"/users/{user_id}/logout")
    except KeycloakOrgsError as e:
        raise _kc_error("sign user out", e)
    return {"message": "Signed out of all sessions"}


@router.post("/api/users/{user_id}/orgs/{org_id}/role")
async def change_org_role(user_id: str, org_id: str, payload: OrgRoleChange):
    """Change the user's role in one of their organizations."""
    if payload.role not in ("admin", "system_owner", "user"):
        raise HTTPException(status_code=400, detail="role must be 'admin', 'system_owner', or 'user'")
    await _get_person(user_id)
    kc = get_orgs_client()
    try:
        if payload.role == "admin":
            await kc.make_admin(org_id, user_id)
        elif payload.role == "system_owner":
            await kc.make_system_owner(org_id, user_id)
        else:
            await kc.make_member(org_id, user_id)
    except KeycloakOrgsError as e:
        raise _kc_error("change role", e)
    return {"message": "Role updated", "role": payload.role}


@router.delete("/api/users/{user_id}/orgs/{org_id}")
async def remove_from_org(user_id: str, org_id: str):
    """Take the user out of one organization."""
    await _get_person(user_id)
    try:
        await get_orgs_client().remove_member(org_id, user_id)
    except KeycloakOrgsError as e:
        raise _kc_error("remove from organization", e)
    return {"message": "Removed from organization"}


@router.delete("/api/users/{user_id}")
async def delete_user(user_id: str):
    """Permanently delete the Keycloak user. Their organizations and documents
    are NOT deleted (other members may still use them)."""
    u = await _get_person(user_id)
    try:
        await get_orgs_client()._kc_admin("DELETE", f"/users/{user_id}")
    except KeycloakOrgsError as e:
        raise _kc_error("delete user", e)
    logger.info(f"[admin] deleted user {u.get('username')} ({user_id})")
    return {"message": "User deleted"}
