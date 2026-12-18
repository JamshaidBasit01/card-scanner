import base64
import io
import json
import os
from types import SimpleNamespace

os.environ["DATABASE_URL"] = "sqlite:///./data/test.db"
os.environ["UPLOAD_DIR"] = "./data/test_uploads"

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.database import Base, engine
from backend.app.extraction import ExtractorNotConfigured, get_extractor
from backend.app.extraction.base import LLMExtractor
from backend.app.extraction.claude_extractor import ClaudeExtractor
from backend.app.extraction.gemini_extractor import GeminiExtractor
from backend.app.extraction.normalizer import normalize
from backend.app.extraction.openai_extractor import OpenAIExtractor
from backend.app.main import app

RAW = {
    "full_name": "Ayesha Khan", "job_title": "Head of Product", "company": "Nova Labs Pvt Ltd",
    "emails": [{"value": "Ayesha@NovaLabs.pk", "label": "E"}],
    "phones": [{"value": "0300-1234567", "label": "Cell"}, {"value": "051 2345678", "label": "Tel"}, {"value": "+92 51 2345679", "label": "Fax"}],
    "websites": ["www.novalabs.pk"], "social": [{"value": "@ayesha", "label": "Twitter"}],
    "address": "Office 4, Blue Area, Islamabad", "extra": {"NTN": "1234567-8"}, "raw_text": "x", "uncertain_fields": [],
}


class FakeExtractor:
    name = "fake:test"

    def extract(self, image_bytes, media_type="image/jpeg"):
        return dict(RAW)


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_extractor] = lambda: FakeExtractor()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def png(color=(200, 30, 30), size=(300, 180)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def scan(client, color=(200, 30, 30)):
    return client.post("/api/cards/scan", files={"file": ("c.png", png(color), "image/png")})


# ---------- API / DB ----------
def test_scan_stores_and_show(client):
    r = scan(client)
    assert r.status_code == 201
    card = r.json()
    assert card["full_name"] == "Ayesha Khan" and card["extra"] == {"NTN": "1234567-8"} and card["extractor"] == "fake:test"
    kinds = {(c["kind"], c["label"]) for c in card["contacts"]}
    assert ("phone", "mobile") in kinds and ("phone", "fax") in kinds and ("email", "work") in kinds
    got = client.get(f"/api/cards/{card['id']}").json()
    assert got["company"] == "Nova Labs Pvt Ltd" and len(got["contacts"]) == 6
    assert client.get(got["image_url"]).status_code == 200


def test_duplicate_image_and_similar_contact(client):
    a = scan(client).json()
    again = scan(client).json()
    assert again["id"] == a["id"] and again["is_duplicate"]
    other = scan(client, (0, 0, 255)).json()
    assert other["id"] != a["id"] and a["id"] in other["similar_card_ids"]


def test_list_search_sort_update_delete_export(client):
    c = scan(client).json()
    assert client.get("/api/cards", params={"q": "novalabs"}).json()["total"] == 1
    assert client.get("/api/cards", params={"q": "zzz"}).json()["total"] == 0
    assert client.get("/api/cards", params={"sort": "name"}).status_code == 200
    assert client.get("/api/cards", params={"sort": "bogus"}).status_code == 422
    up = client.patch(f"/api/cards/{c['id']}", json={"job_title": "CEO", "contacts": [{"kind": "email", "value": "new@x.com"}]}).json()
    assert up["job_title"] == "CEO" and len(up["contacts"]) == 1
    assert "BEGIN:VCARD" in client.get(f"/api/cards/{c['id']}/vcard").text
    assert "Ayesha" in client.get("/api/cards/export.csv").text
    assert client.delete(f"/api/cards/{c['id']}").status_code == 204
    assert client.get(f"/api/cards/{c['id']}").status_code == 404


def test_rejects_bad_files(client):
    assert client.post("/api/cards/scan", files={"file": ("a.txt", b"hi", "text/plain")}).status_code == 415
    assert client.post("/api/cards/scan", files={"file": ("a.png", b"notimage", "image/png")}).status_code == 422
    assert client.post("/api/cards/scan", files={"file": ("a.png", b"", "image/png")}).status_code == 400


def test_stats_and_health(client):
    scan(client)
    s = client.get("/api/stats").json()
    assert s["cards"] == 1 and s["emails"] == 1 and s["phones"] == 3 and s["companies"] == 1
    assert client.get("/api/health").json()["status"] == "ok"


def test_db_viewer(client):
    scan(client)
    o = client.get("/api/db/overview").json()
    names = {t["name"]: t for t in o["tables"]}
    assert names["cards"]["count"] == 1 and names["contact_points"]["count"] == 6 and o["engine"] == "sqlite"
    q = client.post("/api/db/query", json={"sql": "SELECT full_name, company FROM cards"}).json()
    assert q["rows"] == [["Ayesha Khan", "Nova Labs Pvt Ltd"]]
    for bad in ["DELETE FROM cards", "SELECT 1; DROP TABLE cards", "UPDATE cards SET full_name='x'", "PRAGMA table_info(cards)"]:
        assert client.post("/api/db/query", json={"sql": bad}).status_code == 400
    assert client.post("/api/db/query", json={"sql": "SELECT * FROM nope"}).status_code == 400
    assert client.get("/api/stats").json()["cards"] == 1  # nothing was damaged


def test_missing_ai_key_gives_clear_503(client, monkeypatch):
    def boom():
        raise ExtractorNotConfigured("No AI key is set.")
    app.dependency_overrides[get_extractor] = boom
    r = scan(client)
    assert r.status_code == 503 and "No AI key" in r.json()["detail"]


# ---------- normalizer / accuracy guards ----------
def test_review_flags():
    d = normalize({**RAW, "emails": [{"value": "bad@@mail"}], "phones": [{"value": "123-456-78"}], "uncertain_fields": ["phone: 0300-12?4567"], "full_name": None})
    text = " ".join(d["review"])
    assert "looks invalid" in text and "could not be verified" in text and "Not fully readable" in text and "No person name" in text
    assert d["confidence"] < 1


def test_normalize_dedup_and_labels():
    d = normalize({"phones": [{"value": "0300 1234567", "label": "Mob"}, {"value": "+92 300 1234567", "label": "Cell"}], "emails": [], "websites": ["novalabs.pk/", "https://www.novalabs.pk"], "social": [], "extra": {}, "raw_text": ""})
    assert len([c for c in d["contacts"] if c["kind"] == "phone"]) == 1
    assert len([c for c in d["contacts"] if c["kind"] == "website"]) == 1


# ---------- providers (HTTP / SDK mocked, no network) ----------
def test_openai_and_gemini_parsing():
    def handler(req: httpx.Request):
        body = json.loads(req.content)
        if "openai" in str(req.url):
            assert body["response_format"] == {"type": "json_object"} and req.headers["authorization"] == "Bearer k"
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(RAW)}}]})
        assert req.headers["x-goog-api-key"] == "k" and body["contents"][0]["parts"][1]["inline_data"]["mime_type"] == "image/jpeg"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(RAW)}]}}]})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    img = png()
    assert OpenAIExtractor("k", "gpt-4o", True, http).extract(img)["full_name"] == "Ayesha Khan"
    assert GeminiExtractor("k", "gemini-x", True, http).extract(img)["company"] == "Nova Labs Pvt Ltd"
    bad = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(Exception):
        OpenAIExtractor("k", "m", False, bad).extract(img)


def test_claude_tool_use_and_verify_pass():
    calls = []

    def create(**kw):
        calls.append(kw)
        data = dict(RAW, phones=[{"value": "0300-0000000"}]) if len(calls) == 1 else RAW   # 2nd pass corrects the digits
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", name="save_business_card", input=data)])

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    out = ClaudeExtractor("k", "claude-test", True, client).extract(png())
    assert len(calls) == 2 and out["phones"][0]["value"] == "0300-1234567"
    assert calls[0]["tool_choice"]["name"] == "save_business_card"
    assert "DRAFT" in calls[1]["messages"][0]["content"][1]["text"]
    calls.clear()
    ClaudeExtractor("k", "claude-test", False, client).extract(png())
    assert len(calls) == 1
