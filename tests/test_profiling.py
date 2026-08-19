import pandas as pd
import pytest

from src.profiling import (
    build_profile_summary,
    categorical_value_counts,
    is_suitable_for_bar_chart,
    missing_values_summary,
    numeric_columns,
    numeric_histogram,
    profile_numeric_column,
    profile_numeric_columns,
    profile_text_column,
    profile_text_columns,
    text_columns,
)


def assert_not_mutated(original_snapshot: pd.DataFrame, df: pd.DataFrame) -> None:
    pd.testing.assert_frame_equal(original_snapshot, df)


# --- numeric_columns / text_columns -----------------------------------


def test_numeric_and_text_columns_split():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"], "c": [1.5, 2.5], "flag": [True, False]})
    assert numeric_columns(df) == ["a", "c"]
    assert text_columns(df) == ["b", "flag"]


# --- profile_numeric_column ---------------------------------------------


def test_profile_numeric_column_basic_stats():
    df = pd.DataFrame({"a": [1, 2, 3, 4, 5]})
    snapshot = df.copy()

    profile = profile_numeric_column(df, "a")

    assert profile.count == 5
    assert profile.missing == 0
    assert profile.unique == 5
    assert profile.min == 1
    assert profile.max == 5
    assert profile.mean == 3
    assert profile.median == 3
    assert_not_mutated(snapshot, df)


def test_profile_numeric_column_detects_outliers_with_iqr():
    # Q1=2, Q3=4 -> IQR=2 -> bounds [-1, 7]; 100 is an outlier.
    df = pd.DataFrame({"a": [1, 2, 3, 4, 5, 100]})
    profile = profile_numeric_column(df, "a")
    assert profile.outlier_count == 1


def test_profile_numeric_column_no_outliers_when_data_is_uniform():
    df = pd.DataFrame({"a": [5, 5, 5, 5]})
    profile = profile_numeric_column(df, "a")
    assert profile.outlier_count == 0
    assert profile.lower_bound == 5
    assert profile.upper_bound == 5


def test_profile_numeric_column_all_missing():
    df = pd.DataFrame({"a": [None, None, None]})
    profile = profile_numeric_column(df, "a")
    assert profile.count == 0
    assert profile.missing == 3
    assert profile.min is None
    assert profile.max is None
    assert profile.outlier_count == 0


def test_profile_numeric_column_missing_column_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(KeyError):
        profile_numeric_column(df, "does_not_exist")


def test_profile_numeric_column_ignores_missing_values_in_stats():
    df = pd.DataFrame({"a": [1, 2, None, 4]})
    profile = profile_numeric_column(df, "a")
    assert profile.count == 3
    assert profile.missing == 1
    assert profile.mean == pytest.approx((1 + 2 + 4) / 3)


# --- profile_text_column ------------------------------------------------


def test_profile_text_column_basic_stats():
    df = pd.DataFrame({"city": ["Paris", "Paris", "Lyon", None]})
    snapshot = df.copy()

    profile = profile_text_column(df, "city")

    assert profile.count == 3
    assert profile.missing == 1
    assert profile.unique == 2
    assert profile.top_value == "Paris"
    assert profile.top_count == 2
    assert_not_mutated(snapshot, df)


def test_profile_text_column_all_missing():
    df = pd.DataFrame({"city": [None, None]})
    profile = profile_text_column(df, "city")
    assert profile.count == 0
    assert profile.missing == 2
    assert profile.top_value is None
    assert profile.top_count == 0


def test_profile_text_column_missing_column_raises():
    df = pd.DataFrame({"a": ["x"]})
    with pytest.raises(KeyError):
        profile_text_column(df, "does_not_exist")


# --- profile_numeric_columns / profile_text_columns ----------------------


def test_profile_numeric_columns_covers_all_numeric_columns():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"], "c": [3.0, 4.0]})
    profiles = profile_numeric_columns(df)
    assert {p.column for p in profiles} == {"a", "c"}


def test_profile_text_columns_covers_all_text_columns():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    profiles = profile_text_columns(df)
    assert {p.column for p in profiles} == {"b"}


# --- missing_values_summary -----------------------------------------------


def test_missing_values_summary_counts_and_percentages():
    df = pd.DataFrame({"a": [1, None, 3, None], "b": [1, 2, 3, 4]})
    result = missing_values_summary(df)

    a_row = result[result["column"] == "a"].iloc[0]
    b_row = result[result["column"] == "b"].iloc[0]

    assert a_row["missing_count"] == 2
    assert a_row["missing_percent"] == 50.0
    assert b_row["missing_count"] == 0
    assert b_row["missing_percent"] == 0.0


def test_missing_values_summary_empty_dataframe_does_not_crash():
    df = pd.DataFrame({"a": []})
    result = missing_values_summary(df)
    assert result.iloc[0]["missing_count"] == 0


# --- numeric_histogram -----------------------------------------------------


def test_numeric_histogram_bins_values():
    df = pd.DataFrame({"a": list(range(1, 21))})  # 1..20
    hist = numeric_histogram(df, "a", bins=4)
    assert hist["count"].sum() == 20
    assert len(hist) <= 4


def test_numeric_histogram_all_missing_returns_empty():
    df = pd.DataFrame({"a": [None, None]})
    hist = numeric_histogram(df, "a")
    assert hist.empty


def test_numeric_histogram_constant_column_single_bin():
    df = pd.DataFrame({"a": [7, 7, 7]})
    hist = numeric_histogram(df, "a")
    assert len(hist) == 1
    assert hist.iloc[0]["count"] == 3


def test_numeric_histogram_missing_column_raises():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(KeyError):
        numeric_histogram(df, "does_not_exist")


# --- is_suitable_for_bar_chart / categorical_value_counts ------------------


def test_is_suitable_for_bar_chart_true_for_few_categories():
    df = pd.DataFrame({"status": ["paid", "paid", "pending"] * 5})
    assert is_suitable_for_bar_chart(df, "status", max_unique=20) is True


def test_is_suitable_for_bar_chart_false_for_many_unique_values():
    df = pd.DataFrame({"name": [f"person_{i}" for i in range(30)]})
    assert is_suitable_for_bar_chart(df, "name", max_unique=20) is False


def test_is_suitable_for_bar_chart_false_for_all_missing_column():
    df = pd.DataFrame({"a": [None, None]})
    assert is_suitable_for_bar_chart(df, "a") is False


def test_is_suitable_for_bar_chart_missing_column_returns_false():
    df = pd.DataFrame({"a": [1]})
    assert is_suitable_for_bar_chart(df, "does_not_exist") is False


def test_categorical_value_counts_top_n():
    df = pd.DataFrame({"status": ["paid"] * 5 + ["pending"] * 3 + ["cancelled"] * 1})
    result = categorical_value_counts(df, "status", top_n=2)
    assert len(result) == 2
    assert result.iloc[0]["value"] == "paid"
    assert result.iloc[0]["count"] == 5


def test_categorical_value_counts_all_missing_returns_empty():
    df = pd.DataFrame({"a": [None, None]})
    result = categorical_value_counts(df, "a")
    assert result.empty


def test_categorical_value_counts_missing_column_raises():
    df = pd.DataFrame({"a": ["x"]})
    with pytest.raises(KeyError):
        categorical_value_counts(df, "does_not_exist")


# --- build_profile_summary -----------------------------------------------


def test_build_profile_summary_has_one_row_per_column():
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    snapshot = df.copy()

    summary = build_profile_summary(df)

    assert len(summary) == 2
    assert set(summary["column"]) == {"a", "b"}
    assert_not_mutated(snapshot, df)


def test_build_profile_summary_numeric_row_has_stats_and_blank_text_fields():
    df = pd.DataFrame({"a": [1, 2, 3]})
    summary = build_profile_summary(df)
    row = summary.iloc[0]
    assert row["min"] == 1
    assert row["max"] == 3
    assert row["top_value"] is None


def test_build_profile_summary_text_row_has_top_value_and_blank_numeric_fields():
    df = pd.DataFrame({"b": ["x", "x", "y"]})
    summary = build_profile_summary(df)
    row = summary.iloc[0]
    assert row["top_value"] == "x"
    assert row["top_value_count"] == 2
    assert row["min"] is None


def test_build_profile_summary_empty_dataframe_columns_only():
    df = pd.DataFrame({"a": pd.Series(dtype="float64")})
    summary = build_profile_summary(df)
    assert len(summary) == 1
    assert summary.iloc[0]["count"] == 0


def test_build_profile_summary_is_json_serializable():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    summary = build_profile_summary(df)
    # Should not raise.
    summary.to_json(orient="records")
