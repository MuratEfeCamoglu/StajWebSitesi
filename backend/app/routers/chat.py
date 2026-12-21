"""Chatbot (Adım 8): öğrenci sorar. Bilinmeyen soru komisyona düşer (komisyona bildirim), komisyon yanıtlayınca
öğrenciye bildirilir. Chatbot'un verdiği yanıtlar da kaydedilir; komisyon onaylar ("yanıt doğrudur") ya da düzeltir."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..ai.chat import get_chatbot
from ..ai.extractor import ExtractionError
from ..auth import require_role
from ..db import get_session
from ..models import ChatQuestion, Role, User, now
from ..notify import queue_user
from ..schemas import ChatAnswerIn, ChatIn, ChatOut, ChatQuestionOut, StudentInfo

router = APIRouter(prefix="/chat", tags=["chatbot"])
ogrenci = require_role(Role.OGRENCI)
komisyon = require_role(Role.KOMISYON)

KONU_DISI = "Bu konu dışı. Yalnız staj süreciyle ilgili sorulara yanıt verebilirim."
ILETILDI = "Bu soruyu yanıtlayamadım; sorunuz staj komisyonuna iletildi. Yanıt gelince bildirim alacaksınız."
GIRIS_YAP = ("Bu soruyu yanıtlayamadım. Giriş yaparsanız sorunuz staj komisyonuna iletilir ve yanıt gelince "
             "bildirim alırsınız.")


def approved_sss(session: Session) -> list[tuple[str, str]]:
    rows = session.exec(select(ChatQuestion).where(ChatQuestion.sss == True)  # noqa: E712
                        .order_by(ChatQuestion.id)).all()
    return [(q.soru, q.yanit) for q in rows]


@router.post("", response_model=ChatOut)
def ask(body: ChatIn, user: User = Depends(ogrenci), session: Session = Depends(get_session)):
    soru = body.soru.strip()
    if not soru:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Soru boş olamaz.")
    try:
        c = get_chatbot().answer(soru, approved_sss(session))
    except ExtractionError as e:  # model yanıt veremedi → soru kaybolmasın, komisyona düşsün
        print(f"[chat] model hatası, soru komisyona iletiliyor: {e}")
        tur = "bilinmiyor"
    else:
        tur = c.tur
        if tur == "konu_disi":
            return ChatOut(tur=tur, yanit=KONU_DISI)
        if tur == "cevap":  # komisyon sonradan inceleyebilsin diye kaydedilir
            q = ChatQuestion(user_id=user.id, soru=soru, yanit=c.yanit, bot=True, answered_at=now())
            session.add(q)
            session.commit()
            return ChatOut(tur=tur, yanit=c.yanit)
    q = ChatQuestion(user_id=user.id, soru=soru)
    session.add(q)
    for k in session.exec(select(User).where(User.role == Role.KOMISYON)).all():
        queue_user(session, k.id, "CHAT_SORU", "Chatbot'un yanıtlayamadığı yeni soru",
                   f"{user.ad_soyad} ({user.ogrenci_no or user.email}) sordu: {soru}\n\n"
                   "Yanıtlamak için: Komisyon → Öğrenci soruları → Yanıt bekleyen.")
    session.commit()
    return ChatOut(tur=tur, yanit=ILETILDI, soru_id=q.id)


@router.post("/genel", response_model=ChatOut)
def ask_public(body: ChatIn, session: Session = Depends(get_session)):
    """Giriş yapmadan sor (herkese açık staj sayfası). Hiçbir şey kaydedilmez; bilinmeyen soru için giriş önerilir."""
    soru = body.soru.strip()
    if not soru:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Soru boş olamaz.")
    try:
        c = get_chatbot().answer(soru, approved_sss(session))
    except ExtractionError as e:
        print(f"[chat/genel] model hatası: {e}")
        return ChatOut(tur="bilinmiyor", yanit=GIRIS_YAP)
    if c.tur == "cevap":
        return ChatOut(tur="cevap", yanit=c.yanit)
    return ChatOut(tur=c.tur, yanit=KONU_DISI if c.tur == "konu_disi" else GIRIS_YAP)


@router.get("/sorularim", response_model=list[ChatQuestionOut])
def my_questions(user: User = Depends(ogrenci), session: Session = Depends(get_session)):
    return session.exec(select(ChatQuestion).where(ChatQuestion.user_id == user.id)
                        .order_by(ChatQuestion.id.desc()).limit(50)).all()


@router.get("/sorular", response_model=list[ChatQuestionOut])
def list_questions(durum: Literal["acik", "inceleme", "yanitlanan"] = "acik", q: str | None = None,
                   _: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Komisyon: acik → yanıt bekleyenler; inceleme → chatbot'un yanıtladığı, henüz incelenmemiş sorular;
    yanitlanan → komisyonun yanıtladığı / onayladığı / düzelttiği sorular. q: soru ya da yanıtta geçen metin."""
    cond = {"acik": ChatQuestion.yanit == None,  # noqa: E711
            "inceleme": (ChatQuestion.bot == True) & (ChatQuestion.answered_by == None),  # noqa: E711,E712
            "yanitlanan": ChatQuestion.answered_by != None}[durum]  # noqa: E711
    rows = session.exec(select(ChatQuestion, User).join(User, User.id == ChatQuestion.user_id)
                        .where(cond).order_by(ChatQuestion.id if durum == "acik" else ChatQuestion.id.desc())).all()
    needle = (q or "").strip().casefold()  # geçmiş soru-cevap araması: benzer soruyu tekrar yanıtlamamak için
    return [ChatQuestionOut(**x.model_dump(), ogrenci=StudentInfo(ad_soyad=u.ad_soyad, ogrenci_no=u.ogrenci_no,
                                                                  email=u.email))
            for x, u in rows if not needle or needle in f"{x.soru} {x.yanit or ''}".casefold()]


@router.post("/sorular/{qid}/yanit", response_model=ChatQuestionOut)
def answer_question(qid: int, body: ChatAnswerIn, user: User = Depends(komisyon),
                    session: Session = Depends(get_session)):
    """Yanıtla ya da önceki yanıtı düzelt; öğrenciye bildirilir. sss_ekle → chatbot bundan sonra kendisi yanıtlar."""
    q = session.get(ChatQuestion, qid)
    if q is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Soru bulunamadı.")
    duzeltme = q.yanit is not None
    q.yanit, q.sss, q.answered_by, q.answered_at = body.yanit.strip(), body.sss_ekle, user.id, now()
    session.add(q)
    queue_user(session, q.user_id, "CHAT_YANIT",
               "Sorunuzun yanıtı düzeltildi" if duzeltme else "Sorunuz yanıtlandı",
               f"Sorunuz: {q.soru}\n\nStaj komisyonunun yanıtı: {q.yanit}")
    session.commit()
    session.refresh(q)
    return q


@router.post("/sorular/{qid}/onayla", response_model=ChatQuestionOut)
def approve_bot_answer(qid: int, user: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Chatbot'un yanıtı doğru: öğrenciye "size verilen yanıt doğrudur" bildirimi gider."""
    q = session.get(ChatQuestion, qid)
    if q is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Soru bulunamadı.")
    if not q.bot or q.answered_by is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Yalnız incelenmemiş chatbot yanıtları onaylanabilir.")
    q.answered_by, q.onaylandi_at = user.id, now()
    session.add(q)
    queue_user(session, q.user_id, "CHAT_ONAY", "Size verilen yanıt doğrudur",
               f"Sorunuz: {q.soru}\n\nChatbot'un yanıtı staj komisyonunca kontrol edildi ve doğrulandı:\n{q.yanit}")
    session.commit()
    session.refresh(q)
    return q
