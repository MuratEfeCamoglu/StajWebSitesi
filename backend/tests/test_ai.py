"""Adım 3: YZ ön denetimi (sahte sağlayıcı; ağ/API çağrısı yok)."""

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from app.ai import EK1Extraction, ExtractionError, FakeExtractor, run_ai_audit
from app.ai.extractor import get_extractor
from app.ai.model_rules import FORM_VERSIONS, MarkCheck, PdfFindings, evaluate_model_rules, rule_25
from app.ai.pdf import EmbeddedImage, embedded_images, render_pages, resized_size
from app.ai.schema import BaslikKutusu, EvetHayir, json_schema
from app.main import app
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
    return FakeExtractor(folder=dataset)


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
def ai_client(client, fake, monkeypatch):
    monkeypatch.setenv("STAJ_AI_AUTO", "1")
    app.dependency_overrides[get_extractor] = lambda: fake
    yield client
    app.dependency_overrides.pop(get_extractor, None)


def test_upload_runs_ai_audit_in_background(ai_client, dataset):
    h = register(ai_client)
    a = create_app(ai_client, h)
    upload(ai_client, h, a["id"], data=(dataset / "03_ek1a_donem_ici.pdf").read_bytes())
    d = ai_client.get(f"/applications/{a['id']}", headers=h).json()
    assert d["son_denetim"]["source"] == "yz"
    assert len(d["son_denetim"]["results"]) == 25
    assert d["status"] == "ON_DENETIM_HATALI"
    v = {r["rule_no"]: r["verdict"] for r in d["son_denetim"]["results"]}
    assert v[0] == "yanlış"
    assert d["history"][-1]["note"].startswith("YZ ön denetimi")
    n = ai_client.get("/notifications", headers=h).json()  # YZ sonucu öğrenciye bildirilir
    assert [x["event"] for x in n] == ["ON_DENETIM_HATALI", "BASVURU_GONDERILDI"] and "\n• 0. " in n[0]["body"]


def test_upload_ai_failure_keeps_uploaded(ai_client):
    h = register(ai_client)
    a = create_app(ai_client, h)
    upload(ai_client, h, a["id"])  # sahte sağlayıcıda karşılığı olmayan bozuk PDF
    d = ai_client.get(f"/applications/{a['id']}", headers=h).json()
    assert d["status"] == "YUKLENDI" and d["son_denetim"] is None
    assert d["history"][-1]["note"].startswith("YZ ön denetimi yapılamadı")
    assert [n["event"] for n in ai_client.get("/notifications", headers=h).json()] == ["BASVURU_GONDERILDI"]


def test_ai_endpoint(ai_client, dataset, monkeypatch):
    monkeypatch.setenv("STAJ_AI_AUTO", "0")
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
    assert ai_client.get(f"/applications/{a['id']}", headers=h).json()["status"] == "ON_DENETIM_UYGUN"


def test_ai_endpoint_extraction_error(ai_client, monkeypatch):
    monkeypatch.setenv("STAJ_AI_AUTO", "0")
    h = register(ai_client)
    hk = login(ai_client, "komisyon@test.com")
    a = create_app(ai_client, h)
    upload(ai_client, h, a["id"])
    r = ai_client.post(f"/applications/{a['id']}/audit/ai", headers=hk)
    assert r.status_code == 502 and "YZ ön denetimi yapılamadı" in r.json()["detail"]


def test_objection_flow(ai_client, dataset):
    h = register(ai_client)
    a = create_app(ai_client, h)
    upload(ai_client, h, a["id"], data=(dataset / "11_yetkili_imza_yok.pdf").read_bytes())
    url = f"/applications/{a['id']}/objections"
    assert ai_client.post(url, json={"rule_no": 4}, headers=h).status_code == 422
    assert ai_client.post(url, json={"rule_no": 22}, headers=h).status_code == 409  # 22 doğru
    r = ai_client.post(url, json={"rule_no": 20, "aciklama": "Islak imzalı aslı bende."}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["itirazlar"][0]["rule_no"] == 20
    assert "itiraz" in r.json()["history"][-1]["note"]
    assert ai_client.post(url, json={"rule_no": 20}, headers=h).status_code == 409
    hk = login(ai_client, "komisyon@test.com")
    assert ai_client.post(url, json={"rule_no": 20}, headers=hk).status_code == 403


def test_cors_allows_frontend(client):
    r = client.options("/health", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
