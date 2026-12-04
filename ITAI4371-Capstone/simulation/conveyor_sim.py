"""
Conveyor Inspection Station Digital Twin -- reference discrete-event simulation
ITAI 4371 Capstone | Kolapo Mogaji | Houston City College (HCC) | Fall 2026

Mirrors the AnyLogic process flow one-to-one, with the proposal's parameters:
  Source(boxArrivals, exponential mean 12 s)
    -> Queue(conveyorBelt, capacity high, flagged when length > 6)
    -> Delay(inspectionStation, capacity 1, uniform(8,10) s normal / uniform(12,15) s fault)
    -> Sink(boxesOut)
Run length: 60 simulated minutes per replication, system starts empty.

Used to cross-check the AnyLogic results and to run the queueing-theory sanity checks.
"""
import csv, json, math, random, statistics as st
import simpy

RUN_S = 60 * 60           # 60-minute shift window
REPS = 100                # replications (seeds 1..100)
MEAN_IA = 12.0            # s, exponential interarrival -> 5 boxes/min
BELT_CAP = 6              # boxes the 2 m belt can physically hold waiting

SCENARIOS = {
    "Normal":                 (8.0, 10.0),   # uniform(a, b) seconds
    "Fault (camera +50%)":    (12.0, 15.0),
}

def run_once(a, b, seed):
    rng = random.Random(seed)
    env = simpy.Environment()
    station = simpy.Resource(env, capacity=1)
    waits = []; done = [0]
    S = {"q": 0, "busy": 0, "last": 0.0, "q_area": 0.0, "busy_area": 0.0,
         "maxq": 0, "first_over": None, "over_area": 0.0}
    trace = [(0.0, 0)]  # (time_s, boxes waiting on belt)

    def change(dq, dbusy):
        # integrate the OLD state over the elapsed interval, then apply the change
        dt = env.now - S["last"]
        S["q_area"] += S["q"] * dt; S["busy_area"] += S["busy"] * dt
        S["over_area"] += dt if S["q"] > BELT_CAP else 0.0
        S["last"] = env.now
        S["q"] += dq; S["busy"] += dbusy
        S["maxq"] = max(S["maxq"], S["q"])
        if S["q"] > BELT_CAP and S["first_over"] is None:
            S["first_over"] = env.now
        if dq: trace.append((env.now, S["q"]))

    def box(env):
        t0 = env.now
        change(+1, 0)                       # box lands on the belt (Queue)
        with station.request() as req:
            yield req
            change(-1, +1)                  # box enters inspection (Delay)
            waits.append(env.now - t0)
            yield env.timeout(rng.uniform(a, b))
            change(0, -1)                   # inspection done
        done[0] += 1                        # Sink

    def source(env):
        while True:
            yield env.timeout(rng.expovariate(1 / MEAN_IA))
            env.process(box(env))

    env.process(source(env))
    env.run(until=RUN_S)
    change(0, 0)
    return {
        "throughput_per_hr": done[0] * 3600 / RUN_S,
        "utilization": S["busy_area"] / RUN_S,
        "avg_queue_len": S["q_area"] / RUN_S,
        "avg_wait_s": st.mean(waits) if waits else 0.0,
        "max_queue_len": S["maxq"],
        "end_queue_len": S["q"],
        "minutes_above_6": S["over_area"] / 60,
        "exceeded_6": S["first_over"] is not None,
        "first_over_6_min": S["first_over"] / 60 if S["first_over"] is not None else None,
    }, trace

def ci95(xs):
    m = st.mean(xs); h = 1.984 * st.stdev(xs) / math.sqrt(len(xs))  # t(99)
    return m, h

def pk_wq(lam, a, b):
    """Pollaczek-Khinchine M/G/1 mean wait in queue (steady state)."""
    es = (a + b) / 2; var = (b - a) ** 2 / 12
    rho = lam * es
    if rho >= 1: return float("inf"), rho
    return lam * (var + es * es) / (2 * (1 - rho)), rho

if __name__ == "__main__":
    lam = 1 / MEAN_IA
    rows, summary, traces = [], {}, {}
    for name, (a, b) in SCENARIOS.items():
        reps = []
        for s in range(1, REPS + 1):
            r, tr = run_once(a, b, s)
            reps.append(r)
            if s == 1: traces[name] = tr
        for i, r in enumerate(reps, 1):
            rows.append({"scenario": name, "rep": i, **r})
        num = ["throughput_per_hr","utilization","avg_queue_len","avg_wait_s","max_queue_len","end_queue_len","minutes_above_6"]
        agg = {k: ci95([r[k] for r in reps]) for k in num}
        wq, rho = pk_wq(lam, a, b)
        firsts = sorted(r["first_over_6_min"] for r in reps if r["exceeded_6"])
        es = (a + b) / 2
        summary[name] = {
            "service_uniform_s": [a, b], "mean_service_s": es, "offered_load_rho": rho,
            "station_capacity_per_hr": 3600 / es,
            "pk_theory_wq_s": wq, "pk_theory_lq": lam * wq if math.isfinite(wq) else None,
            "littles_law_lq_from_sim_wq": lam * agg["avg_wait_s"][0],
            "expected_backlog_growth_per_hr": max(0.0, 300 - 3600 / es),
            "pct_reps_exceeding_6": 100 * len(firsts) / REPS,
            "first_over_6_min_median": st.median(firsts) if firsts else None,
            "first_over_6_min_p10": firsts[int(0.1 * len(firsts))] if firsts else None,
            "first_over_6_min_p90": firsts[min(len(firsts)-1, int(0.9 * len(firsts)))] if firsts else None,
            "first_over_6_min_earliest": firsts[0] if firsts else None,
            **{k: {"mean": m, "ci95": h} for k, (m, h) in agg.items()},
        }
    with open("results_replications.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    with open("results_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
