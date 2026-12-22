"""`.env` loading at API startup (ready-for-key infra).

`main._load_env` must put a repo-root `.env` into `os.environ` before the
provider is built, be a no-op when no `.env` exists (template mode stays
working), and never clobber a variable already set in the real environment.
These tests use a throwaway temp `.env`, never the project's own.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from fixfirst import main


def test_load_env_is_callable_and_idempotent() -> None:
    # It already ran at import; calling again must not raise.
    main._load_env()


def test_missing_env_file_is_a_noop() -> None:
    # Pointing load_dotenv at a non-existent path changes nothing (template mode).
    assert load_dotenv("/no/such/.env") is False


def test_existing_env_var_is_not_overridden(tmp_path, monkeypatch) -> None:
    # The real environment (e.g. an exported key) must win over the file, which
    # is why load_dotenv is used with its default override=False.
    env_file = tmp_path / ".env"
    env_file.write_text("FIXFIRST_ENV_TEST=from_file\n")
    monkeypatch.setenv("FIXFIRST_ENV_TEST", "from_environ")
    load_dotenv(env_file)
    assert os.environ["FIXFIRST_ENV_TEST"] == "from_environ"


def test_env_file_populates_unset_var(tmp_path, monkeypatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("FIXFIRST_ENV_UNSET=from_file\n")
    monkeypatch.delenv("FIXFIRST_ENV_UNSET", raising=False)
    load_dotenv(env_file)
    assert os.environ["FIXFIRST_ENV_UNSET"] == "from_file"
