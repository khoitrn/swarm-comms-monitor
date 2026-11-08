from scripts.transfer_check import extract_quotes, message_view


def test_extract_quotes_keeps_long_quotes_dedupes_and_joins_lines():
    t = 'Agent said “' + "word " * 20 + 'end\nmore” and again “' + "word " * 20 + 'end more” plus “short”.'
    q = extract_quotes(t)
    assert len(q) == 1 and "\n" not in q[0] and q[0].endswith("end more")


def test_message_view_is_messages_only():
    v = message_view("hello there")
    assert "(message): hello there" in v and "action" not in v
