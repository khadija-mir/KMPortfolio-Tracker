from kmportfolio_tracker import errors


# This is not needed for assignment, but needed for my own sanity as I manage tests.
# Every name listed in __all__ must be a real error class
def test_every_exported_error_exists():
    for name in errors.__all__:
        assert hasattr(errors, name), f"{name} is listed in __all__ but not defined"
