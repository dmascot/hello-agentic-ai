import sys

from infra.cli import build_parser, parse_args


def test_build_parser_uses_expected_default_message() -> None:
    parser = build_parser()
    args = parser.parse_args([])

    assert args.user_message == "2 + 2"
    assert args.explain is False
    assert args.session is False


def test_parse_args_reads_positional_user_message(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["math-tutor-agent", "sin(0)"])

    args = parse_args()

    assert args.user_message == "sin(0)"
    assert args.explain is False
    assert args.session is False


def test_parse_args_reads_explain_flag(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["math-tutor-agent", "--explain", "2 + 2"])

    args = parse_args()

    assert args.user_message == "2 + 2"
    assert args.explain is True
    assert args.session is False


def test_parse_args_reads_session_flag(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["math-tutor-agent", "--session"])

    args = parse_args()

    assert args.session is True
    assert args.explain is False
