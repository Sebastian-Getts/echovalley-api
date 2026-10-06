from app.main import redact_for_log


def test_redacts_credentials_recursively():
    payload = {
        "username": "admin",
        "password": "secret",
        "authorization": "Bearer token",
        "nested": {"access_token": "jwt", "safe": "visible"},
    }

    assert redact_for_log(payload) == {
        "username": "admin",
        "password": "***",
        "authorization": "***",
        "nested": {"access_token": "***", "safe": "visible"},
    }
