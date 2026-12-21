"""Demo kullanıcıları oluşturur: python -m app.seed

Ders projesi: sabit demo parolaları yalnız lokal kullanım içindir.
"""

from sqlmodel import Session, select

from .auth import hash_password
from .db import engine, init_db
from .models import Role, User

DEMO_USERS = [
    ("komisyon@ornek.edu.tr", "Komisyon Başkanı", Role.KOMISYON),
    ("danisman@ornek.edu.tr", "Danışman Hoca", Role.DANISMAN),
]
DEMO_PASSWORD = "demo1234"


def main() -> None:
    init_db()
    with Session(engine) as s:
        for email, name, role in DEMO_USERS:
            if s.exec(select(User).where(User.email == email)).first():
                continue
            s.add(User(email=email, password_hash=hash_password(DEMO_PASSWORD), ad_soyad=name, role=role))
            print(f"+ {email} ({role.value}) / {DEMO_PASSWORD}")
        s.commit()


if __name__ == "__main__":
    main()
