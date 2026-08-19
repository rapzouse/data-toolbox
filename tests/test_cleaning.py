import pandas as pd
import pytest

from src.cleaning import (
    CleaningError,
    change_case,
    drop_columns,
    handle_missing,
    remove_duplicate_rows,
    rename_column,
    standardize_column_names,
    trim_whitespace,
)


def assert_not_mutated(original_snapshot: pd.DataFrame, df: pd.DataFrame) -> None:
    pd.testing.assert_frame_equal(original_snapshot, df)


# --- remove_duplicate_rows -------------------------------------------------


def test_remove_duplicate_rows_removes_dupes_and_reports_count():
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    snapshot = df.copy()

    result = remove_duplicate_rows(df)

    assert len(result.dataframe) == 2
    assert "Removed 1 duplicate row" in result.message
    assert_not_mutated(snapshot, df)


def test_remove_duplicate_rows_no_dupes():
    df = pd.DataFrame({"a": [1, 2, 3]})
    result = remove_duplicate_rows(df)
    assert len(result.dataframe) == 3
    assert result.message == "No duplicate rows found."


# --- trim_whitespace ---------------------------------------------------


def test_trim_whitespace_trims_and_counts_changes():
    df = pd.DataFrame({"name": ["  Alice ", "Bob", " Carol"]})
    snapshot = df.copy()

    result = trim_whitespace(df, ["name"])

    assert result.dataframe["name"].tolist() == ["Alice", "Bob", "Carol"]
    assert "2 value(s) changed" in result.message
    assert_not_mutated(snapshot, df)


def test_trim_whitespace_empty_selection_raises():
    df = pd.DataFrame({"name": ["a"]})
    with pytest.raises(CleaningError):
        trim_whitespace(df, [])


def test_trim_whitespace_missing_column_raises():
    df = pd.DataFrame({"name": ["a"]})
    with pytest.raises(CleaningError):
        trim_whitespace(df, ["does_not_exist"])


def test_trim_whitespace_numeric_column_raises():
    df = pd.DataFrame({"amount": [1, 2, 3]})
    with pytest.raises(CleaningError):
        trim_whitespace(df, ["amount"])


def test_trim_whitespace_preserves_nan():
    df = pd.DataFrame({"name": [" Alice ", None]})
    result = trim_whitespace(df, ["name"])
    assert result.dataframe["name"].iloc[0] == "Alice"
    assert pd.isna(result.dataframe["name"].iloc[1])


# --- change_case ---------------------------------------------------------


@pytest.mark.parametrize(
    "mode, expected",
    [
        ("lower", ["alice", "bob"]),
        ("upper", ["ALICE", "BOB"]),
        ("title", ["Alice", "Bob"]),
    ],
)
def test_change_case_modes(mode, expected):
    df = pd.DataFrame({"name": ["Alice", "BOB"]})
    result = change_case(df, ["name"], mode)
    assert result.dataframe["name"].tolist() == expected


def test_change_case_invalid_mode_raises():
    df = pd.DataFrame({"name": ["Alice"]})
    with pytest.raises(CleaningError):
        change_case(df, ["name"], "sponge")


def test_change_case_numeric_column_raises():
    df = pd.DataFrame({"amount": [1, 2]})
    with pytest.raises(CleaningError):
        change_case(df, ["amount"], "upper")


# --- handle_missing --------------------------------------------------------


def test_handle_missing_drop_rows():
    df = pd.DataFrame({"a": [1, None, 3], "b": [1, 2, 3]})
    result = handle_missing(df, ["a"], "drop_rows")
    assert len(result.dataframe) == 2
    assert "Dropped 1 row" in result.message


def test_handle_missing_fill_value():
    df = pd.DataFrame({"a": [1, None, 3]})
    result = handle_missing(df, ["a"], "fill_value", custom_value="0")
    assert result.dataframe["a"].tolist() == [1, "0", 3]
    assert "Filled 1 missing value" in result.message


def test_handle_missing_fill_value_requires_value():
    df = pd.DataFrame({"a": [1, None]})
    with pytest.raises(CleaningError):
        handle_missing(df, ["a"], "fill_value", custom_value="")


def test_handle_missing_fill_mean():
    df = pd.DataFrame({"a": [1.0, 3.0, None]})
    result = handle_missing(df, ["a"], "fill_mean")
    assert result.dataframe["a"].iloc[2] == pytest.approx(2.0)


def test_handle_missing_fill_median():
    df = pd.DataFrame({"a": [1.0, 2.0, 9.0, None]})
    result = handle_missing(df, ["a"], "fill_median")
    assert result.dataframe["a"].iloc[3] == pytest.approx(2.0)


def test_handle_missing_fill_mean_on_text_column_raises():
    df = pd.DataFrame({"a": ["x", None]})
    with pytest.raises(CleaningError):
        handle_missing(df, ["a"], "fill_mean")


def test_handle_missing_fill_mode():
    df = pd.DataFrame({"a": ["x", "x", "y", None]})
    result = handle_missing(df, ["a"], "fill_mode")
    assert result.dataframe["a"].iloc[3] == "x"
    assert "Filled 1 missing value" in result.message


def test_handle_missing_fill_mode_all_nan_column_does_not_crash():
    df = pd.DataFrame({"a": [None, None, None]})
    result = handle_missing(df, ["a"], "fill_mode")
    assert result.dataframe["a"].isna().all()
    assert "Filled 0 missing value" in result.message


def test_handle_missing_empty_columns_raises():
    df = pd.DataFrame({"a": [1, None]})
    with pytest.raises(CleaningError):
        handle_missing(df, [], "drop_rows")


def test_handle_missing_unknown_strategy_raises():
    df = pd.DataFrame({"a": [1, None]})
    with pytest.raises(CleaningError):
        handle_missing(df, ["a"], "not_a_strategy")


# --- standardize_column_names ----------------------------------------------


def test_standardize_column_names_basic_cases():
    df = pd.DataFrame(
        columns=[" Customer Name ", "OrderID", "already_snake", "Prix (€)"]
    )
    result = standardize_column_names(df)
    assert result.dataframe.columns.tolist() == [
        "customer_name",
        "order_id",
        "already_snake",
        "prix",
    ]


def test_standardize_column_names_no_change():
    df = pd.DataFrame(columns=["already_snake", "also_fine"])
    result = standardize_column_names(df)
    assert result.message == "Column names already standardized."


def test_standardize_column_names_deduplicates_collisions():
    df = pd.DataFrame(columns=["Name!", "Name?"])
    result = standardize_column_names(df)
    assert result.dataframe.columns.tolist() == ["name", "name_2"]


# --- rename_column -----------------------------------------------------


def test_rename_column_success():
    df = pd.DataFrame({"old": [1]})
    result = rename_column(df, "old", "new")
    assert result.dataframe.columns.tolist() == ["new"]


def test_rename_column_missing_source_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(CleaningError):
        rename_column(df, "does_not_exist", "b")


def test_rename_column_empty_new_name_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(CleaningError):
        rename_column(df, "a", "   ")


def test_rename_column_conflicting_name_raises():
    df = pd.DataFrame({"a": [1], "b": [2]})
    with pytest.raises(CleaningError):
        rename_column(df, "a", "b")


# --- drop_columns --------------------------------------------------------


def test_drop_columns_success():
    df = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
    result = drop_columns(df, ["b"])
    assert result.dataframe.columns.tolist() == ["a", "c"]


def test_drop_columns_empty_selection_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(CleaningError):
        drop_columns(df, [])


def test_drop_columns_all_columns_raises():
    df = pd.DataFrame({"a": [1], "b": [2]})
    with pytest.raises(CleaningError):
        drop_columns(df, ["a", "b"])


def test_drop_columns_missing_column_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(CleaningError):
        drop_columns(df, ["does_not_exist"])
