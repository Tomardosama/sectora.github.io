"""Dependencias de autenticación y autorización.

Cada pedido autenticado resuelve un AuthContext: usuario, organización activa y rol.
Toda consulta de datos debe filtrar por context.organization.id.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import AuthSession, Membership, Organization, User
from .security import hash_token

ROLES = ("owner", "admin", "editor", "reviewer")
EDIT_ROLES = frozenset({"owner", "admin", "editor"})
REVIEW_ROLES = frozenset({"owner", "admin", "reviewer"})
MANAGE_ROLES = frozenset({"owner", "admin"})


@dataclass(frozen=True)
class AuthContext:
    user: User
    organization: Organization
    role: str
    session: AuthSession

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
    db: Session = Depends(get_db),
    authorization: Annotated[str | None, Header()] = None,
    organization_header: Annotated[str | None, Header(alias="X-Organization-Id")] = None,
) -> AuthContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise _unauthorized()
    token = authorization[7:].strip()
    if not token:
        raise _unauthorized()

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
    return AuthContext(user=user, organization=organization, role=membership.role, session=session_row)


def require_roles(allowed: frozenset[str], action: str):
    def dependency(context: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if context.role not in allowed:
            raise HTTPException(status_code=403, detail=f"Tu rol ({context.role}) no permite {action}.")
        return context

    return dependency


require_editor = require_roles(EDIT_ROLES, "crear ni editar borradores")
require_reviewer = require_roles(REVIEW_ROLES, "aprobar ni devolver campañas")
require_manager = require_roles(MANAGE_ROLES, "administrar el equipo")
