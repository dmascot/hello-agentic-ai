import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class CliArgs:
    user_message: str
    explain: bool
    session: bool


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Math Tutor Agent")
    parser.add_argument("--explain", action="store_true")
    parser.add_argument("--session", action="store_true")
    parser.add_argument("user_message", nargs="?", default="2 + 2")
    return parser


def parse_args() -> CliArgs:
    args = build_parser().parse_args()
    return CliArgs(
        user_message=args.user_message,
        explain=args.explain,
        session=args.session,
    )
