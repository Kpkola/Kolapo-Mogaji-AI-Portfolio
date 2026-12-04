# Conveyor Inspection Station Digital Twin

**ITAI 4371 Digital Twins & Virtual Simulation · Capstone · Kolapo Mogaji · Houston City College (HCC) · Fall 2026**

A small operational digital twin of a 2.0 m conveyor segment feeding one camera inspection station in a packaging line.

## The one question
> If the inspection camera slows down by 50% (e.g., it needs recalibration), does the waiting line on the conveyor exceed 6 boxes, the belt's physical capacity, during a 60-minute window, and if so, how many minutes until it happens?

**Answer:** Yes. With the fault, the belt passes 6 boxes in **100% of runs**. The median is **5.4 minutes**, and 90% of runs pass it within 15.2 minutes. The queue then stays over capacity for about **47 of 60 minutes** and ends near 36 boxes. The supervisor has minutes to act, not an hour.

## Architecture (5 stages)
1. **Physical asset** – 2.0 m belt (holds 6 boxes of 0.30 × 0.20 × 0.15 m) + one camera inspection station
2. **Sensors** – infeed photo-eye (box count), camera (cycle time, pass/fail, calibration drift)
3. **Data pipeline** – edge gateway → MQTT over TLS → time-series store
4. **Virtual model** – AnyLogic Source → Queue → Delay → Sink; inspection time fitted from live cycle times
5. **Actuation / feedback** – forecast minutes-to-overflow → alert supervisor → slow feed / recalibrate / divert to manual inspection

## Python reference results (100 replications × 60 min each)
| Metric | Normal U(8,10) s | Fault U(12,15) s |
|---|---|---|
| Station utilization | 74.7% | 98.5% |
| Boxes inspected / hr | 298 | 262 |
| Avg wait on belt | 13.7 s | 239 s |
| Avg boxes waiting | 1.16 | 20.2 |
| Peak boxes waiting (mean of run maxima) | 7.8 | 41.3 |
| Minutes above 6 per hour | 1.3 | 47.5 |
| Runs that pass 6 / median first time | 66% / 15.5 min | 100% / 5.4 min |

![Queue over time](figures/queue_over_time.png)

## AnyLogic results (5 seeded 60-min runs per scenario)
| Metric | Normal | Fault |
|---|---|---|
| Station utilization | 74.2% | 97.4% |
| Boxes inspected / hr | 296 | 259 |
| Avg wait on belt | 13.4 s | 226 s |
| Avg boxes waiting | 1.13 | 19.3 |
| Peak boxes waiting | 8.6 | 42.2 |
| Boxes waiting at 60 min | 1.0 | 38.4 |
| Runs passing 6 / median first time | 4 of 5 / 18.8 min | 5 of 5 / 4.5 min |

![AnyLogic runtime, normal case, seed 1](figures/anylogic_runtime_seed1.png)

The AnyLogic and Python models agree closely (normal utilization 74.2% vs 74.7%; fault median time to overflow 4.5 vs 5.4 min).

## Verification
| Check | Expected | Model |
|---|---|---|
| Utilization = λ·E[S] | 75.0% | 74.7% |
| Mean queue (Pollaczek–Khinchine M/G/1) | 1.13 | 1.16 |
| Little's law Lq = λ·Wq | 1.14 | 1.16 |
| Normal throughput = arrival rate | 300/hr | 298/hr |
| Fault throughput ≤ capacity 3600/13.5 | ≤ 267/hr | 262/hr |
| Fault backlog growth | +33/hr | +36 at 60 min |

**Finding:** even in normal operation, random bursts briefly push the queue past 6 boxes in 66% of hours (1.3 min/hr on average). A 2 m belt has little slack at 75% load.

**Limitations:** inputs are reasonable estimates, not plant measurements. Runs start empty. The fault is a step at t = 0, not gradual drift. The belt is modeled as a queue, with no motion physics, jams or reject routing.

## 3D / USD asset
`usd/conveyor_inspection.usda` – metersPerUnit = 1.0, Z-up, default prim `/ConveyorInspectionCell`, 25 prims with `semantic:class` and `semantic:twinRole` attributes. Belt 2.00 × 0.50 m, frame top at 0.85 m, six standard boxes at 0.34 m pitch, overhead camera bracket. Twin parameters (belt capacity, arrival and inspection times) are stored on the root prim.

![USD render](figures/usd_scene_render.png)

## Repository layout
```
simulation/conveyor_sim.py          Python/SimPy reference model (same parameters as AnyLogic)
simulation/results_summary.json     Aggregated results + theory checks
simulation/results_replications.csv Per-replication results
usd/conveyor_inspection.usda        3D scene, metric scale, semantic naming
figures/                            Chart + render used in the slides
docs/ANYLOGIC_BUILD.md              Step-by-step AnyLogic build and expected values
anylogic/ConveyorInspectionTwin-AnyLogic.zip  AnyLogic 8.9 model (Source → TimeMeasureStart → Queue → TimeMeasureEnd → Delay → Sink)
anylogic/anylogic_runs.csv          AnyLogic results, 5 seeded runs per scenario
```

## Run it
```bash
pip install simpy
cd simulation && python conveyor_sim.py
```

## Responsible AI
Main threat: spoofed camera cycle-time telemetry that hides a slowdown. Controls: per-device TLS certificates and topic ACLs, range and sequence checks, a photo-eye cross-check, images processed on the edge and blurred, and a "DEGRADED" fail-safe. The twin is advisory only. Full one-page note: see the submitted Responsible AI document.
