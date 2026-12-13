# 01 · Packing Station Design with Queueing Theory

**Question:** packing is the bottleneck in an e-commerce warehouse, and there is budget for a second packing station. Should both stations share one conveyor, or should each get its own?

**Answer:** share the conveyor. With the same two packers and the same total capacity, splitting into two lines **about doubles the average wait** and **doubles the worst-case (95th percentile) wait**. The shared layout is also cheaper, because it needs no second conveyor.

![Average wait vs packing-time variability](images/wait_vs_variability.png)

---

## The two layouts

| | Layout | How parcels are assigned |
|---|---|---|
| **Pooled** | 1 conveyor, 2 stations side by side | The next parcel goes to whichever packer is free first |
| **Split** | 2 conveyors, 1 station each | Parcels are dealt alternately: A, B, A, B... |

Both layouts have the same capacity: 2 packers × 3 parcels/min = 6 parcels/min.

## Scenario

| Parameter | Value | Meaning |
|---|---|---|
| Arrival rate | 5 parcels/min | Released from picking at a fixed interval (batch release), so arrival CV = 0 |
| Packing rate | 3 parcels/min per packer | Average of 20 seconds per parcel |
| Utilization | 83% | Packers are busy 83% of the time |
| Packing-time CV | 0 to 2 | 0 means every parcel takes exactly 20 s. Higher values mean picking errors, damaged items and mixed order sizes make some parcels take much longer |

All data is synthetic.

## Method

**1. Formula: Kingman / Sakasegawa "VUT" approximation** for a queue with *m* parallel servers:

```
wait in queue ≈ V × U × T

V = (CVa² + CVp²) / 2                    how irregular things are
U = u^(√(2(m+1)) − 1) / (m(1 − u))       how busy the packers are
T = tp                                   average packing time
```

- **Pooled:** m = 2, and the stations see all of the flow.
- **Split:** each line is its own queue with m = 1 and half of the flow.

**2. Discrete-event simulation.** 200,000 parcels go through both layouts, and both layouts get *exactly the same* parcels, so the comparison is fair. Packing times are drawn from a gamma distribution, tuned to each CV. The simulation checks the formula and also measures things the formula can't, such as tail waits and the order in which parcels are processed.

## Results (packing-time CV = 1)

| Metric | Pooled | Split |
|---|---|---|
| Average wait (simulation) | **0.31 min** | 0.73 min |
| Average wait (formula) | 0.38 min | 0.83 min |
| 95th-percentile wait | **1.29 min** | 2.78 min |
| Parcels that start packing before an earlier parcel | **0%** | 37% |

![Average wait vs utilization](images/wait_vs_utilization.png)

## What the numbers say

1. **Variability causes waiting, not a lack of capacity.** With CV = 0, both layouts have zero waiting. The difference only appears once packing times vary.
2. **Pooling absorbs variability.** In the split layout, one slow parcel stalls half the flow, and the other packer may sit idle with nothing on their line. In the pooled layout, the free packer simply takes the next parcel.
3. **Waits rise sharply above ~80% utilization,** and they rise faster for the split layout.
4. **The formula is a conservative planning tool.** When arrivals are perfectly regular, it overestimates the simulated wait (by about 15–25% around CV = 1, and by less as variability grows). Both methods rank the layouts the same way at every point, and a decision based on the formula errs on the safe side.
5. **What "first in, first out" really means here.** In the pooled layout, parcels always *start* packing in the order they arrived. In the split layout, 37% start ahead of a parcel that arrived earlier. *Finishing* order gets shuffled in both layouts, though: with two packers working in parallel, a short parcel can always finish before a long one that started first. So pooling guarantees fair start order and shorter tail waits. It does not guarantee strict finish order.

## Run it

```bash
pip install -r ../requirements.txt
python run_analysis.py          # prints a summary, writes images/ and results/
python -m pytest tests          # formula and simulation checks against exact textbook results
```

## Files

```
src/queueing.py      Kingman/Sakasegawa approximation for pooled and split layouts
src/simulation.py    parcel-by-parcel simulation of both layouts
run_analysis.py      runs the scenarios and draws the charts
tests/               checks against the exact M/M/1 and M/M/2 formulas
results/             CSV output of every scenario
images/              charts used in this README
```

## References

- Wallace J. Hopp, *Supply Chain Science* (2008), chapters on variability and queueing
- Hopp & Spearman, *Factory Physics*, the VUT equation
- Inspired by Samir Saci's article [Supply Chain Process Design using the Queueing Theory](https://www.samirsaci.com/supply-chain-process-design-using-the-queueing-theory/). The code and scenario here are my own implementation. I added a simulation to check the formula, tail-wait and processing-order metrics, and a utilization sweep.
