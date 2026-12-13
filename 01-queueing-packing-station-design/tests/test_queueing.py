"""Sanity checks: the formula and the simulation agree where theory is exact."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.queueing import kingman_wait, pooled_wait, split_wait  # noqa: E402
from src.simulation import run  # noqa: E402


def test_mm1_matches_textbook():
    # M/M/1 (random arrivals and packing, CV = 1): Wq = u / (mu - lambda), exact.
    lam, mu = 2.0, 3.0
    assert math.isclose(kingman_wait(lam, mu, 1, 1, 1), (lam / mu) / (mu - lam))


def test_no_variability_no_wait():
    assert kingman_wait(5, 3, 2, 0, 0) == 0


def test_overloaded_queue_is_infinite():
    # 6 parcels/min into 2 x 3 parcels/min = 100% busy: queue never clears.
    assert pooled_wait(6, 3, 2, 0, 1) == math.inf


def test_pooling_beats_splitting():
    assert pooled_wait(5, 3, 2, 0, 1) < split_wait(5, 3, 2, 0, 1)


def test_simulation_matches_exact_mm2():
    # Random arrivals and packing into one shared line with 2 stations is the
    # textbook M/M/2 queue. Exact Erlang-C answer for lam=4, mu=3: Wq = 0.2667 min.
    pooled, split = run(arrival_rate=4, service_rate=3, n_stations=2, cva=1, cvp=1,
                        n_parcels=300_000)
    assert abs(pooled.mean_wait - 0.2667) / 0.2667 < 0.05
    assert split.mean_wait > pooled.mean_wait
