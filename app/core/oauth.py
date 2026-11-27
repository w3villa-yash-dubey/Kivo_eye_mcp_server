"""OAuth login for the face-detect MCP. One shared token, no per-user accounts."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlparse

from fastmcp.server.auth.auth import ClientRegistrationOptions, RevocationOptions
from fastmcp.server.auth.providers.in_memory import InMemoryOAuthProvider
from mcp.server.auth.handlers.metadata import MetadataHandler
from mcp.server.auth.provider import (
    AuthorizationCode,
    AuthorizationParams,
    AuthorizeError,
    construct_redirect_uri,
)
from mcp.server.auth.routes import cors_middleware
from mcp.shared.auth import OAuthClientInformationFull, OAuthMetadata
from pydantic import AnyHttpUrl
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse
from starlette.routing import Route

from app.core.config import (
    AUTH_CODE_TTL,
    FACE_DETECT_LOGIN_TOKEN,
    OAUTH_MOUNT,
    PENDING_TTL,
    PUBLIC_BASE_URL,
    SCOPE,
)
from app.core.logger import logger
from app.helpers.login_page import render_login_page


@dataclass
class _Pending:
    client_id: str
    redirect_uri: str
    redirect_uri_provided_explicitly: bool
    state: str | None
    scopes: list[str]
    code_challenge: str
    resource: str | None
    expires_at: float


class FaceOAuthProvider(InMemoryOAuthProvider):
    def __init__(self, *, public_base_url: str, login_token: str) -> None:
        issuer = f"{public_base_url.rstrip('/')}{OAUTH_MOUNT}"
        super().__init__(
            base_url=issuer,
            resource_base_url=public_base_url.rstrip("/"),
            client_registration_options=ClientRegistrationOptions(
                enabled=True,
                valid_scopes=[SCOPE],
                default_scopes=[SCOPE],
            ),
            revocation_options=RevocationOptions(enabled=True),
            required_scopes=[SCOPE],
        )
        self._login_token = login_token
        self._pending: dict[str, _Pending] = {}
        # Path the public URL is served under, e.g. "/face-detect-custom-gpt" (empty if none).
        self._public_path = urlparse(public_base_url).path.rstrip("/")
        logger.info("Face OAuth provider ready for issuer %s", issuer)

    def _form_path(self) -> str:
        return f"{self._public_path}{OAUTH_MOUNT}/login"

    def _cookie_path(self) -> str:
        return f"{self._public_path}{OAUTH_MOUNT}"

    def authorization_server_route(self) -> Route:
        """Metadata ChatGPT reads. Includes public-client auth (`none`) plus PKCE."""
        base = str(self.base_url).rstrip("/")
        metadata = OAuthMetadata(
            issuer=AnyHttpUrl(base),
            authorization_endpoint=AnyHttpUrl(f"{base}/authorize"),
            token_endpoint=AnyHttpUrl(f"{base}/token"),
            registration_endpoint=AnyHttpUrl(f"{base}/register"),
            scopes_supported=[SCOPE],
            response_types_supported=["code"],
            grant_types_supported=["authorization_code", "refresh_token"],
            token_endpoint_auth_methods_supported=[
                "none",
                "client_secret_post",
                "client_secret_basic",
            ],
            code_challenge_methods_supported=["S256"],
        )
        return Route(
            f"/.well-known/oauth-authorization-server{OAUTH_MOUNT}",
            endpoint=cors_middleware(MetadataHandler(metadata).handle, ["GET", "OPTIONS"]),
            methods=["GET", "OPTIONS"],
        )

    def get_routes(self, mcp_path: str | None = None) -> list[Route]:
        routes = super().get_routes(mcp_path)
        routes.append(Route("/login", endpoint=self._login_get, methods=["GET"]))
        routes.append(Route("/login", endpoint=self._login_post, methods=["POST"]))
        return routes

    async def authorize(
        self,
        client: OAuthClientInformationFull,
        params: AuthorizationParams,
    ) -> str:
        if not client.client_id or client.client_id not in self.clients:
            logger.warning("Authorize rejected for unregistered client")
            raise AuthorizeError(error="unauthorized_client", error_description="Client is not registered")
        txn_id = secrets.token_urlsafe(24)
        self._pending[txn_id] = _Pending(
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            state=params.state,
            scopes=list(params.scopes or self.required_scopes),
            code_challenge=params.code_challenge,
            resource=params.resource,
            expires_at=time.time() + PENDING_TTL,
        )
        logger.info("Authorization pending for client %s", client.client_id)
        return f"{self._form_path()}?txn_id={txn_id}"

    def _sign(self, txn_id: str) -> str:
        return hmac.new(self._login_token.encode(), txn_id.encode(), hashlib.sha256).hexdigest()

    def _pending_or_none(self, txn_id: str) -> _Pending | None:
        pending = self._pending.get(txn_id)
        if pending is None or pending.expires_at < time.time():
            self._pending.pop(txn_id, None)
            return None
        return pending

    async def _login_get(self, request: Request) -> HTMLResponse:
        txn_id = request.query_params.get("txn_id", "").strip()
        if self._pending_or_none(txn_id) is None:
            logger.warning("Login page requested with an invalid or expired session")
            return HTMLResponse("This login link is invalid or expired. Start again from ChatGPT.", status_code=400)
        response = HTMLResponse(render_login_page(txn_id, self._form_path()))
        response.set_cookie(
            "face_login_csrf",
            self._sign(txn_id),
            httponly=True,
            secure=request.url.scheme == "https",
            samesite="lax",
            max_age=PENDING_TTL,
            path=self._cookie_path(),
        )
        return response

    async def _login_post(self, request: Request) -> HTMLResponse | RedirectResponse:
        form = await request.form()
        txn_id = str(form.get("txn_id", "")).strip()
        submitted = str(form.get("access_token", "")).strip()
        cookie = request.cookies.get("face_login_csrf")
        expected = self._sign(txn_id)
        if not txn_id or not cookie or len(cookie) != len(expected) or not hmac.compare_digest(expected, cookie):
            logger.warning("Login rejected because the session cookie did not match")
            return HTMLResponse("Invalid login session.", status_code=400)

        pending = self._pending_or_none(txn_id)
        if pending is None:
            logger.warning("Login rejected because the authorization session expired")
            return HTMLResponse("This authorization session expired. Start again from ChatGPT.", status_code=400)

        token_ok = hmac.compare_digest(submitted.encode(), self._login_token.encode()) if len(submitted) == len(self._login_token) else False
        if not token_ok:
            logger.warning("Login rejected because the access token did not match")
            response = HTMLResponse(render_login_page(txn_id, self._form_path(), "Invalid access token."), status_code=401)
            return response

        code = secrets.token_urlsafe(32)
        self.auth_codes[code] = AuthorizationCode(
            code=code,
            client_id=pending.client_id,
            redirect_uri=AnyHttpUrl(pending.redirect_uri),
            redirect_uri_provided_explicitly=pending.redirect_uri_provided_explicitly,
            scopes=pending.scopes,
            expires_at=time.time() + AUTH_CODE_TTL,
            code_challenge=pending.code_challenge,
            resource=pending.resource,
            subject="face-detect",
        )
        self._pending.pop(txn_id, None)
        logger.info("Login succeeded for client %s", pending.client_id)
        response = RedirectResponse(
            construct_redirect_uri(pending.redirect_uri, code=code, state=pending.state),
            status_code=302,
        )
        response.delete_cookie("face_login_csrf", path=self._cookie_path())
        return response


auth = FaceOAuthProvider(
    public_base_url=PUBLIC_BASE_URL,
    login_token=FACE_DETECT_LOGIN_TOKEN,
)
