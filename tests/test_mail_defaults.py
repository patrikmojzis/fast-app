from typing import assert_type

from fast_app.integrations.notifications.mail import (
    MailAttachment,
    MailMessage,
    MarkdownMailMessage,
)


def test_mail_fields_with_defaults_can_be_omitted() -> None:
    plain = MailMessage(subject="Subject", body="Text")
    markdown = MarkdownMailMessage(subject="Subject", body="**Text**")
    file = MailAttachment(filename="report.txt", content=b"text")

    assert assert_type(plain.mime_type, str) == "plain"
    assert markdown.mime_type == plain.mime_type
    assert plain.attachments == []
    assert assert_type(file.content_type, str | None) is None
    assert file.resolved_content_type == "text/plain"
    assert MailMessage(subject="S", body="B", mime_type="html").mime_type == "html"
