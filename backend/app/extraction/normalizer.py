"""Turns whatever the extractor returned into clean, consistent, DB-ready data."""
import re

import phonenumbers

EMAIL_OK = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

PHONE_LABELS = {
    "mobile": "mobile", "mob": "mobile", "cell": "mobile", "m": "mobile", "موبائل": "mobile",
    "office": "office", "tel": "office", "t": "office", "ph": "office", "phone": "office",
    "direct": "office", "work": "office", "uan": "office", "landline": "office", "فون": "office",
    "fax": "fax", "f": "fax",
    "whatsapp": "whatsapp", "wa": "whatsapp", "whats app": "whatsapp",
    "toll free": "toll-free", "toll-free": "toll-free", "tollfree": "toll-free",
}
EMAIL_LABELS = {"e": "work", "email": "work", "e-mail": "work", "mail": "work", "work": "work", "personal": "personal"}


def _clean(s) -> str | None:
    if s is None:
        return None
    s = re.sub(r"\s+", " ", str(s)).strip(" ,;|")
    return s or None


def _label(raw, table: dict[str, str]) -> str | None:
    raw = _clean(raw)
    if not raw:
        return None
    key = raw.lower().rstrip(":. ")
    return table.get(key, raw.lower() if len(raw) <= 30 else None)


def _phone(value: str, region: str) -> tuple[str, str | None, bool]:
    """Returns (display, normalized, is_valid_number)."""
    try:
        num = phonenumbers.parse(value, region)
        if phonenumbers.is_valid_number(num):
            return (
                phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
                phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164),
                True,
            )
    except phonenumbers.NumberParseException:
        pass
    digits = re.sub(r"\D", "", value)
    return value.strip(), (digits if len(digits) >= 7 else None), False


def _url(value: str) -> tuple[str, str]:
    v = value.strip().rstrip("/.,;")
    full = v if re.match(r"^https?://", v, re.I) else f"https://{v}"
    norm = re.sub(r"^https?://(www\.)?", "", full, flags=re.I).lower().rstrip("/")
    return full, norm


def _as_item(x) -> dict:
    if isinstance(x, str):
        return {"value": x, "label": None}
    return {"value": (x or {}).get("value", ""), "label": (x or {}).get("label")}


def normalize(raw: dict, region: str = "PK") -> dict:
    review: list[str] = []
    contacts: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(kind: str, label: str | None, value: str, normalized: str | None):
        key = (kind, normalized or value.lower())
        if key in seen:
            return
        seen.add(key)
        contacts.append({"kind": kind, "label": label, "value": value, "normalized": normalized})

    for item in map(_as_item, raw.get("emails") or []):
        v = _clean(item["value"])
        if v and EMAIL_OK.match(v):
            add("email", _label(item["label"], EMAIL_LABELS), v.lower(), v.lower())
        elif v:
            review.append(f"Email “{v}” looks invalid, so it was skipped.")

    for item in map(_as_item, raw.get("phones") or []):
        v = _clean(item["value"])
        if v and sum(c.isdigit() for c in v) >= 6:
            shown, norm, valid = _phone(v, region)
            if not valid:
                review.append(f"Phone {shown}: could not be verified, please check the digits.")
            add("phone", _label(item["label"], PHONE_LABELS), shown, norm)

    for item in map(_as_item, raw.get("websites") or []):
        v = _clean(item["value"])
        if v and "@" not in v and "." in v:
            full, norm = _url(v)
            add("website", None, full, norm)

    for item in map(_as_item, raw.get("social") or []):
        v = _clean(item["value"])
        if v:
            add("social", _label(item["label"], {}), v, v.lower().lstrip("@"))

    extra = {
        str(k).strip()[:60]: str(v).strip()[:500]
        for k, v in (raw.get("extra") or {}).items()
        if k and v and str(v).strip()
    }

    card = {
        "full_name": _clean(raw.get("full_name")),
        "job_title": _clean(raw.get("job_title")),
        "company": _clean(raw.get("company")),
        "department": _clean(raw.get("department")),
        "address": _clean(raw.get("address")),
        "extra": extra,
        "raw_text": (raw.get("raw_text") or "").strip() or None,
        "contacts": contacts,
    }
    for u in raw.get("uncertain_fields") or []:
        u = _clean(u)
        if u:
            review.append(f"Not fully readable: {u}")
    if not card["full_name"]:
        review.append("No person name was found on this card.")
    card["review"] = list(dict.fromkeys(review))[:8]
    card["confidence"] = _score(card)
    return card


def _score(card: dict) -> float:
    kinds = {c["kind"] for c in card["contacts"]}
    checks = [
        bool(card["full_name"]), bool(card["company"]), bool(card["job_title"]),
        "email" in kinds, "phone" in kinds, bool(card["address"]) or "website" in kinds,
    ]
    return round(sum(checks) / len(checks), 2)
