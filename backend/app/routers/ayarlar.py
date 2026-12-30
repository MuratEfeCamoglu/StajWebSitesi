"""Ayarlar (§3.14): chatbot kaynakları, yaz stajı dönemleri, kullanıcı/rol yönetimi. Yalnız komisyon."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..ai.chat import parse_sss
from ..audit import calendar
from ..audit.validators import is_valid_email
from ..auth import hash_password, require_role
from ..db import get_session
from ..kaynak import KAYNAKLAR, kaynak, kaynak_ozel_mi, set_calendar, set_kaynak
from ..models import Role, User
from ..schemas import DonemIn, DonemOut, KaynakIn, KaynakOut, KullaniciIn, KullaniciOut, RolIn

router = APIRouter(prefix="/ayarlar", tags=["ayarlar"])
komisyon = require_role(Role.KOMISYON)


# --- Chatbot kaynakları ----------------------------------------------------------

def _kaynak_out(ad: str) -> KaynakOut:
    return KaynakOut(ad=ad, metin=kaynak(ad), ozel=kaynak_ozel_mi(ad))


@router.get("/kaynaklar", response_model=list[KaynakOut])
def list_kaynak(_: User = Depends(komisyon)):
    return [_kaynak_out(a) for a in KAYNAKLAR]


@router.put("/kaynaklar/{ad}", response_model=KaynakOut)
def put_kaynak(ad: str, body: KaynakIn, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Yönerge (markdown), SSS ya da bölüm soru-cevapları ("S: …" / "C: …" satırları). metin=None → varsayılan dosya."""
    if ad not in KAYNAKLAR:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kaynak yok: yonerge, sss ya da soru_cevap.")
    text = body.metin.strip() if body.metin is not None else None
    if text is not None and not text:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Metin boş olamaz.")
    if ad != "yonerge" and text is not None and not parse_sss(text):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "Biçim: her soru \"S: …\" satırı, hemen altında \"C: …\" satırı.")
    set_kaynak(session, ad, text)
    session.commit()
    return _kaynak_out(ad)


# --- Yaz stajı dönemleri -----------------------------------------------------------

def _donemler() -> list[DonemOut]:
    return [DonemOut(egitim_yili=w.egitim_yili, butunleme_bitis=w.butunleme_bitis, guz_baslangic=w.guz_baslangic,
                     en_erken_baslama=w.earliest_start, en_gec_bitis=w.latest_end,
                     ozel=calendar.is_overridden(w.egitim_yili)) for w in calendar.windows()]


@router.get("/donemler", response_model=list[DonemOut])
def list_donem(_: User = Depends(komisyon)):
    return _donemler()


def _overrides() -> list[calendar.SummerWindow]:
    return [w for w in calendar.windows() if calendar.is_overridden(w.egitim_yili)]


@router.put("/donemler", response_model=list[DonemOut])
def put_donem(body: DonemIn, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Bir eğitim yılının bütünleme bitişi / güz başlangıcı. EK-1 denetimi (kural 19) ve chatbot bunu kullanır."""
    y1, y2 = int(body.egitim_yili[:4]), int(body.egitim_yili[5:])
    if y2 != (y1 + 1) % 100:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Eğitim yılı ardışık olmalı (ör. 2026-27).")
    if body.butunleme_bitis.year != y1 + 1:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Bütünleme bitişi {y1 + 1} yılında olmalı.")
    if body.guz_baslangic and body.guz_baslangic <= body.butunleme_bitis:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Güz başlangıcı bütünleme bitişinden sonra olmalı.")
    w = calendar.SummerWindow(body.egitim_yili, body.butunleme_bitis, body.guz_baslangic)
    set_calendar(session, [x for x in _overrides() if x.egitim_yili != w.egitim_yili] + [w])
    session.commit()
    return _donemler()


@router.delete("/donemler/{egitim_yili}", response_model=list[DonemOut])
def reset_donem(egitim_yili: str, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Elle girilen dönemi siler; varsa varsayılan takvime döner."""
    set_calendar(session, [x for x in _overrides() if x.egitim_yili != egitim_yili])
    session.commit()
    return _donemler()


# --- Kullanıcı / rol yönetimi ----------------------------------------------------------

@router.get("/kullanicilar", response_model=list[KullaniciOut])
def list_users(_: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Yetkili hesapları (komisyon, danışman). Öğrenciler kendileri kaydolur."""
    return session.exec(select(User).where(User.role != Role.OGRENCI).order_by(User.id)).all()


@router.post("/kullanicilar", response_model=KullaniciOut, status_code=201)
def create_user(body: KullaniciIn, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    email = body.email.strip().lower()
    if not is_valid_email(email):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "E-posta biçimi hatalı.")
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu e-posta ile kayıtlı kullanıcı var.")
    u = User(email=email, password_hash=hash_password(body.password), ad_soyad=body.ad_soyad.strip(),
             role=Role(body.role))
    session.add(u)
    session.commit()
    session.refresh(u)
    return u


@router.put("/kullanicilar/{user_id}", response_model=KullaniciOut)
def change_role(user_id: int, body: RolIn, me: User = Depends(komisyon), session: Session = Depends(get_session)):
    u = session.get(User, user_id)
    if u is None or u.role == Role.OGRENCI:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Yetkili kullanıcı bulunamadı.")
    if u.id == me.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Kendi rolünüzü değiştiremezsiniz.")
    u.role = Role(body.role)
    session.add(u)
    session.commit()
    session.refresh(u)
    return u
