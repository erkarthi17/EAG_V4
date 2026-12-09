from app.security.redaction import redact


def test_masks_common_secrets():
    text = (
        "password=hunter2 api_key: abc123 Authorization: Bearer abcdefgh12345 "
        "AKIAABCDEFGHIJKLMNOP postgres://user:pw@db:5432/x"
    )
    out = redact(text)
    for leaked in ["hunter2", "abc123", "abcdefgh12345", "AKIAABCDEFGHIJKLMNOP", ":pw@"]:
        assert leaked not in out


def test_masks_private_key():
    key = "-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n-----END RSA PRIVATE KEY-----"
    assert "MIIabc" not in redact(key)


def test_ordinary_text_unchanged():
    text = "ConnectionError: timeout after 30s calling /orders"
    assert redact(text) == text
    assert redact("") == ""
