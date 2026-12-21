"""Уровень активности последнего сообщения для цвета метки."""

from datetime import timedelta

from forum.config import configuration
from forum.service_layer.assemblers import activity_level
from forum.service_layer.timeutils import utc_now_naive


def _ago(days: float):
    return utc_now_naive() - timedelta(days=days)


def test_activity_levels_follow_config():
    fresh = configuration.activity.fresh_days
    warm = configuration.activity.warm_days
    assert activity_level(_ago(0.1)) == 'fresh'
    assert activity_level(_ago(fresh - 0.1)) == 'fresh'
    assert activity_level(_ago(fresh + 0.1)) == 'warm'
    assert activity_level(_ago(warm - 0.1)) == 'warm'
    assert activity_level(_ago(warm + 0.1)) == 'quiet'


def test_activity_thresholds_validated():
    import pytest

    from forum.config import ActivityConfig

    with pytest.raises(ValueError):
        ActivityConfig(fresh_days=10, warm_days=5)
