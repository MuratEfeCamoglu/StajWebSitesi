from dataclasses import asdict

from tests.conftest import login, register
from tests.test_rules import VALID

PDF = b"%PDF-1.4\n% sahte\n"
XLSX = b"PK\x03\x04sahte"


TC = "10000000146"  # algoritmaya uygun örnek TC kimlik no


def kimlik(client, h, password="parola123", tc=TC):
    r = client.post("/auth/kimlik-dogrula", json={"password": password, "tc_kimlik_no": tc}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["dogrulama"]


def create_app(client, h, ucretli=False, password="parola123"):
    body = {"donem": "2025-26", "ucretli": ucretli, "firma_adi": "Örnek Yazılım A.Ş.",
            "baslama_tarihi": "2026-07-06", "bitis_tarihi": "2026-07-31",
            "dogrulama": kimlik(client, h, password)}
    r = client.post("/applications", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def upload(client, h, app_id, doc_type="EK1", data=PDF, name="ek1.pdf"):
    return client.post(f"/applications/{app_id}/documents", headers=h,
                       data={"doc_type": doc_type}, files={"file": (name, data, "application/pdf")})


# --- Auth --------------------------------------------------------------------

def test_register_requires_kvkk(client):
    r = client.post("/auth/register", json={
        "email": "a@b.com", "password": "parola123", "ad_soyad": "Ali Veli",
        "ogrenci_no": "202313709045", "kvkk_onay": False})
    assert r.status_code == 422


def test_register_rejects_bad_student_no(client):
    r = client.post("/auth/register", json={
        "email": "a@b.com", "password": "parola123", "ad_soyad": "Ali Veli",
        "ogrenci_no": "201213709045", "kvkk_onay": True})
    assert r.status_code == 422


def test_register_login_me(client):
    register(client)
    h = login(client, "ogr@test.com", "parola123")
    me = client.get("/auth/me", headers=h).json()
    assert me["role"] == "ogrenci" and me["ogrenci_no"] == "202313709045"


def test_wrong_password(client):
    register(client)
    assert client.post("/auth/login", json={"email": "ogr@test.com", "password": "yanlis"}).status_code == 401


def test_requires_auth(client):
    assert client.get("/applications").status_code == 401


# --- Başvuru + belge ---------------------------------------------------------

def test_create_application_draft(client):
    h = register(client)
    a = create_app(client, h)
    assert a["status"] == "TASLAK"
    assert a["eksik_belgeler"] == ["EK1"]
    assert a["history"][0]["new_status"] == "TASLAK"


def test_paid_requires_three_documents(client):
    h = register(client)
    a = create_app(client, h, ucretli=True)
    assert a["eksik_belgeler"] == ["EK1", "EK2", "EXCEL"]


def test_upload_ek1_moves_to_uploaded(client):
    h = register(client)
    a = create_app(client, h)
    r = upload(client, h, a["id"])
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "YUKLENDI"
    assert body["eksik_belgeler"] == []
    assert body["documents"][0]["version"] == 1

    doc_id = body["documents"][0]["id"]
    f = client.get(f"/applications/{a['id']}/documents/{doc_id}/file", headers=h)
    assert f.status_code == 200 and f.content == PDF


def test_reupload_increments_version(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    body = upload(client, h, a["id"]).json()
    assert [d["version"] for d in body["documents"]] == [1, 2]


def test_rejects_non_pdf(client):
    h = register(client)
    a = create_app(client, h)
    assert upload(client, h, a["id"], data=b"merhaba", name="x.pdf").status_code == 422


def test_unpaid_cannot_upload_ek2(client):
    h = register(client)
    a = create_app(client, h)
    assert upload(client, h, a["id"], doc_type="EK2").status_code == 422


def test_paid_upload_excel(client):
    h = register(client)
    a = create_app(client, h, ucretli=True)
    upload(client, h, a["id"])
    upload(client, h, a["id"], doc_type="EK2")
    r = upload(client, h, a["id"], doc_type="EXCEL", data=XLSX, name="ucret.xlsx")
    assert r.status_code == 201, r.text
    assert r.json()["eksik_belgeler"] == []


def test_student_cannot_see_others(client):
    h1 = register(client)
    a = create_app(client, h1)
    h2 = register(client, email="baska@test.com", ogrenci_no="202313709046")
    assert client.get(f"/applications/{a['id']}", headers=h2).status_code == 404
    assert client.get("/applications", headers=h2).json() == []


def test_commission_sees_all(client):
    h = register(client)
    create_app(client, h)
    hk = login(client, "komisyon@test.com")
    assert len(client.get("/applications", headers=hk).json()) == 1


# --- Elle denetim ------------------------------------------------------------

def test_manual_audit_requires_ek1(client):
    h = register(client)
    a = create_app(client, h)
    hk = login(client, "komisyon@test.com")
    assert client.post(f"/applications/{a['id']}/audit/manual", json={}, headers=hk).status_code == 409


def test_student_cannot_run_manual_audit(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    assert client.post(f"/applications/{a['id']}/audit/manual", json={}, headers=h).status_code == 403


def test_manual_audit_valid(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    hk = login(client, "komisyon@test.com")
    r = client.post(f"/applications/{a['id']}/audit/manual?yukleme_tarihi=2026-07-01",
                    json=asdict(VALID), headers=hk)
    assert r.status_code == 200, r.text
    assert r.json()["overall"] == "uygun"
    assert len(r.json()["results"]) == 18

    d = client.get(f"/applications/{a['id']}", headers=h).json()
    assert d["status"] == "ON_DENETIM_UYGUN"
    assert d["son_denetim"]["overall"] == "uygun"


def test_manual_audit_errors_then_reupload(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    hk = login(client, "komisyon@test.com")
    fields = asdict(VALID) | {"ogrenci_telefon": None, "firma_telefon": "612 1400"}
    r = client.post(f"/applications/{a['id']}/audit/manual?yukleme_tarihi=2026-07-01", json=fields, headers=hk)
    wrong = [x["rule_no"] for x in r.json()["results"] if x["verdict"] == "yanlış"]
    assert wrong == [4, 7]

    d = client.get(f"/applications/{a['id']}", headers=h).json()
    assert d["status"] == "ON_DENETIM_HATALI"
    assert "[4, 7]" in d["history"][-1]["note"]

    # Öğrenci düzeltilmiş EK-1 yükler → tekrar YUKLENDI
    assert upload(client, h, a["id"]).json()["status"] == "YUKLENDI"


def test_manual_audit_unknown_field(client):
    h = register(client)
    a = create_app(client, h)
    upload(client, h, a["id"])
    hk = login(client, "komisyon@test.com")
    r = client.post(f"/applications/{a['id']}/audit/manual", json={"bilinmeyen": "x"}, headers=hk)
    assert r.status_code == 422
