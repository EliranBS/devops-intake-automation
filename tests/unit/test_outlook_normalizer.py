from datetime import UTC, datetime, timedelta

from src.classifier.rules import classify_email
from src.outlook.normalizer import normalize_outlook_message


def test_invalid_received_time_keeps_the_message():
    payload = {"id": "sample", "subject": "VM request", "receivedDateTime": "not-a-date"}
    email = normalize_outlook_message(payload, "demo")
    assert email.received_datetime is None
    assert email.message_id == "sample"
    assert classify_email(email).category == "VM Request"


def test_optional_received_time_handles_unexpected_values():
    for value in (None, "", "2026-02-30T12:30:00Z", 123, ["2026-02-01"], {"bad": True}):
        email = normalize_outlook_message({"receivedDateTime": value}, "demo")
        assert email.received_datetime is None


def test_received_time_keeps_valid_offsets():
    for stamp in ("2026-01-01T12:00:00Z", "2026-01-01T14:00:00+02:00"):
        email = normalize_outlook_message({"receivedDateTime": stamp}, "demo")
        assert email.received_datetime == datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert email.received_datetime.utcoffset() == timedelta(hours=2)


def test_parenthesized_build_link_in_prose():
    payload = {"body": {"content": "See (https://example.invalid/build/17)."}}
    assert normalize_outlook_message(payload, "demo").links == ["https://example.invalid/build/17"]


def test_normalize_before_deduplication_and_ci_extraction():
    url = "https://jenkins.example/job/build(qa)/17?task=(audit)"
    payload = {
        "subject": f"Build failed ({url})!",
        "body": {"content": url},
        "bodyPreview": f"See ({url}), then retry.",
    }
    email = normalize_outlook_message(payload, "demo")
    assert email.links == [url]
    assert classify_email(email).extracted_fields["build_url"] == url


def test_keep_ambiguous_url_endings_and_encoded_delimiters():
    for suffix in ("build(qa)", "run.", "?tag=ok!", "file%29", "?a=1,2", "file)"):
        url = "https://example.invalid/" + suffix
        assert normalize_outlook_message({"subject": url}, "demo").links == [url]
        assert normalize_outlook_message({"subject": f"({url})."}, "demo").links == [url]
