import json
import logging
import math
import re
from datetime import date
from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, Field, StringConstraints

ClientEventValue = Union[
    Annotated[str, StringConstraints(max_length=128)],
    int,
    float,
    bool,
]

SAFE_PAGES = {
    "index.html",
    "busqueda.html",
    "compra.html",
    "destinos.html",
    "detalles.html",
    "login.html",
    "register.html",
}
SAFE_TARGETS = {
    "index.html",
    "airports.json",
    "header.html",
    "footer.html",
    "busqueda.html",
    "compra.html",
    "destinos.html",
    "detalles.html",
    "login.html",
    "register.html",
    "brand",
    "profile-btn",
    "loginLink",
    "logoutBtn",
    "addDestBtn",
    "searchBtn",
    "open_login_modal",
    "close_login_modal",
    "open_route_details",
    "registerBtn",
    "registerForm",
    "loginBtn",
    "loginForm",
    "compareBtn",
    "clearCompare",
    "closeModalBtn",
    "closeModal",
    "origin",
    "destinationsBox",
    "dateOut",
    "dateBack",
    "budget",
    "flexibleText",
    "modal",
    "auth-form",
    "pay-form",
    "auth-btn",
    "search-btn",
    "btn-primary",
    "btn-secondary",
    "btn-ghost",
    "btn-pay",
    "js-open",
    "btn",
    "icon-btn",
    "remove-btn",
    "summary",
    "results-card",
    "javascript_error",
    "unhandled_rejection",
    "register_password_too_short",
    "register_password_mismatch",
    "register_email_exists",
    "register_request_failed",
    "login_credentials_rejected",
    "login_request_failed",
    "register_request",
    "login_request",
    "session_check",
    "load_header",
    "load_footer",
    "load_airports",
    "route_search",
    "form",
}
SAFE_FIELDS = {
    "origin",
    "dest-input",
    "days-input",
    "dateOut",
    "dateBack",
    "dateMode",
    "budget",
    "flexibleText",
    "usuario",
    "contrasena",
    "regEmail",
    "regPass",
    "regPass2",
    "input",
    "select",
    "textarea",
    "compare-check",
}


class ClientEvent(BaseModel):
    event_type: Literal[
        "page_view",
        "click",
        "data_load",
        "field_change",
        "form_submit",
        "validation_error",
        "client_error",
    ]
    page: str = Field(max_length=64)
    target: Optional[str] = Field(default=None, max_length=80)
    field: Optional[str] = Field(default=None, max_length=64)
    value: Optional[ClientEventValue] = None


def _safe_identifier(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return re.sub(r"[^A-Za-z0-9_.-]", "_", value)[:80]


def _safe_field_value(field: str, value: Union[str, int, float, bool]) -> Optional[str]:
    if field in {"origin", "dest-input"}:
        raw = str(value).strip().upper()
        match = re.search(r"\(([A-Z]{3})\)", raw)
        code = match.group(1) if match else raw
        return code if re.fullmatch(r"[A-Z]{3}", code) else None

    if field in {"dateOut", "dateBack"}:
        try:
            return date.fromisoformat(str(value)).isoformat()
        except ValueError:
            return None

    if field == "dateMode":
        return str(value) if value in {"concrete", "flexible"} else None

    if field in {"days-input", "budget"}:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number) or number < 0 or number > 10_000_000:
            return None
        if field == "days-input" and (number < 1 or number > 365):
            return None
        return str(int(number)) if number.is_integer() else str(number)

    if field == "flexibleText":
        try:
            length = int(value)
        except (TypeError, ValueError):
            return None
        return "relleno" if 0 < length <= 500 else "vacio"

    if field == "compare-check" and isinstance(value, bool):
        return "seleccionado" if value else "deseleccionado"

    return None


def log_client_event(logger: logging.Logger, event: ClientEvent) -> None:
    page = event.page if event.page in SAFE_PAGES else "unknown_page"
    details = {
        "event": event.event_type,
        "page": page,
    }

    target = _safe_identifier(event.target)
    if target:
        details["target"] = target if target in SAFE_TARGETS else "other_control"

    field = _safe_identifier(event.field)
    if field:
        field = field if field in SAFE_FIELDS else "other_field"
        details["field"] = field
        if event.value is not None:
            safe_value = _safe_field_value(field, event.value)
            details["value"] = safe_value if safe_value is not None else "[redacted]"

    logger.info("Evento frontend | %s", json.dumps(details, ensure_ascii=True, sort_keys=True))
