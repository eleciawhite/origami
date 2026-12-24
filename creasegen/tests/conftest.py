from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pytest

from creasegen_core.geometry import real_roots


@pytest.fixture
def assert_contains_curve():
    """Check that extending a crease preserves its complete original curve."""
    def check(extended, original):
        axis = int(np.argmax(np.ptp(extended.points, axis=0)))
        parameters = []
        for point in (original.start, original.end):
            coefficients = extended.coefficients(axis).copy()
            coefficients[-1] -= point[axis]
            candidates = [0, 1, *real_roots(coefficients)]
            parameters.append(min(candidates, key=lambda t: np.linalg.norm(extended.at(t)-point)))
        assert parameters[0] < parameters[1]
        portion = extended.portion(*parameters)
        np.testing.assert_allclose(portion.points, original.points, atol=1e-10)
        return portion

    return check
