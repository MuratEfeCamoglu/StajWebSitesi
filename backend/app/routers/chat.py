"""Chatbot (Adım 8): öğrenci sorar; bilinmeyen soru komisyona düşer, komisyon yanıtlayınca öğrenciye bildirilir."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..ai.chat import DATA_DIR, get_chatbot, parse_sss
from ..ai.extractor import ExtractionError
from ..auth import require_role
from ..db import get_session
from ..models import ChatQuestion, Role, User, now
from ..notify import queue_user
from ..schemas import BilgiOut, ChatAnswerIn, ChatIn, ChatOut, ChatQuestionOut, SssItem, StudentInfo

router = APIRouter(prefix="/chat", tags=["chatbot"])
ogrenci = require_role(Role.OGRENCI)
komisyon = require_role(Role.KOMISYON)

KONU_DISI = "Bu konu dışı. Yalnız staj süreciyle ilgili sorulara yanıt verebilirim."
ILETILDI = "Bu soruyu yanıtlayamadım; sorunuz staj komisyonuna iletildi. Yanıt gelince bildirim alacaksınız."


def approved_sss(session: Session) -> list[tuple[str, str]]:
    rows = session.exec(select(ChatQuestion).where(ChatQuestion.sss == True)  # noqa: E712
                        .order_by(ChatQuestion.id)).all()
    return [(q.soru, q.yanit) for q in rows]


@router.get("/bilgi", response_model=BilgiOut)
def bilgi(session: Session = Depends(get_session)):
    """Giriş sayfasındaki yönerge + SSS (oturum gerekmez). Komisyonun bilgi kaynağına eklediği yanıtlar dahil."""
    lines = (DATA_DIR / "yonerge.md").read_text(encoding="utf-8").splitlines()
    baslik = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("#")), "Staj yönergesi")
    maddeler = [re.sub(r"^\d+\.\s*", "", ln).strip() for ln in lines if re.match(r"^\d+\.", ln)]
    sss = parse_sss((DATA_DIR / "sss.md").read_text(encoding="utf-8")) + approved_sss(session)
    return BilgiOut(yonerge_baslik=baslik, yonerge=maddeler, sss=[SssItem(soru=s, cevap=c) for s, c in sss])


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
        if tur == "cevap":
            return ChatOut(tur=tur, yanit=c.yanit)
        if tur == "konu_disi":
            return ChatOut(tur=tur, yanit=KONU_DISI)
    q = ChatQuestion(user_id=user.id, soru=soru)
    session.add(q)
    session.commit()
    return ChatOut(tur=tur, yanit=ILETILDI, soru_id=q.id)


@router.get("/sorularim", response_model=list[ChatQuestionOut])
def my_questions(user: User = Depends(ogrenci), session: Session = Depends(get_session)):
    return session.exec(select(ChatQuestion).where(ChatQuestion.user_id == user.id)
                        .order_by(ChatQuestion.id.desc()).limit(50)).all()


@router.get("/sorular", response_model=list[ChatQuestionOut])
def list_questions(acik: bool = True, _: User = Depends(komisyon), session: Session = Depends(get_session)):
    """Komisyon: acik=true → yanıt bekleyenler; acik=false → yanıtlananlar (düzeltmek için)."""
    cond = ChatQuestion.yanit == None if acik else ChatQuestion.yanit != None  # noqa: E711
    rows = session.exec(select(ChatQuestion, User).join(User, User.id == ChatQuestion.user_id)
                        .where(cond).order_by(ChatQuestion.id.desc() if not acik else ChatQuestion.id)).all()
    return [ChatQuestionOut(**q.model_dump(), ogrenci=StudentInfo(ad_soyad=u.ad_soyad, ogrenci_no=u.ogrenci_no,
                                                                  email=u.email)) for q, u in rows]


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
