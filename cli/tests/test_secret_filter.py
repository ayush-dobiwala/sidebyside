from sidebyside.secret_filter import hide_secrets


def test_normal_text_is_unchanged() -> None:
    text = '{"subtotal": 100.00, "discount": 10.00, "total": 90.00}'
    assert hide_secrets(text) == text


def test_api_key_is_hidden() -> None:
    assert hide_secrets("key is sk-ant-abc123def456ghi789jkl012") == "key is [HIDDEN]"


def test_github_token_is_hidden() -> None:
    assert "ghp_" not in hide_secrets("token ghp_" + "a" * 36)


def test_aws_key_is_hidden() -> None:
    assert hide_secrets("AKIAIOSFODNN7EXAMPLE") == "[HIDDEN]"


def test_password_value_is_hidden_but_name_is_kept() -> None:
    assert hide_secrets("password=hunter2") == "password=[HIDDEN]"
    assert hide_secrets('{"password": "hunter2"}') == '{"password": "[HIDDEN]"}'
    assert hide_secrets("DB_PASSWORD: hunter2") == "DB_PASSWORD: [HIDDEN]"


def test_bearer_token_is_hidden() -> None:
    assert hide_secrets("Authorization: Bearer abc.def-123") == "Authorization: Bearer [HIDDEN]"


def test_private_key_block_is_hidden() -> None:
    text = "-----BEGIN RSA PRIVATE KEY-----\nMIIEow\nabc\n-----END RSA PRIVATE KEY-----"
    assert hide_secrets(text) == "[HIDDEN]"


def test_words_that_only_contain_token_are_left_alone() -> None:
    text = "max_tokens=16000, tokens: 5"
    assert hide_secrets(text) == text