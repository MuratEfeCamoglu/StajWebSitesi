"""Adım 3: YZ ön denetimi (sahte sağlayıcı; ağ/API çağrısı yok)."""

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
from sqlmodel import Session

from app.ai import EK1Extraction, ExtractionError, FakeExtractor, run_ai_audit
from app.ai.extractor import get_extractor
from app.ai.model_rules import FORM_VERSIONS, MarkCheck, PdfFindings, evaluate_model_rules, rule_25
from app.ai.pdf import EmbeddedImage, embedded_images, render_pages, resized_size
from app.ai.schema import BaslikKutusu, EvetHayir, json_schema
from app.db import engine
from app.main import app
from app.models import StatusHistory
from tests.conftest import login, register
from tests.test_api import create_app, upload

BACKEND = Path(__file__).resolve().parent.parent
UPLOAD = date(2026, 12, 22)


@pytest.fixture(scope="module")
def dataset(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("fake_ek1")
    subprocess.run([sys.executable, str(BACKEND / "scripts" / "make_fake_ek1.py"), str(out)], check=True,
                   capture_output=True)
    return out


@pytest.fixture(scope="module")
def labels(dataset) -> dict:
    return json.loads((dataset / "labels.json").read_text(encoding="utf-8"))["belgeler"]


@pytest.fixture(scope="module")
def fake(dataset) -> FakeExtractor:
    return FakeExtractor(None, dataset)


def extraction(dataset, name) -> EK1Extraction:
    meta = json.loads((dataset / f"{name}.extraction.json").read_text(encoding="utf-8"))
    return EK1Extraction.model_validate(meta["extraction"])


def verdicts(results):
    return {r.rule_no: r.verdict.value for r in results}


# --- Şema ve PDF yardımcıları -------------------------------------------------

def test_schema_is_flat_and_strict():
    s = json.dumps(json_schema())
    assert "$ref" not in s and "$defs" not in s
    assert json_schema()["additionalProperties"] is False
    assert "konum" in s and "ogrenci_onay_tarihi" in s


def test_resized_size_fits_api_limits():
    w, h = resized_size(1654, 2339)  # A4 @ 200 dpi
    assert (w, h) != (1654, 2339)
    assert -(-w // 28) * -(-h // 28) <= 4784 and max(w, h) <= 2576
    assert resized_size(800, 600) == (800, 600)


def test_embedded_image_detection(dataset):
    assert embedded_images((dataset / "01_gecerli_ilk_surum.pdf").read_bytes()) == []
    pasted = embedded_images((dataset / "08_kase_yapistirilmis.pdf").read_bytes())
    assert len(pasted) == 1 and not pasted[0].full_page
    scan = embedded_images((dataset / "13_taranmis.pdf").read_bytes())
    assert len(scan) == 1 and scan[0].full_page


def test_render_pages_size(dataset):
    pages = render_pages((dataset / "01_gecerli_ilk_surum.pdf").read_bytes())
    assert len(pages) == 1 and pages[0].png.startswith(b"\x89PNG")
    assert (pages[0].width, pages[0].height) == resized_size(pages[0].width, pages[0].height)


# --- Model kuralları -----------------------------------------------------------

@pytest.mark.parametrize("header,expected", [
    (FORM_VERSIONS["ilk sürüm"], "doğru"),
    (FORM_VERSIONS["güncel sürüm"], "doğru"),
    ({**FORM_VERSIONS["ilk sürüm"], "revizyon_no": " 00 "}, "doğru"),
    ({**FORM_VERSIONS["ilk sürüm"], "revizyon_tarihi": "08.07.2026"}, "yanlış"),
    ({**FORM_VERSIONS["güncel sürüm"], "revizyon_tarihi": "09.07.2026"}, "yanlış"),
    ({**FORM_VERSIONS["ilk sürüm"], "dokuman_no": "KDYS.FR.0297"}, "yanlış"),
])
def test_rule_25_versions(dataset, header, expected):
    ex = extraction(dataset, "01_gecerli_ilk_surum").model_copy(update={"baslik_kutusu": BaslikKutusu(**header)})
    assert rule_25(ex).verdict.value == expected


def test_rule_25_unreadable_falls_back_to_model(dataset):
    ex = extraction(dataset, "01_gecerli_ilk_surum")
    ex = ex.model_copy(update={"baslik_kutusu": ex.baslik_kutusu.model_copy(
        update=dict.fromkeys(FORM_VERSIONS["ilk sürüm"]))})
    assert rule_25(ex).reason.startswith("Model:")


def img():
    return EmbeddedImage(page=1, bbox=(0, 0, 10, 10), sha256="x", full_page=False)


def test_pasted_image_overrides_wet_claim(dataset):
    ex = extraction(dataset, "01_gecerli_ilk_surum")  # model: hepsi ıslak
    found = PdfFindings(kase=MarkCheck(True, [img()]), yetkili_imza=MarkCheck(True), ogrenci_imza=MarkCheck(True))
    v = verdicts(evaluate_model_rules(ex, found))
    assert v[19] == "belirsiz"  # PDF ile model çelişiyor → komisyon
    assert v[20] == "doğru" and v[22] == "doğru"


def test_pasted_image_and_model_agree(dataset):
    ex = extraction(dataset, "08_kase_yapistirilmis")
    found = PdfFindings(kase=MarkCheck(True, [img()]), yetkili_imza=MarkCheck(True), ogrenci_imza=MarkCheck(True))
    assert verdicts(evaluate_model_rules(ex, found))[19] == "yanlış"


def test_missing_mark_and_unclear_photo(dataset):
    ex = extraction(dataset, "10_ogrenci_imza_yok")
    unclear = ex.yetkili_imza.model_copy(update={"islak": EvetHayir.BELIRSIZ})
    ex = ex.model_copy(update={"yetkili_imza": unclear})
    v = verdicts(evaluate_model_rules(ex, PdfFindings()))
    assert v[22] == "yanlış" and v[20] == "belirsiz" and v[19] == "doğru"


# --- Uçtan uca boru hattı ------------------------------------------------------

def test_pipeline_matches_labels(dataset, labels, fake):
    for name, doc in labels.items():
        res = run_ai_audit((dataset / name).read_bytes(), UPLOAD, fake)
        got = verdicts(res.results)
        assert sorted(got) == sorted(int(k) for k in doc["labels"]) and len(got) == 25
        for k, expected in doc["labels"].items():
            if name.startswith("09_") and k == "20":
                assert got[20] == "belirsiz"  # saydam PNG: göz ıslak der, PDF resim der
            else:
                assert got[int(k)] == expected, (name, k, res.results[[r.rule_no for r in res.results].index(int(k))])


def test_pipeline_rejects_broken_pdf(fake):
    with pytest.raises(ExtractionError, match="PDF okunamadı"):
        run_ai_audit(b"%PDF-1.4\n% bozuk\n", UPLOAD, fake)


def test_fake_without_answer(dataset):
    with pytest.raises(ExtractionError, match="hazır çıktı yok"):
        run_ai_audit((dataset / "01_gecerli_ilk_surum.pdf").read_bytes(), UPLOAD, FakeExtractor())


def test_get_extractor_from_env(monkeypatch, dataset):
    monkeypatch.setenv("STAJ_LLM_PROVIDER", "fake")
    monkeypatch.setenv("STAJ_FAKE_DIR", str(dataset))
    assert get_extractor().name == "fake"
    monkeypatch.setenv("STAJ_LLM_PROVIDER", "claude")
    assert get_extractor().name == "claude"  # istemci tembel: kimlik bilgisi olmadan da kurulur


# --- API -----------------------------------------------------------------------

@pytest.fixture()
def ai_client(client, fake):
    app.dependency_overrides[get_extractor] = lambda: fake
    yield client
    app.dependency_overrides.pop(get_extractor, None)


def test_upload_waits_for_committee(ai_client, dataset):
    """Yükleme denetim başlatmaz; komisyon denetler, sonucu öğrenci görmez, durum değişmez."""
    h = register(ai_client)
    hk = login(ai_client, "komisyon@test.com")
    a = create_app(ai_client, h)
    url = f"/applications/{a['id']}"
    upload(ai_client, h, a["id"], data=(dataset / "03_ek1a_donem_ici.pdf").read_bytes())
    d = ai_client.get(url, headers=hk).json()
    assert d["status"] == "YUKLENDI" and d["son_denetim"] is None
    assert ai_client.get("/applications", headers=hk).json()[0]["denetlendi"] is False

    r = ai_client.post(f"{url}/audit/ai", headers=hk)
    assert r.status_code == 200 and len(r.json()["results"]) == 25
    assert {x["rule_no"]: x["verdict"] for x in r.json()["results"]}[0] == "yanlış"
    d = ai_client.get(url, headers=hk).json()
    assert d["status"] == "YUKLENDI" and d["son_denetim"]["source"] == "yz"
    row = ai_client.get("/applications", headers=hk).json()[0]
    assert row["denetlendi"] is True and 0 in row["hatali_maddeler"]

    d = ai_client.get(url, headers=h).json()
    assert d["son_denetim"] is None and [x["new_status"] for x in d["history"]] == ["TASLAK", "YUKLENDI"]
    row = ai_client.get("/applications", headers=h).json()[0]
    assert row["denetlendi"] is False and row["hatali_maddeler"] == []
    assert [n["event"] for n in ai_client.get("/notifications", headers=h).json()] == ["BASVURU_GONDERILDI"]

    # Yeni sürüm yüklenince eski sonuç geçersiz.
    upload(ai_client, h, a["id"], data=(dataset / "01_gecerli_ilk_surum.pdf").read_bytes())
    assert ai_client.get(url, headers=hk).json()["son_denetim"] is None


def test_old_audit_notes_hidden_from_student(client):
    """Eski kayıtlarda denetim notu geçmişe yazılıyordu."""
    h = register(client)
    hk = login(client, "komisyon@test.com")
    a = create_app(client, h)
    with Session(engine) as s:
        s.add(StatusHistory(application_id=a["id"], old_status="YUKLENDI", new_status="ON_DENETIM_HATALI", actor_id=1,
                            note="YZ ön denetimi: hatalı maddeler [20]."))
        s.commit()
    assert len(client.get(f"/applications/{a['id']}", headers=h).json()["history"]) == 1
    assert len(client.get(f"/applications/{a['id']}", headers=hk).json()["history"]) == 2


def test_ai_endpoint(ai_client, dataset):
    h = register(ai_client)
    hk = login(ai_client, "komisyon@test.com")
    a = create_app(ai_client, h)
    url = f"/applications/{a['id']}/audit/ai"
    assert ai_client.post(url, headers=hk).status_code == 409
    upload(ai_client, h, a["id"], data=(dataset / "01_gecerli_ilk_surum.pdf").read_bytes())
    assert ai_client.post(url, headers=h).status_code == 403

    r = ai_client.post(url, params={"yukleme_tarihi": "2027-07-01"}, headers=hk)
    assert r.status_code == 200, r.text
    assert r.json()["overall"] == "uygun"
    assert ai_client.post(f"/applications/{a['id']}/decision", json={"karar": "onay"}, headers=hk).status_code == 200
    assert ai_client.post(url, headers=hk).status_code == 409  # karar verildi


def test_ai_endpoint_extraction_error(ai_client):
    h = register(ai_client)
    hk = login(ai_client, "komisyon@test.com")
    a = create_app(ai_client, h)
    upload(ai_client, h, a["id"])
    r = ai_client.post(f"/applications/{a['id']}/audit/ai", headers=hk)
    assert r.status_code == 502 and "YZ denetimi yapılamadı" in r.json()["detail"]


def test_cors_allows_frontend(client):
    r = client.options("/health", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
