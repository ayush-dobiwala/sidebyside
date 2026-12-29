from sidebyside.comparison.comparator import compare_responses
from sidebyside.models import CapturedResponse, Difference


def response(body: str, status_code: int = 200) -> CapturedResponse:
    return CapturedResponse(status_code=status_code, body=body)


def test_same_answers_have_no_differences() -> None:
    old = response('{"total": 90.00}')
    new = response('{"total": 90.00}')
    assert compare_responses(old, new) == []


def test_changed_number_is_reported_exactly() -> None:
    old = response('{"subtotal": 100.00, "total": 90.00}')
    new = response('{"subtotal": 100.00, "total": 100.00}')
    assert compare_responses(old, new) == [
        Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")
    ]


def test_tiny_money_difference_is_not_lost() -> None:
    old = response('{"total": 0.1}')
    new = response('{"total": 0.10000000000000001}')
    assert len(compare_responses(old, new)) == 1


def test_same_value_with_different_decimal_places_is_equal() -> None:
    assert compare_responses(response('{"total": 90.0}'), response('{"total": 90.00}')) == []


def test_status_code_change() -> None:
    assert compare_responses(response("{}", 200), response("{}", 500)) == [
        Difference(location="status_code", kind="changed", old_value="200", new_value="500")
    ]


def test_added_and_removed_fields() -> None:
    old = response('{"total": 90.00, "coupon": "SAVE10"}')
    new = response('{"total": 90.00, "currency": "USD"}')
    assert compare_responses(old, new) == [
        Difference(location="coupon", kind="removed", old_value='"SAVE10"'),
        Difference(location="currency", kind="added", new_value='"USD"'),
    ]


def test_type_change() -> None:
    assert compare_responses(response('{"total": 90.00}'), response('{"total": "90.00"}')) == [
        Difference(location="total", kind="type_changed", old_value="number 90.00", new_value='string "90.00"')
    ]


def test_true_and_one_are_different_types() -> None:
    assert compare_responses(response('{"paid": true}'), response('{"paid": 1}'))[0].kind == "type_changed"


def test_nested_location() -> None:
    old = response('{"items": [{"price": 40}, {"price": 60}]}')
    new = response('{"items": [{"price": 40}, {"price": 65}]}')
    assert compare_responses(old, new) == [
        Difference(location="items[1].price", kind="changed", old_value="60", new_value="65")
    ]


def test_longer_list() -> None:
    assert compare_responses(response("[1]"), response("[1, 2]")) == [
        Difference(location="[1]", kind="added", new_value="2")
    ]


def test_plain_text_answers() -> None:
    assert compare_responses(response("OK"), response("OK")) == []
    assert compare_responses(response("OK"), response("Error")) == [
        Difference(location="body", kind="changed", old_value="OK", new_value="Error")
    ]


def test_null_body_is_json() -> None:
    assert compare_responses(response("null"), response("null")) == []
    assert compare_responses(response("null"), response("5"))[0].kind == "type_changed"
    
def test_ignored_field_is_skipped() -> None:
    old = response('{"status": 400, "timestamp": "21:20:59.787"}')
    new = response('{"status": 400, "timestamp": "21:20:59.799"}')
    assert compare_responses(old, new, frozenset({"timestamp"})) == []


def test_ignored_field_is_skipped_at_any_depth() -> None:
    old = response('{"items": [{"price": 40, "createdAt": "a"}]}')
    new = response('{"items": [{"price": 40, "createdAt": "b"}]}')
    assert compare_responses(old, new, frozenset({"createdAt"})) == []


def test_ignoring_does_not_hide_other_changes() -> None:
    old = response('{"total": 90.00, "timestamp": "a"}')
    new = response('{"total": 100.00, "timestamp": "b"}')
    assert compare_responses(old, new, frozenset({"timestamp"})) == [
        Difference(location="total", kind="changed", old_value="90.00", new_value="100.00")
    ]