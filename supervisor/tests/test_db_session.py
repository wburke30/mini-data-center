from app.db.session import SessionLocal


def test_session_local_boots() -> None:
    session = SessionLocal()
    try:
        assert session is not None
    finally:
        session.close()
