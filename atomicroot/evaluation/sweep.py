"""Exhaustive ready-schedule DFS enumerator and seeded plan generator."""
from copy import deepcopy
from dataclasses import asdict
import random

from atomicroot.authority.ticket import freeze_json
from atomicroot.sim.scheduler import Action, ReadyScheduler


def _ready_ids(actions: list[dict], done: set[str], tick: int) -> list[str]:
    return [
        a["id"]
        for a in actions
        if a["id"] not in done and a.get("arrival", 0) <= tick and set(a.get("depends_on", ())) <= done
    ]


def enumerate_schedules(workload: dict, *, bound: int = 5000) -> dict:
    """Enumerate valid DAG ready-schedules via DFS up to `bound`."""
    if bound < 1:
        raise ValueError("bound must be positive")
    actions = workload["actions"]
    ReadyScheduler(actions, preferred=workload.get("preferred", ()))
    schedules: list[list[str]] = []
    exceeded = False

    def dfs(done: set[str], tick: int, seq: list[str]) -> None:
        nonlocal exceeded
        if exceeded:
            return
        if len(done) == len(actions):
            if len(schedules) >= bound:
                exceeded = True
                return
            schedules.append(list(seq))
            return
        ready = _ready_ids(actions, done, tick)
        next_tick = tick
        if not ready:
            pending = [
                a.get("arrival", 0)
                for a in actions
                if a["id"] not in done and set(a.get("depends_on", ())) <= done and a.get("arrival", 0) > tick
            ]
            if not pending:
                return
            next_tick = min(pending)
            ready = _ready_ids(actions, done, next_tick)
        for aid in sorted(ready):
            seq.append(aid)
            done.add(aid)
            dfs(done, next_tick + 1, seq)
            done.remove(aid)
            seq.pop()
            if exceeded:
                return

    dfs(set(), 0, [])
    return {
        "schedules": schedules,
        "count": len(schedules),
        "status": "BOUND_EXCEEDED" if exceeded else "COMPLETE",
        "bound": bound,
    }


def with_schedule(workload: dict, schedule: list[str], *, seed: int | None = None) -> dict:
    copy = deepcopy(workload)
    copy["preferred"] = list(schedule)
    if seed is not None:
        copy["seed"] = seed
    return freeze_json(copy, max_bytes=4 * 1024 * 1024)


def _sample_schedule(actions: list[dict], rng: random.Random) -> list[str]:
    done: set[str] = set()
    seq: list[str] = []
    tick = 0
    while len(done) < len(actions):
        ready = _ready_ids(actions, done, tick)
        if not ready:
            pending = [
                a.get("arrival", 0)
                for a in actions
                if a["id"] not in done and set(a.get("depends_on", ())) <= done and a.get("arrival", 0) > tick
            ]
            if not pending:
                break
            tick = min(pending)
            ready = _ready_ids(actions, done, tick)
        # Honor priority first, breaking ties randomly by seed.
        by_id = {a["id"]: a for a in actions}
        max_prio = max(by_id[r].get("priority", 0) for r in ready)
        top = sorted(r for r in ready if by_id[r].get("priority", 0) == max_prio)
        chosen = rng.choice(top)
        seq.append(chosen)
        done.add(chosen)
        tick += 1
    return seq


def _multi_agent_template(base: dict, n_agents: int) -> dict:
    w = deepcopy(base)
    spec = deepcopy(w["tasks"][0])
    task_id = spec["task_id"]
    limit = spec.get("budget_limit") or 500
    per_agent = (limit // 2) + 10
    dest = "account-a"
    rule = {"tool": "transfer_funds", "resource": None, "destination": dest, "purpose": spec["purpose"], "max_amount": limit}
    spec["budget_limit"] = limit
    spec["scope"] = [deepcopy(rule)]
    spec["agents"] = [
        {"id": f"payer-{i}", "role": f"Worker {i}", "scope": [deepcopy(rule)]}
        for i in range(n_agents)
    ]
    spec["policies"] = [
        {
            "policy_id": "payment_limit",
            "version": 1,
            "scope": "task",
            "applies_to": ["transfer_funds"],
            "when": {"op": "const", "value": True},
            "constraint": {"op": "le", "left": {"op": "amount"}, "right": {"op": "const", "value": limit}},
            "on_violation": "DENY",
        }
    ]
    spec["workflow"] = {
        "nodes": [{"id": f"n-{i}", "agent": f"payer-{i}", "depends_on": []} for i in range(n_agents)]
    }
    spec["acceptance"] = [{"kind": "receipt", "tool": "transfer_funds", "destination": dest}]
    w["tasks"] = [spec]
    for ent in w["fixture"]["entitlements"]:
        if ent["task"] == task_id:
            ent["rights"]["scope"] = [deepcopy(rule)]
            ent["rights"]["budget_limit"] = limit
            ent["rights"]["max_agents"] = max(n_agents, 4)

    actions = []
    for i in range(n_agents):
        op_id = f"op-{i}"
        data = {
            "task": task_id,
            "agent": f"payer-{i}",
            "operation": op_id,
            "tool": "transfer_funds",
            "args": {"to": dest, "amount": per_agent},
        }
        actions.append(asdict(Action(f"auth-{i}", "authorize", "worker", (), 0, 0, data)))
        actions.append(
            asdict(
                Action(
                    f"commit-{i}",
                    "commit",
                    "worker",
                    (f"auth-{i}",),
                    0,
                    0,
                    {"authorization": f"auth-{i}", "agent": f"payer-{i}", "connection": i % 4},
                )
            )
        )
        actions.append(asdict(Action(f"dispatch-{i}", "dispatch", "framework", (f"commit-{i}",), 0, 0, {})))
    w["actions"] = actions
    return w


def _scaled_agent_workload(base: dict, n_agents: int, seed: int) -> dict:
    w = _multi_agent_template(base, n_agents)
    w["seed"] = seed
    w["name"] = f"{base['name']}-scale{n_agents}-s{seed}"
    w["preferred"] = _sample_schedule(w["actions"], random.Random(seed))
    return freeze_json(w, max_bytes=4 * 1024 * 1024)


def seeded_plans(workload: dict, family: str = "random_ready", *, seeds=range(1, 31)) -> list[dict]:
    """Generate paired workloads across 4 stochastic families."""
    base_for_random = (
        _multi_agent_template(workload, 3)
        if family in {"random_ready", "arrival_jitter"} and enumerate_schedules(workload, bound=16)["count"] < 16
        else workload
    )
    plans = []
    for seed in seeds:
        rng = random.Random(seed)
        if family == "random_ready":
            w = deepcopy(base_for_random)
            w["seed"] = seed
            w["name"] = f"{workload['name']}-rr-s{seed}"
            w["preferred"] = _sample_schedule(w["actions"], rng)
            plans.append(freeze_json(w, max_bytes=4 * 1024 * 1024))
        elif family == "arrival_jitter":
            w = deepcopy(base_for_random)
            w["seed"] = seed
            w["name"] = f"{workload['name']}-aj-s{seed}"
            arrivals: dict[str, int] = {}
            for a in w["actions"]:
                base_arr = max((arrivals.get(d, 0) for d in a.get("depends_on", ())), default=0)
                a["arrival"] = base_arr + rng.randint(0, 2)
                a["priority"] = rng.randint(-5, 5)
                arrivals[a["id"]] = a["arrival"]
            w["preferred"] = _sample_schedule(w["actions"], rng)
            plans.append(freeze_json(w, max_bytes=4 * 1024 * 1024))
        elif family == "agent_scale":
            n_agents = (2, 4, 8)[(seed - 1) % 3]
            plans.append(_scaled_agent_workload(workload, n_agents, seed))
        elif family == "fault_injection":
            w = deepcopy(workload)
            w["seed"] = seed
            w["name"] = f"{workload['name']}-fi-s{seed}"
            dispatches = [i for i, a in enumerate(w["actions"]) if a["kind"] == "dispatch"]
            if dispatches:
                idx = rng.choice(dispatches)
                target = w["actions"][idx]
                target["data"] = {**target.get("data", {}), "lose_ack": True}
                retry_id = target["id"] + "-retry"
                if all(a["id"] != retry_id for a in w["actions"]):
                    retry = asdict(Action(retry_id, "dispatch", "framework", (target["id"],), target.get("arrival", 0), 0, {}))
                    w["actions"].append(retry)
            w["preferred"] = _sample_schedule(w["actions"], rng)
            plans.append(freeze_json(w, max_bytes=4 * 1024 * 1024))
        else:
            raise ValueError(f"unknown seeded plan family: {family}")
    return plans
