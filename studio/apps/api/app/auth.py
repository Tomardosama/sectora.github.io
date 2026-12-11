"""Dependencias de autenticación y autorización.

Cada pedido autenticado resuelve un AuthContext: usuario, organización activa y rol.
Toda consulta de datos debe filtrar por context.organization.id.

La sesión viaja en una cookie HttpOnly (el JavaScript de la página no puede leerla).
Los pedidos que cambian datos deben traer además X-CSRF-Token, que solo conoce la página propia.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated

import hmac

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import AuthSession, Membership, Organization, User
from .security import csrf_for, hash_token

ROLES = ("owner", "admin", "editor", "reviewer")
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
EDIT_ROLES = frozenset({"owner", "admin", "editor"})
REVIEW_ROLES = frozenset({"owner", "admin", "reviewer"})
MANAGE_ROLES = frozenset({"owner", "admin"})


@dataclass(frozen=True)
class AuthContext:
    user: User
    organization: Organization
    role: str
    session: AuthSession
    csrf_token: str

    @property
    def actor(self) -> str:
        return self.user.email[:80]


def _as_aware(value: datetime) -> datetime:
    # SQLite devuelve fechas sin zona horaria; se guardan siempre en UTC.
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _unauthorized(message: str = "Inicia sesión para continuar.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_auth_context(
    request: Request,
    db: Session = Depends(get_db),
    organization_header: Annotated[str | None, Header(alias="X-Organization-Id")] = None,
    csrf_header: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> AuthContext:
    token = request.cookies.get(settings.cookie_name, "")
    if not token:
        raise _unauthorized()
    csrf_token = csrf_for(token)
    if request.method not in SAFE_METHODS and (csrf_header is None or not hmac.compare_digest(csrf_header, csrf_token)):
        raise HTTPException(status_code=403, detail="Falta la verificación de seguridad (CSRF). Recarga la página.")

    session_row = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if session_row is None or session_row.revoked or _as_aware(session_row.expires_at) <= datetime.now(timezone.utc):
        raise _unauthorized("Tu sesión expiró. Vuelve a iniciar sesión.")

    user = db.get(User, session_row.user_id)
    if user is None or not user.is_active:
        raise _unauthorized()

    query = select(Membership).where(Membership.user_id == user.id).order_by(Membership.id)
    if organization_header:
        try:
            organization_id = int(organization_header)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="X-Organization-Id no es válido.") from exc
        query = query.where(Membership.organization_id == organization_id)
    membership = db.scalars(query).first()
    if membership is None:
        raise HTTPException(status_code=403, detail="No perteneces a esa organización.")

    organization = db.get(Organization, membership.organization_id)
    return AuthContext(
        user=user, organization=organization, role=membership.role, session=session_row, csrf_token=csrf_token
    )


def require_roles(allowed: frozenset[str], action: str):
    def dependency(context: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if context.role not in allowed:
            raise HTTPException(status_code=403, detail=f"Tu rol ({context.role}) no permite {action}.")
        return context

    return dependency


require_editor = require_roles(EDIT_ROLES, "crear ni editar borradores")
require_reviewer = require_roles(REVIEW_ROLES, "aprobar ni devolver campañas")
require_manager = require_roles(MANAGE_ROLES, "administrar el equipo")
