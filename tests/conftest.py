import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.clock import FixedClock
from app.core.db import Base
import app.models  # carrega todos os modelos

# Usa DATABASE_URL do ambiente de teste ou cria um SQLite em memória caso esteja rodando fora de container
TEST_DB_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///:memory:",
)

connect_args = {"check_same_thread": False} if "sqlite" in TEST_DB_URL else {}
engine = create_engine(TEST_DB_URL, connect_args=connect_args)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()
