from infra.main import main


def test_main_is_importable() -> None:
    assert callable(main)
