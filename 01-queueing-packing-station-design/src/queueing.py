"""
Analytical queueing approximations for a packing area.

Uses the Kingman / Sakasegawa "VUT" approximation for a G/G/m queue
(Hopp, *Supply Chain Science*; Hopp & Spearman, *Factory Physics*):

    tq ~= V * U * T
       = ((CVa^2 + CVp^2) / 2) * (u^(sqrt(2(m+1)) - 1) / (m (1 - u))) * tp

where
    CVa : coefficient of variation of inter-arrival times
    CVp : coefficient of variation of processing (packing) times
    u   : utilization = arrival_rate / (m * service_rate)
    m   : number of parallel stations sharing ONE queue
    tp  : mean processing time per parcel
"""

from __future__ import annotations

import math


def utilization(arrival_rate: float, service_rate: float, m: int) -> float:
    """Share of time the stations are busy (must be < 1 for a stable queue)."""
    return arrival_rate / (m * service_rate)


def kingman_wait(
    arrival_rate: float,
    service_rate: float,
    m: int,
    cva: float,
    cvp: float,
) -> float:
    """Approximate average time a parcel waits in queue (same unit as 1/rate).

    Returns math.inf when utilization >= 1: the queue grows without limit.
    """
    u = utilization(arrival_rate, service_rate, m)
    if u >= 1:
        return math.inf
    tp = 1.0 / service_rate
    v = (cva**2 + cvp**2) / 2.0
    u_term = u ** (math.sqrt(2 * (m + 1)) - 1) / (m * (1 - u))
    return v * u_term * tp


def pooled_wait(arrival_rate, service_rate, n_stations, cva, cvp):
    """Solution 1: one conveyor, n stations pulling from the same queue."""
    return kingman_wait(arrival_rate, service_rate, n_stations, cva, cvp)


def split_wait(arrival_rate, service_rate, n_stations, cva, cvp):
    """Solution 2: n separate conveyors, one station each, flow split evenly.

    Each line sees arrival_rate / n. With a round-robin split of regular
    arrivals, each line's arrivals stay regular, so CVa is unchanged.
    """
    return kingman_wait(arrival_rate / n_stations, service_rate, 1, cva, cvp)
