# Building the AnyLogic Model (about 1 hour)

This guide builds the AnyLogic model that the slides describe, with the same parameters as `simulation/conveyor_sim.py`, so the two can check each other.

## 1. New model
- File → New → Model. Name: `ConveyorInspectionTwin`. **Model time units: seconds.**

## 2. Process flow (Process Modeling Library), left to right
| Block | Name | Settings |
|---|---|---|
| Source | `boxArrivals` | Arrivals defined by: **Interarrival time** → `exponential(1.0/12)` seconds (mean 12 s = 5 boxes/min) |
| TimeMeasureStart | `tmsBelt` | (no settings) |
| Queue | `conveyorBelt` | ☑ **Maximum capacity** (never blocks; we measure overflow instead) |
| TimeMeasureEnd | `tmeBelt` | TimeMeasureStart blocks: `tmsBelt` |
| Delay | `inspectionStation` | Delay time: `uniform(inspMin, inspMax)` seconds · Capacity: **1** |
| Sink | `boxesOut` | (no settings) |

The four core blocks are Source → Queue → Delay → Sink. The TimeMeasure pair only measures how long each box waits on the belt.

## 3. Parameters and variables (Agent palette, on Main)
- Parameter `inspMin` (double) = **8**
- Parameter `inspMax` (double) = **10**
- Parameter `beltCapacity` (int) = **6**
- Variable `firstOverMin` (double) = **-1**
- Variable `maxQueue` (int) = **0**

Queue `conveyorBelt` → **On enter**:
```java
maxQueue = max(maxQueue, conveyorBelt.size());
if (conveyorBelt.size() > beltCapacity && firstOverMin < 0) firstOverMin = time() / 60.0;
```

## 4. Statistics
- `inspectionStation` → ☑ Enable statistics → utilization = `inspectionStation.statsUtilization.mean()`
- `conveyorBelt` → ☑ Enable statistics → avg boxes waiting = `conveyorBelt.statsSize.mean()`
- Average wait on belt (s) = `tmeBelt.distribution.mean()`
- Boxes inspected per hour = `boxesOut.count()` (the run is 1 hour)

Optional: add a Time Plot of `conveyorBelt.size()` and a horizontal line at 6. Screenshot it while the model runs for the "runtime execution" evidence in the rubric.

## 5. Run settings
- Simulation experiment → Model time → **Stop at specified time: 3600** seconds.
- Randomness: **Random seed (unique simulation runs)**.

## 6. Scenarios
| Scenario | inspMin | inspMax |
|---|---|---|
| Normal | 8 | 10 |
| Fault (camera +50%) | 12 | 15 |

If your edition has Parameter Variation with replications, run 100 replications per scenario. If not, run each scenario **10 times** and average the runs.

## 7. What to expect (Python reference, 100 runs each)
| Metric | Normal | Fault |
|---|---|---|
| Utilization | 74.7% (expect 72–78%) | 98.5% |
| Boxes/hr | 298 (expect 285–312) | 262 |
| Avg boxes waiting | 1.16 (expect 0.8–1.6) | 20.2 (expect 15–26) |
| Avg wait | 13.7 s | 239 s |
| Peak boxes waiting | 7.8 | 41.3 |
| First time > 6 boxes | 66% of runs, median 15.5 min | 100% of runs, median 5.4 min |

With only 10 runs your averages will spread more widely. If your values fall inside the ranges, the model agrees with both the Python model and queueing theory. Put your AnyLogic numbers in the slide 4 table, or in a new column beside it.

## 8. Export for Canvas
File → Export → **Save as archive** (`.zip`), or upload to AnyLogic Cloud and submit the link.
