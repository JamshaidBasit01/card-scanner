from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from sqlalchemy.orm import Session

from .. import services
from ..config import get_settings
from ..database import get_db
from .. import dbviewer
from ..extraction import get_extractor, peek_extractor_name
from ..schemas import CardList, CardOut, CardUpdate, QueryIn, Stats

router = APIRouter(prefix="/api")

ALLOWED = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "image/bmp", "image/gif"}


@router.get("/health")
def health():
    return {"status": "ok", "extractor": peek_extractor_name(), "db_viewer": get_settings().enable_db_viewer}


@router.get("/stats", response_model=Stats)
def stats(db: Session = Depends(get_db)):
    return services.stats(db)


def _viewer_enabled():
    if not get_settings().enable_db_viewer:
        raise HTTPException(404, "Database viewer is disabled.")


@router.get("/db/overview", dependencies=[Depends(_viewer_enabled)])
def db_overview(db: Session = Depends(get_db)):
    return dbviewer.overview(db)


@router.post("/db/query", dependencies=[Depends(_viewer_enabled)])
def db_query(body: QueryIn, db: Session = Depends(get_db)):
    try:
        return dbviewer.run_readonly(db, body.sql)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/cards/scan", response_model=CardOut, status_code=201)
def scan_card(file: UploadFile = File(...), db: Session = Depends(get_db), extractor=Depends(get_extractor)):
    """Upload a card image -> read it -> save it to the database -> return the saved record."""
    if file.content_type not in ALLOWED:
        raise HTTPException(415, "Please upload a JPG, PNG or WebP image.")
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Image is larger than {get_settings().max_upload_mb} MB.")
    if not data:
        raise HTTPException(400, "The file is empty.")
    try:
        card, dup, similar = services.scan_and_store(db, data, extractor)
    except services.InvalidImage as exc:
        raise HTTPException(422, str(exc)) from exc
    out = CardOut.model_validate(card)
    out.is_duplicate, out.similar_card_ids = dup, similar
    return out


@router.get("/cards", response_model=CardList)
def list_cards(q: str | None = None, sort: str = Query("new", pattern="^(new|name)$"), limit: int = Query(24, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    rows, total = services.list_cards(db, q, limit, offset, sort)
    return CardList(items=[CardOut.model_validate(r) for r in rows], total=total)


@router.get("/cards/export.csv")
def export_csv(db: Session = Depends(get_db)):
    rows, _ = services.list_cards(db, None, 100000, 0)
    return Response(services.export_csv(rows), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="cards.csv"'})


def _get_or_404(db: Session, card_id: int):
    card = services.get_card(db, card_id)
    if not card:
        raise HTTPException(404, "Card not found.")
    return card


@router.get("/cards/{card_id}", response_model=CardOut)
def get_card(card_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, card_id)


@router.patch("/cards/{card_id}", response_model=CardOut)
def update_card(card_id: int, patch: CardUpdate, db: Session = Depends(get_db)):
    return services.update_card(db, _get_or_404(db, card_id), patch)


@router.delete("/cards/{card_id}", status_code=204)
def delete_card(card_id: int, db: Session = Depends(get_db)):
    services.delete_card(db, _get_or_404(db, card_id))
    return Response(status_code=204)


@router.get("/cards/{card_id}/vcard")
def vcard(card_id: int, db: Session = Depends(get_db)):
    card = _get_or_404(db, card_id)
    return Response(services.to_vcard(card), media_type="text/vcard", headers={"Content-Disposition": f'attachment; filename="card-{card.id}.vcf"'})
