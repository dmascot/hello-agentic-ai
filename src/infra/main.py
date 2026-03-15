from infra.cli import parse_args
from infra.logging import configure_logging
from infra.settings import Settings


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    args = parse_args()
    print(f"Phase 0 foundation ready. env={settings.env} input={args.user_message!r}")


if __name__ == "__main__":
    main()
