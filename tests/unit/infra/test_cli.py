import sys

from infra.cli import build_parser, parse_args


def test_build_parser_uses_expected_default_message() -> None:
    parser = build_parser()
    args = parser.parse_args([])

    assert args.user_message == "2 + 2"


def test_parse_args_reads_positional_user_message(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["math-tutor-agent", "sin(0)"])

    args = parse_args()

    assert args.user_message == "sin(0)"
