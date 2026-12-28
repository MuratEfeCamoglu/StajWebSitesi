"""Demo kullanıcıları oluşturur: python -m app.seed

Ders projesi: sabit demo parolaları yalnız lokal kullanım içindir.
"""

from sqlmodel import Session, select

from .auth import hash_password
from .db import engine, init_db
from .demo import DEMO_OGRENCI
from .models import Role, User, now

DEMO_USERS = [
    (DEMO_OGRENCI, "Demo Öğrenci", Role.OGRENCI),
    ("komisyon@ornek.edu.tr", "Komisyon Başkanı", Role.KOMISYON),
    ("danisman@ornek.edu.tr", "Danışman Hoca", Role.DANISMAN),
]
DEMO_OGRENCI_NO = "202313709001"
DEMO_PASSWORD = "demo1234"


def main() -> None:
    init_db()
    with Session(engine) as s:
        for email, name, role in DEMO_USERS:
            if s.exec(select(User).where(User.email == email)).first():
                continue
            ogrenci = role == Role.OGRENCI
            s.add(User(email=email, password_hash=hash_password(DEMO_PASSWORD), ad_soyad=name, role=role,
                       ogrenci_no=DEMO_OGRENCI_NO if ogrenci else None, kvkk_onay_at=now() if ogrenci else None))
            print(f"+ {email} ({role.value}) / {DEMO_PASSWORD}")
        s.commit()


if __name__ == "__main__":
    main()
