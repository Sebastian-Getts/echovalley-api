from unittest.mock import MagicMock, patch

import pytest

from app import main


@pytest.mark.asyncio
async def test_start_mode_only_checks_database_connection(monkeypatch):
    session = MagicMock()
    monkeypatch.setenv("STARTUP_MODE", "start")

    with (
        patch.object(main, "SessionLocal", return_value=session),
        patch.object(main, "init_db") as init_db,
    ):
        await main.startup_event()

    init_db.assert_not_called()
    session.execute.assert_called_once()
    session.close.assert_called_once()


@pytest.mark.asyncio
async def test_init_mode_explicitly_initializes_database(monkeypatch):
    session = MagicMock()
    monkeypatch.setenv("STARTUP_MODE", "init")

    with (
        patch.object(main, "SessionLocal", return_value=session),
        patch.object(main, "init_db") as init_db,
    ):
        await main.startup_event()

    init_db.assert_called_once_with(session, load_mock_data=True)
    session.execute.assert_not_called()
    session.close.assert_called_once()
