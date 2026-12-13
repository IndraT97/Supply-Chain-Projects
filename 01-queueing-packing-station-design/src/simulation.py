"""
Discrete-event simulation of the two packing layouts.

The analytical formula is an approximation. This module simulates parcels one
by one so we can check the formula and look at things it cannot tell us, like
the worst waits (95th percentile) and how often parcels leave out of order.

Layouts
-------
pooled : one conveyor, n stations. Each parcel goes to whichever station
         frees up first (first in, first out).
split  : n conveyors with one station each. Parcels are dealt round-robin
         (parcel 1 -> line A, parcel 2 -> line B, ...).
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np


def packing_times(rng: np.random.Generator, n: int, mean: float, cv: float) -> np.ndarray:
    """Draw n packing times with a given mean and coefficient of variation.

    cv = 0 gives identical times. Otherwise a gamma distribution is used,
    which is always positive and can hit any CV (shape = 1 / cv^2).
    """
    if cv == 0:
        return np.full(n, mean)
    shape = 1.0 / cv**2
    return rng.gamma(shape, mean / shape, size=n)


def arrival_times(rng: np.random.Generator, n: int, rate: float, cv: float) -> np.ndarray:
    """Arrival clock times. cv = 0 means one parcel exactly every 1/rate."""
    gaps = packing_times(rng, n, 1.0 / rate, cv)  # same CV logic for gaps
    return np.cumsum(gaps)


@dataclass
class SimResult:
    mean_wait: float
    p95_wait: float
    started_out_of_order_share: float   # packing began before an earlier parcel's did
    finished_out_of_order_share: float  # finished before some earlier parcel finished


def _overtaken_share(times):
    """Share of parcels that come before some earlier arrival on this clock."""
    running_max = np.maximum.accumulate(times)
    return float((times[1:] < running_max[:-1]).mean())


def _summarise(arrivals, starts, finishes, warmup):
    waits = (starts - arrivals)[warmup:]
    return SimResult(
        mean_wait=float(waits.mean()),
        p95_wait=float(np.percentile(waits, 95)),
        started_out_of_order_share=_overtaken_share(starts[warmup:]),
        finished_out_of_order_share=_overtaken_share(finishes[warmup:]),
    )


def simulate_pooled(arrivals, services, n_stations, warmup=1000) -> SimResult:
    free_at = [0.0] * n_stations  # min-heap of times each station becomes free
    heapq.heapify(free_at)
    starts = np.empty_like(arrivals)
    finishes = np.empty_like(arrivals)
    for i, (a, s) in enumerate(zip(arrivals, services)):
        earliest = heapq.heappop(free_at)
        start = a if a > earliest else earliest
        starts[i] = start
        finishes[i] = start + s
        heapq.heappush(free_at, start + s)
    return _summarise(arrivals, starts, finishes, warmup)


def simulate_split(arrivals, services, n_stations, warmup=1000) -> SimResult:
    free_at = [0.0] * n_stations
    starts = np.empty_like(arrivals)
    finishes = np.empty_like(arrivals)
    for i, (a, s) in enumerate(zip(arrivals, services)):
        line = i % n_stations
        start = a if a > free_at[line] else free_at[line]
        starts[i] = start
        finishes[i] = start + s
        free_at[line] = start + s
    return _summarise(arrivals, starts, finishes, warmup)


def run(
    arrival_rate: float,
    service_rate: float,
    n_stations: int,
    cva: float,
    cvp: float,
    n_parcels: int = 200_000,
    seed: int = 42,
):
    """Simulate both layouts on the SAME parcels so the comparison is fair."""
    rng = np.random.default_rng(seed)
    arrivals = arrival_times(rng, n_parcels, arrival_rate, cva)
    services = packing_times(rng, n_parcels, 1.0 / service_rate, cvp)
    return (
        simulate_pooled(arrivals, services, n_stations),
        simulate_split(arrivals, services, n_stations),
    )
