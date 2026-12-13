import numpy as np

from fraud_system.individual_study import QuantileBins
from fraud_system.precision_study import entity_history, measured_point, select_tuned_weights, threshold_summary


def test_joint_target_requires_both_metrics_to_exceed_eighty_percent():
    target = np.array([1, 1, 0, 1, 1])
    scores = np.array([.9, .8, .7, .6, .5])
    results = threshold_summary(target, scores)
    assert results["meets_both"] is False
    assert results["at_recall_target"]["precision"] == .8
    assert measured_point(target, scores, .5)["meets_both"] is False
    assert threshold_summary(target, np.array([.9, .8, .2, .6, .5]))["meets_both"] is True


def test_tuned_target_is_strict_for_tied_scores():
    target = np.array([1, 1, 1, 0, 0, 1, 1, 0, 0, 0])
    scores = np.array([.8] * 5 + [.2] * 5)
    assert not threshold_summary(target, scores, target_rate=.60)["meets_both"]
    result = measured_point(target, scores, .8, target_rate=.60)
    assert result["precision"] == result["recall"] == .60
    assert result["accuracy"] == .60
    assert not result["meets_both"]
    assert threshold_summary(target, scores, target_rate=.59)["meets_both"]


def test_tuning_selects_blend_with_better_balanced_precision_and_recall():
    target = np.array([1, 1, 0, 0])
    scores = np.array([[.9, .6, .7, .05], [.6, .9, .05, .7]])

    weights, selection = select_tuned_weights(target, scores, .60)

    assert all(weight > 0 for weight in weights)
    assert sum(weights) == 1
    assert selection["balanced"]["precision"] == selection["balanced"]["recall"] == 1


def test_fitting_history_uses_only_earlier_weeks_for_each_entity():
    stats, frozen = entity_history(
        np.array([10, 10, 10, 20, 10]), np.array([0, 0, 1, 1, 2]),
        np.array([0, 1, 1, 1, 0]), np.array([1., 2., 3., 4., 5.]),
    )
    assert stats["count"].tolist() == [0, 0, 2, 0, 3]
    assert stats["frauds"].tolist() == [0, 0, 1, 0, 2]
    assert frozen.loc[10, "frauds"] == 2


def test_individual_logistic_bins_distinguish_missing_values_and_boundaries():
    bins = QuantileBins(np.array([0, 1]), (np.array([1., 2.]), np.array([0.])))
    rows = np.array([[1., -1.], [2., 0.], [np.nan, np.nan]])
    transformed = bins.transform(rows)

    assert transformed.shape == (3, 7)
    assert transformed.indices.tolist() == [1, 4, 2, 5, 3, 6]
    np.testing.assert_array_equal(bins.transform(rows[2:]).toarray(), transformed[2:].toarray())
