from fast_app.exceptions import EnvInvalidException


def test_env_error_accepts_missing_configuration_details() -> None:
    missing = EnvInvalidException("MODE", value=None, supported_values=None)
    assert str(missing) == str(EnvInvalidException("MODE"))
    allowed = EnvInvalidException("MODE", None, ["dev", "test"])
    assert str(allowed).endswith("(supported values: dev, test)")
    invalid = EnvInvalidException("MODE", "other", None)
    assert str(invalid).strip().endswith("(value: `other`)")
    assert "supported values" in str(EnvInvalidException("MODE", "other", ["test"]))
