"""eval/verify_serve.py: the page image comes from the app's own receipt code; bad input is a clean error."""

from eval import verify_serve


def test_known_policy_page_with_quote_is_boxed():
    status, body = verify_serve.page_payload("slug=usa-health&page=1&quote=")
    assert status == 200 and body["image"].startswith("data:image/png;base64,") and body["page"] == 1


def test_unknown_slug_and_bad_page_are_errors_not_crashes():
    assert verify_serve.page_payload("slug=no-such-hospital&page=1")[0] == 404
    assert verify_serve.page_payload("slug=usa-health&page=999")[0] == 404
    assert verify_serve.page_payload("slug=usa-health&page=x")[0] == 400


def test_only_the_page_its_data_and_policy_pdfs_are_served():
    assert "/eval/verify/" in verify_serve.ALLOWED_PREFIXES and "/data/policies/" in verify_serve.ALLOWED_PREFIXES
    assert not any(p.startswith("/.env") or p == "/" for p in verify_serve.ALLOWED_PREFIXES)
