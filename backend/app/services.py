"""Business logic: image handling, scan pipeline, persistence, search, exports."""
import csv
import hashlib
import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from .config import get_settings
from .extraction.normalizer import normalize
from .models import Card, ContactPoint
from .schemas import CardUpdate

MAX_SIDE = 2000


class InvalidImage(ValueError):
    pass


def prepare_image(data: bytes) -> bytes:
    """Validate, fix phone-camera rotation, downscale, and re-encode as JPEG."""
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImage("File is not a valid image.") from exc
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()


def enhance_for_reading(jpeg: bytes) -> bytes:
    """Small photos are upscaled and given gentle contrast so tiny print is easier for the model to read."""
    img = Image.open(io.BytesIO(jpeg)).convert("RGB")
    if max(img.size) < 1500:
        scale = 1600 / max(img.size)
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=0.5)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=92)
    return out.getvalue()


def _save_image(jpeg: bytes) -> str:
    folder = Path(get_settings().upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    (folder / name).write_bytes(jpeg)
    return name


def _contact_rows(items: list[dict]) -> list[ContactPoint]:
    return [ContactPoint(kind=c["kind"], label=c.get("label"), value=c["value"], normalized=c.get("normalized")) for c in items]


def scan_and_store(db: Session, raw_bytes: bytes, extractor) -> tuple[Card, bool, list[int]]:
    """Returns (card, is_duplicate, similar_card_ids)."""
    jpeg = prepare_image(raw_bytes)
    digest = hashlib.sha256(jpeg).hexdigest()

    existing = db.scalar(select(Card).where(Card.image_hash == digest).options(selectinload(Card.contacts)))
    if existing:
        return existing, True, []

    raw = extractor.extract(enhance_for_reading(jpeg), "image/jpeg")  # may raise ExtractionError
    data = normalize(raw, get_settings().default_region)

    card = Card(
        full_name=data["full_name"], job_title=data["job_title"], company=data["company"],
        department=data["department"], address=data["address"], extra=data["extra"],
        raw_text=data["raw_text"], confidence=data["confidence"], review=data["review"], extractor=extractor.name,
        image_path=_save_image(jpeg), image_hash=digest,
        contacts=_contact_rows(data["contacts"]),
    )
    db.add(card)
    db.commit()  # <- the data is in the database from here on

    norms = [c["normalized"] for c in data["contacts"] if c["kind"] in ("email", "phone") and c["normalized"]]
    similar: list[int] = []
    if norms:
        similar = list(db.scalars(
            select(ContactPoint.card_id).where(ContactPoint.normalized.in_(norms), ContactPoint.card_id != card.id).distinct()
        ))
    return card, bool(similar), similar


def get_card(db: Session, card_id: int) -> Card | None:
    return db.scalar(select(Card).where(Card.id == card_id).options(selectinload(Card.contacts)))


def list_cards(db: Session, q: str | None, limit: int, offset: int, sort: str = "new") -> tuple[list[Card], int]:
    stmt = select(Card)
    if q:
        like = f"%{q.strip().lower()}%"
        by_contact = select(ContactPoint.card_id).where(
            or_(func.lower(ContactPoint.value).like(like), func.lower(ContactPoint.normalized).like(like))
        )
        stmt = stmt.where(or_(
            func.lower(Card.full_name).like(like), func.lower(Card.company).like(like),
            func.lower(Card.job_title).like(like), func.lower(Card.address).like(like),
            func.lower(Card.raw_text).like(like), Card.id.in_(by_contact),
        ))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    order = (func.lower(func.coalesce(Card.full_name, Card.company, "")), Card.id) if sort == "name" else (Card.created_at.desc(), Card.id.desc())
    rows = db.scalars(stmt.order_by(*order).limit(limit).offset(offset).options(selectinload(Card.contacts))).all()
    return list(rows), total


def update_card(db: Session, card: Card, patch: CardUpdate) -> Card:
    fields = patch.model_dump(exclude_unset=True)
    contacts = fields.pop("contacts", None)
    for k, v in fields.items():
        setattr(card, k, (v.strip() or None) if isinstance(v, str) else v)
    if contacts is not None:
        from .extraction.normalizer import normalize as _n
        clean = _n({
            "emails": [c for c in contacts if c["kind"] == "email"],
            "phones": [c for c in contacts if c["kind"] == "phone"],
            "websites": [c["value"] for c in contacts if c["kind"] == "website"],
            "social": [c for c in contacts if c["kind"] == "social"],
        }, get_settings().default_region)["contacts"]
        card.contacts.clear()
        card.contacts.extend(_contact_rows(clean))
    db.commit()
    return get_card(db, card.id)


def delete_card(db: Session, card: Card) -> None:
    path = Path(get_settings().upload_dir) / card.image_path
    db.delete(card)
    db.commit()
    path.unlink(missing_ok=True)


def to_vcard(card: Card) -> str:
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")

    name = card.full_name or ""
    parts = name.rsplit(" ", 1)
    family, given = (parts[1], parts[0]) if len(parts) == 2 else ("", name)
    lines = ["BEGIN:VCARD", "VERSION:3.0", f"N:{esc(family)};{esc(given)};;;", f"FN:{esc(name or card.company or 'Contact')}"]
    if card.company:
        lines.append(f"ORG:{esc(card.company)}")
    if card.job_title:
        lines.append(f"TITLE:{esc(card.job_title)}")
    for c in card.contacts:
        if c.kind == "email":
            lines.append(f"EMAIL;TYPE=INTERNET:{c.value}")
        elif c.kind == "phone":
            t = "FAX" if c.label == "fax" else "CELL" if c.label in ("mobile", "whatsapp") else "WORK"
            lines.append(f"TEL;TYPE={t}:{c.value}")
        elif c.kind == "website":
            lines.append(f"URL:{c.value}")
    if card.address:
        lines.append(f"ADR;TYPE=WORK:;;{esc(card.address)};;;;")
    lines.append("END:VCARD")
    return "\r\n".join(lines) + "\r\n"


def export_csv(cards: list[Card]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "name", "title", "company", "emails", "phones", "websites", "address", "scanned_at"])
    for c in cards:
        pick = lambda k: "; ".join(x.value for x in c.contacts if x.kind == k)  # noqa: E731
        w.writerow([c.id, c.full_name, c.job_title, c.company, pick("email"), pick("phone"), pick("website"), c.address, c.created_at.isoformat()])
    return buf.getvalue()


def stats(db: Session) -> dict:
    cards = db.scalar(select(func.count(Card.id))) or 0
    companies = db.scalar(select(func.count(func.distinct(func.lower(Card.company))))) or 0
    count_kind = lambda k: db.scalar(select(func.count(ContactPoint.id)).where(ContactPoint.kind == k)) or 0  # noqa: E731
    flagged = sum(1 for (r,) in db.execute(select(Card.review)) if r)
    return {"cards": cards, "companies": companies, "emails": count_kind("email"), "phones": count_kind("phone"), "needs_review": flagged}
