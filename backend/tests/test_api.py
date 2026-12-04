from datetime import timedelta

import httpx

from app import speech
from app.models import Document
from app.repository import cleanup_expired, utc_now
from helpers import make_pdf, make_pptx, text_shape


def upload(client, path, name=None, **data):
    with path.open("rb") as file:
        return client.post("/documents", files={"file": (name or path.name, file)}, data=data)


def sample_pdf(tmp_path):
    return make_pdf(
        tmp_path / "notes.pdf",
        [[("Chapter One", 18, True, 72, 100), ("Some useful text.", 11, False, 72, 140)]],
    )


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_read_and_delete(client, tmp_path, settings):
    response = upload(client, sample_pdf(tmp_path))
    assert response.status_code == 201
    document = response.json()

    assert document["title"] == "notes"
    assert document["file_type"] == "pdf"
    assert document["status"] == "ready"
    assert len(document["fingerprint"]) == 64
    assert document["created_at"].endswith("Z") and document["expires_at"].endswith("Z")
    section = document["sections"][0]
    assert section == {
        "id": 1,
        "title": "Chapter One",
        "level": 1,
        "location": 1,
        "blocks": [{"id": 1, "kind": "paragraph", "text": "Some useful text.", "location": 1}],
        "children": [],
    }
    stored = list(settings.upload_dir.glob("*.pdf"))
    assert len(stored) == 1 and "notes" not in stored[0].name

    assert client.get(f"/documents/{document['id']}").json() == document

    assert client.delete(f"/documents/{document['id']}").status_code == 204
    assert client.delete(f"/documents/{document['id']}").status_code == 204
    missing = client.get(f"/documents/{document['id']}")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "This document is no longer available. Please upload it again."}
    assert not list(settings.upload_dir.glob("*.pdf"))


def test_upload_pptx_with_notes(client, tmp_path):
    path = make_pptx(tmp_path / "deck.pptx", [[text_shape("Hello", "title"), text_shape("Body")]], notes={1: "Note"})
    document = upload(client, path, notes="true").json()
    texts = [block["text"] for block in document["sections"][0]["blocks"]]
    assert texts == ["Body", "Speaker notes for slide 1.", "Note"]


def test_upload_rejects_bad_files(client, tmp_path):
    text_file = tmp_path / "fake.pdf"
    text_file.write_text("not a pdf")
    assert upload(client, text_file).json() == {"detail": "Please choose a PDF or PPTX file."}

    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"")
    response = upload(client, empty)
    assert response.status_code == 400
    assert response.json() == {"detail": "This file is empty."}

    secret = make_pdf(tmp_path / "secret.pdf", [[("Secret", 11, False, 72, 100)]], password="pw")
    assert upload(client, secret).json() == {"detail": "This PDF is password protected."}

    long = make_pdf(tmp_path / "long.pdf", [[("Text", 11, False, 72, 100)]] * 6)
    response = upload(client, long)
    assert response.status_code == 400
    assert response.json() == {"detail": "This document has too many pages. The limit is 5."}

    bad_language = upload(client, sample_pdf(tmp_path), language="fr")
    assert bad_language.status_code == 400


def test_upload_rejects_large_files(client, tmp_path, settings):
    big = tmp_path / "big.pdf"
    big.write_bytes(b"%PDF-1.7\n" + b"0" * (2 * 1024 * 1024))
    response = upload(client, big)
    assert response.status_code == 413
    assert response.json() == {"detail": "The file must be 1 MB or smaller."}
    assert not any(settings.upload_dir.iterdir())


def test_validation_errors_are_strings(client):
    response = client.post("/documents", data={"language": "en"})
    assert response.status_code == 422
    assert response.json() == {"detail": "The request was not valid."}


def test_expired_documents_are_hidden_and_cleaned(client, tmp_path, settings):
    document = upload(client, sample_pdf(tmp_path)).json()
    factory = client.app.state.session_factory
    with factory() as db:
        db.get(Document, document["id"]).expires_at = utc_now() - timedelta(minutes=1)
        db.commit()

    assert client.get(f"/documents/{document['id']}").status_code == 404
    removed = cleanup_expired(factory, settings.upload_dir, settings.speech_cache_dir, settings.retention_hours)
    assert removed == 1
    assert not list(settings.upload_dir.glob("*.pdf"))


def test_speech_without_azure_is_unavailable(client):
    response = client.post("/speech/synthesize", json={"text": "Hello", "lang": "en-US"})
    assert response.status_code == 503
    assert response.json() == {"detail": "Cloud voice is not available."}


def test_speech_validation(client):
    too_long = client.post("/speech/synthesize", json={"text": "a" * 1001, "lang": "en-US"})
    assert too_long.status_code == 400
    bad_voice = client.post("/speech/synthesize", json={"text": "Hi", "lang": "en-US", "voice": "<x>"})
    assert bad_voice.status_code == 400
    bad_lang = client.post("/speech/synthesize", json={"text": "Hi", "lang": "fr-FR"})
    assert bad_lang.status_code == 422


def test_speech_calls_azure_and_caches(tmp_path, monkeypatch):
    calls = []

    def fake_post(url, headers, content, timeout):
        calls.append((url, content))
        return httpx.Response(200, content=b"mp3-bytes")

    monkeypatch.setattr(speech.httpx, "post", fake_post)
    options = {"key": "k", "region": "eastus", "cache_dir": tmp_path}
    first = speech.synthesize("A & B", "ur-PK", None, **options)
    second = speech.synthesize("A & B", "ur-PK", None, **options)

    assert first == second == b"mp3-bytes"
    assert len(calls) == 1
    assert calls[0][0] == "https://eastus.tts.speech.microsoft.com/cognitiveservices/v1"
    assert b"ur-PK-UzmaNeural" in calls[0][1] and b"A &amp; B" in calls[0][1]


def test_cors_allows_frontend(client):
    response = client.options(
        "/documents",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
