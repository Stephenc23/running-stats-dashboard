"""Send email through Brevo's web API. Render's free plan blocks the usual SMTP ports."""
import json
import logging
from http.client import HTTPException as HTTPProtocolError
from urllib.request import Request, urlopen

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


def is_set_up() -> bool:
    return bool(settings.brevo_api_key and settings.email_from)


def send_password_reset(to: str, token: str) -> None:
    # After the #, so the token never reaches a server log.
    link = f"{settings.frontend_url.rstrip('/')}/reset-password#{token}"
    text = (
        "Someone asked to reset the password for your Running Stats account.\n\n"
        f"Choose a new password here. The link works once, for one hour:\n{link}\n\n"
        "If this wasn't you, ignore this email. Your password stays the same."
    )
    body = {
        "sender": {"email": settings.email_from, "name": "Running Stats"},
        "to": [{"email": to}],
        "subject": "Reset your Running Stats password",
        "textContent": text,
        "htmlContent": text.replace(link, f'<a href="{link}">Choose a new password</a>').replace("\n", "<br>"),
    }
    request = Request(
        settings.brevo_api_url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    request.add_unredirected_header("api-key", settings.brevo_api_key)
    try:
        with urlopen(request, timeout=15):
            pass
    except (OSError, HTTPProtocolError) as e:  # HTTPError is an OSError
        logger.error("Password reset email was not sent: %s", e)
