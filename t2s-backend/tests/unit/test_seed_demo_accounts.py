from __future__ import annotations

from pydantic import SecretStr
import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.models import AlumniProfile, StudentProfile, TeacherProfile, User
from scripts import seed_demo_accounts as seeder


@pytest.fixture
def production_seed_db(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-test.db'}")
    @event.listens_for(engine, "connect")
    def _sqlite_now(connection, _record):
        connection.create_function("now", 0, lambda: "2026-01-01 00:00:00")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(seeder, "create_db_engine", lambda settings: engine)
    monkeypatch.setenv("T2S_SEED_DEMO_ACCOUNTS", "true")
    settings = Settings(
        _env_file=None,
        app_env="production",
        database_url=SecretStr("postgresql+psycopg://demo:secret@db.example.test/t2s"),
        jwt_secret_key=SecretStr("x" * 40),
        rate_limit_key_secret=SecretStr("y" * 40),
        redis_url=SecretStr("redis://redis.example.test"),
        smtp_host="smtp.example.test",
        email_from="demo@example.test",
        frontend_base_url="https://example.test",
    )
    yield engine, settings
    engine.dispose()


def test_production_postgresql_configuration_seeds_without_migrations(production_seed_db, monkeypatch):
    engine, settings = production_seed_db
    result = seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 3
        assert db.scalar(select(func.count()).select_from(StudentProfile)) == 1
        assert db.scalar(select(func.count()).select_from(TeacherProfile)) == 1
        assert db.scalar(select(func.count()).select_from(AlumniProfile)) == 1
    assert result["accounts_created"] == 3


@pytest.mark.parametrize("opt_in", [None, "false", "1"])
def test_missing_or_false_opt_in_refuses_before_connecting(monkeypatch, opt_in):
    if opt_in is None:
        monkeypatch.delenv("T2S_SEED_DEMO_ACCOUNTS", raising=False)
    else:
        monkeypatch.setenv("T2S_SEED_DEMO_ACCOUNTS", opt_in)
    monkeypatch.setattr(seeder, "create_db_engine", lambda settings: pytest.fail("connected"))
    with pytest.raises(RuntimeError, match="T2S_SEED_DEMO_ACCOUNTS=true"):
        seeder.seed_demo_accounts(Settings(_env_file=None))


def test_repeated_seed_is_idempotent(production_seed_db):
    engine, settings = production_seed_db
    first = seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        before = {table.name: db.scalar(select(func.count()).select_from(table)) for table in Base.metadata.sorted_tables}
    second = seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        after = {table.name: db.scalar(select(func.count()).select_from(table)) for table in Base.metadata.sorted_tables}
    assert first["accounts_created"] == 3
    assert second["accounts_created"] == 0
    assert second["accounts_skipped"] == 3
    assert before == after


def test_existing_account_password_and_personal_data_are_preserved(production_seed_db):
    engine, settings = production_seed_db
    email, _, _, role = seeder.DEMO_ACCOUNTS[0]
    with Session(engine) as db:
        account = User(email=email, full_name="Custom Name", password_hash="existing-hash", role=role)
        db.add(account)
        db.commit()
    seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        account = db.scalar(select(User).where(User.email == email))
        assert (account.full_name, account.password_hash) == ("Custom Name", "existing-hash")


def test_wrong_role_collision_aborts_safely(production_seed_db):
    engine, settings = production_seed_db
    email, _, _, _ = seeder.DEMO_ACCOUNTS[0]
    with Session(engine) as db:
        db.add(User(email=email, full_name="Existing", password_hash="hash", role=seeder.UserRole.TEACHER))
        db.commit()
    with pytest.raises(RuntimeError, match="another role"):
        seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_failure_rolls_back_all_seed_records(production_seed_db, monkeypatch):
    engine, settings = production_seed_db
    monkeypatch.setattr(seeder, "_skill", lambda *args: (_ for _ in ()).throw(RuntimeError("injected")))
    with pytest.raises(RuntimeError, match="injected"):
        seeder.seed_demo_accounts(settings)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
