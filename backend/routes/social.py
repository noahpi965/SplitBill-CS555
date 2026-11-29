"""Social login (US13) — "Sign in with Google".

The browser obtains a Google ID token with Google Identity Services and sends it
here. We ask Google's `tokeninfo` endpoint to validate it (no client secret, no
extra dependencies), check it was issued for *our* client ID, and then sign the
user in — creating or linking an account by verified email.

Configure with the GOOGLE_CLIENT_ID environment variable.
"""
import json
import logging
import os
import secrets
import ssl
import urllib.error
import urllib.parse
import urllib.request

from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from extensions import db
from models import SocialAccount, User

log = logging.getLogger(__name__)
social_bp = Blueprint("social", __name__)

TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


class SocialAuthError(Exception):
    """The provider rejected the credential."""


def _ssl_context():
    """Use certifi's CA bundle: python.org builds on macOS ship without root certificates."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def google_client_id():
    return os.environ.get("GOOGLE_CLIENT_ID", "").strip()


def verify_google_token(credential):
    """Return {sub, email, name} for a valid Google ID token, else raise SocialAuthError."""
    client_id = google_client_id()
    if not client_id:
        raise SocialAuthError("Google login is not configured on this server.")
    url = TOKENINFO_URL + "?" + urllib.parse.urlencode({"id_token": credential})
    try:
        with urllib.request.urlopen(url, timeout=10, context=_ssl_context()) as resp:  # noqa: S310 (fixed https URL)
            info = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        raise SocialAuthError("Google rejected this sign-in. Please try again.") from exc
    except (OSError, ValueError) as exc:
        log.exception("Google tokeninfo request failed")
        raise SocialAuthError("Could not reach Google to verify the sign-in.") from exc

    if info.get("aud") != client_id:
        raise SocialAuthError("This Google sign-in was issued for a different app.")
    if info.get("iss") not in GOOGLE_ISSUERS:
        raise SocialAuthError("Unexpected token issuer.")
    if str(info.get("email_verified")).lower() != "true" or not info.get("email"):
        raise SocialAuthError("Your Google email address is not verified.")
    return {
        "sub": info["sub"],
        "email": info["email"].strip().lower(),
        "name": (info.get("name") or info["email"].split("@")[0]).strip(),
    }


# Provider name -> verifier. Add GitHub / Facebook etc. here.
PROVIDERS = {"google": lambda credential: verify_google_token(credential)}


@social_bp.route("/auth/providers", methods=["GET"])
def providers():
    """Which social logins are enabled, so the frontend only needs server-side config."""
    client_id = google_client_id()
    return jsonify({"google": {"enabled": bool(client_id), "client_id": client_id or None}}), 200


# ── US13: Social Media Third-Party Login ─────────────────────────────────────
@social_bp.route("/auth/social/<provider>", methods=["POST"])
def social_login(provider):
    """Body JSON: { credential }  — the provider's ID token."""
    verifier = PROVIDERS.get(provider)
    if verifier is None:
        return jsonify({"error": f"Unsupported login provider: {provider}."}), 404

    data = request.get_json(silent=True) or {}
    credential = data.get("credential")
    if not isinstance(credential, str) or not credential.strip():
        return jsonify({"error": "credential is required."}), 400

    try:
        profile = verifier(credential.strip())
    except SocialAuthError as exc:
        return jsonify({"error": str(exc)}), 401

    created = False
    account = SocialAccount.query.filter_by(provider=provider, provider_id=profile["sub"]).first()
    if account:
        user = db.session.get(User, account.user_id)
    else:
        user = User.query.filter_by(email=profile["email"]).first()  # verified email -> link
        if not user:
            user = User(
                email=profile["email"],
                # Random, never-shown password: social users can still use "Forgot password".
                password_hash=generate_password_hash(secrets.token_urlsafe(32)),
                name=(profile["name"] or "User")[:80],
            )
            db.session.add(user)
            db.session.flush()
            created = True
        db.session.add(SocialAccount(user_id=user.id, provider=provider, provider_id=profile["sub"]))

    user.token = secrets.token_urlsafe(32)
    db.session.commit()
    return jsonify({
        "message": "Account created" if created else "Logged in",
        "user": user.to_dict(),
        "token": user.token,
        "created": created,
    }), 201 if created else 200
