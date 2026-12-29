from sidebyside.reporting.console_report import format_difference
from sidebyside.models import Difference


def test_changed_shows_old_and_new() -> None:
    difference = Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")
    assert format_difference(difference) == "total: 90.00 -> 100.00"


def test_added_shows_new_value() -> None:
    difference = Difference(location="currency", kind="added", new_value='"USD"')
    assert format_difference(difference) == 'currency: added "USD"'


def test_removed_shows_old_value() -> None:
    difference = Difference(location="coupon", kind="removed", old_value='"SAVE10"')
    assert format_difference(difference) == 'coupon: removed (was "SAVE10")'