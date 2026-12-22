from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from . import config

if config.DATABASE_URL.startswith("sqlite"):
    engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # pre_ping: Neon boştaki bağlantıyı kapatır. prepare_threshold=None: Neon'un havuzu (pgbouncer) ile uyum.
    engine = create_engine(config.DATABASE_URL, pool_pre_ping=True, connect_args={"prepare_threshold": None})


def init_db() -> None:
    from . import models  # noqa: F401  tabloları kaydet

    SQLModel.metadata.create_all(engine)
    _add_missing_columns()
    from .kaynak import load_calendar

    load_calendar()


# create_all var olan tabloya kolon eklemez; eski SQLite dosyaları için yeni kolonlar.
NEW_COLUMNS = {
    "chatquestion": {"bot": "BOOLEAN NOT NULL DEFAULT 0", "onaylandi_at": "DATETIME"},
    "application": {"firma_adi": "VARCHAR NOT NULL DEFAULT ''", "baslama_tarihi": "DATE", "bitis_tarihi": "DATE"},
    "user": {"tc_hash": "VARCHAR"},
    "notification": {"read_at": "DATETIME"},
}


def _add_missing_columns() -> None:
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as conn:
        for table, cols in NEW_COLUMNS.items():
            have = {r[1] for r in conn.exec_driver_sql(f'PRAGMA table_info("{table}")')}
            for name, ddl in cols.items():
                if name not in have:
                    conn.exec_driver_sql(f'ALTER TABLE "{table}" ADD COLUMN {name} {ddl}')


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
