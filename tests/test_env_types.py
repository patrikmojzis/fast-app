from typing import Any, assert_type

import pytest

from fast_app.utils.env_utils import env_bool, env_float, env_int, env_json, env_list, env_str


def test_required_env_values_have_their_parsed_types(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SETTING", "1")
    assert assert_type(env_bool("SETTING"), bool) is True
    assert assert_type(env_float("SETTING"), float) == 1.0
    assert assert_type(env_int("SETTING"), int) == 1
    assert assert_type(env_str("SETTING"), str) == "1"
    monkeypatch.setenv("SETTING", "a; b")
    assert assert_type(env_list("SETTING", sep=";"), list[str]) == ["a", "b"]
    monkeypatch.setenv("SETTING", '{"a": 1}')
    assert assert_type(env_json("SETTING"), dict[str, Any]) == {"a": 1}


def test_missing_env_values_preserve_the_default_type(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SETTING", raising=False)
    assert assert_type(env_int("SETTING", None), int | None) is None
    assert assert_type(env_float("SETTING", 1.5), float) == 1.5
    assert assert_type(env_bool("SETTING", False), bool) is False
    assert assert_type(env_str("SETTING", 0), str | int) == 0
    default = ["local"]
    assert assert_type(env_list("SETTING", default, ":"), list[str]) is default
    assert assert_type(env_json("SETTING", None), dict[str, Any] | None) is None
    with pytest.raises(RuntimeError, match="SETTING is not defined"):
        env_int("SETTING")
