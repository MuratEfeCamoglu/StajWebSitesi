from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..audit import validators as v
from ..auth import current_user, hash_password, issue_token, verify_password
from ..db import get_session
from ..models import Role, User, now
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, session: Session = Depends(get_session)):
    """Öğrenci kaydı. KVKK rıza kutusu zorunlu."""
    if not body.kvkk_onay:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "KVKK açık rıza onayı zorunlu.")
    if not v.is_valid_email(body.email):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "E-posta biçimi hatalı.")
    # Mesaj bilerek biçimi söylemez: numara düzenini bilmeyen kayıt olamasın.
    if not v.is_valid_student_no(body.ogrenci_no, now().year):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Öğrenci numarası geçersiz.")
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
