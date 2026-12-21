import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..audit import validators as v
from ..auth import current_user, require_role, hash_password, issue_token, verify_password
from ..db import get_session
from ..models import KimlikDogrulama, Role, User, now
from ..schemas import KimlikIn, KimlikOut, LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, session: Session = Depends(get_session)):
    """Öğrenci kaydı. KVKK rıza kutusu zorunlu."""
    if not body.kvkk_onay:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "KVKK açık rıza onayı zorunlu.")
    if not v.is_valid_email(body.email):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "E-posta biçimi hatalı.")
    if not v.is_valid_student_no(body.ogrenci_no, now().year):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Öğrenci numarası YYYY13709NNN biçiminde olmalı.")
    email = body.email.strip().lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu e-posta ile kayıt var.")
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        ad_soyad=body.ad_soyad.strip(),
        role=Role.OGRENCI,
        ogrenci_no=body.ogrenci_no.strip(),
        kvkk_onay_at=now(),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return TokenOut(token=issue_token(session, user), role=user.role)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == body.email.strip().lower())).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-posta veya parola hatalı.")
    return TokenOut(token=issue_token(session, user), role=user.role)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


KIMLIK_GECERLILIK_DK = 15


@router.post("/kimlik-dogrula", response_model=KimlikOut)
def kimlik_dogrula(body: KimlikIn, user: User = Depends(require_role(Role.OGRENCI)),
                   session: Session = Depends(get_session)):
    """Başvuru formundan önce: parola + TC kimlik no. İlk doğrulamada TC (tuzlu özet) hesaba bağlanır,
    sonraki başvurularda aynı TC istenir. Başarılıysa 15 dk geçerli, tek kullanımlık kod döner."""
    tc = "".join(ch for ch in body.tc_kimlik_no if ch.isdigit())
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Kimlik doğrulanamadı: parola hatalı.")
    if len(tc) != 11 or not v.tc_checksum_ok(tc):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Kimlik doğrulanamadı: TC kimlik numarası geçersiz.")
    if user.tc_hash is None:
        user.tc_hash = hash_password(tc)
        session.add(user)
    elif not verify_password(tc, user.tc_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Kimlik doğrulanamadı: TC kimlik numarası hesabınızla eşleşmiyor.")
    k = KimlikDogrulama(token=secrets.token_urlsafe(24), user_id=user.id,
                        expires_at=now() + timedelta(minutes=KIMLIK_GECERLILIK_DK))
    session.add(k)
    session.commit()
    return KimlikOut(dogrulama=k.token, gecerlilik_dk=KIMLIK_GECERLILIK_DK)


def use_kimlik(session: Session, user: User, token: str) -> None:
    """Başvuru oluştururken: kod bu öğrencinin, süresi dolmamış ve kullanılmamış olmalı."""
    k = session.get(KimlikDogrulama, token)
    expires = k and (k.expires_at if k.expires_at.tzinfo else k.expires_at.replace(tzinfo=now().tzinfo))
    if k is None or k.user_id != user.id or k.used or expires < now():
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Başvuru formu için kimlik doğrulaması gerekli (süresi dolmuş ya da kullanılmış olabilir).")
    k.used = True
    session.add(k)
