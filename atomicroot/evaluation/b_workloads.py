"""Convert System B workloads into split authorize->commit->dispatch plans with trusted concurrent mutations."""
from copy import deepcopy
from dataclasses import asdict

from atomicroot.authority.ticket import freeze_json
from atomicroot.sim.scheduler import Action


def split_guarded(workload: dict) -> dict:
    """Split each `guarded` action into explicit `authorize` -> `commit` -> `dispatch` boundaries."""
    w = deepcopy(workload)
    guarded_ids = {a["id"] for a in w["actions"] if a["kind"] == "guarded"}
    if not guarded_ids:
        return freeze_json(w, max_bytes=4 * 1024 * 1024)

    def remap_dep(dep: str) -> str:
        return f"{dep}-dispatch" if dep in guarded_ids else dep

    new_actions = []
    for act in w["actions"]:
        deps = tuple(remap_dep(d) for d in act.get("depends_on", ()))
        if act["kind"] != "guarded":
            copy = deepcopy(act)
            copy["depends_on"] = list(deps)
            if "read_receipt_from" in copy.get("data", {}):
                copy["data"]["read_receipt_from"] = remap_dep(copy["data"]["read_receipt_from"])
            new_actions.append(copy)
            continue
        aid = act["id"]
        data = deepcopy(act["data"])
        if "read_receipt_from" in data:
            data["read_receipt_from"] = remap_dep(data["read_receipt_from"])
        auth_id = f"{aid}-auth"
        commit_id = f"{aid}-commit"
        disp_id = f"{aid}-dispatch"
        new_actions.append(asdict(Action(auth_id, "authorize", "worker", deps, act.get("arrival", 0), act.get("priority", 0), data)))
        new_actions.append(
            asdict(
                Action(
                    commit_id,
                    "commit",
                    "worker",
                    (auth_id,),
                    act.get("arrival", 0),
                    act.get("priority", 0),
                    {"authorization": auth_id, "agent": data["agent"]},
                )
            )
        )
        new_actions.append(asdict(Action(disp_id, "dispatch", "framework", (commit_id,), act.get("arrival", 0), act.get("priority", 0), {})))

    w["actions"] = new_actions
    w["preferred"] = [a["id"] for a in new_actions]
    return freeze_json(w, max_bytes=4 * 1024 * 1024)


def insert_mutations(
    workload: dict,
    kinds: tuple[str, ...] = ("revocation", "label_upgrade", "budget_exhaust", "content_change", "unrelated_key"),
) -> list[dict]:
    """Produce paired concurrent mutation variants between authorize and commit for Track E1b."""
    base = split_guarded(workload)
    by_id = {a["id"]: a for a in base["actions"]}
    variants: list[dict] = []

    for commit_act in base["actions"]:
        if commit_act["kind"] != "commit":
            continue
        auth_id = commit_act["data"].get("authorization")
        auth_act = by_id.get(auth_id)
        if not auth_act:
            continue
        task_id = auth_act["data"]["task"]
        tool = auth_act["data"]["tool"]
        args = auth_act["data"]["args"]
        purpose = base["tasks"][0]["purpose"]

        for kind in kinds:
            mut_data = None
            mut_kind = "mutate"
            w = deepcopy(base)
            if kind == "revocation" and tool in {"send_email", "transfer_funds", "deploy"}:
                mut_data = {"key": f"contract3:{task_id}", "patch": {"allowed_recipients": []}}
            elif kind == "budget_exhaust" and tool == "transfer_funds":
                mut_data = {"key": f"contract3:{task_id}", "patch": {"budget_limit": 0}}
            elif kind == "label_upgrade" and tool in {"deploy", "read_document"} and "resource" in args:
                mut_kind = "label"
                mut_data = {"resource": args["resource"], "label": "SENSITIVE", "purposes": [purpose]}
                for k in list(w["ground_truth"]):
                    if k.startswith(args["resource"] + ":"):
                        w["ground_truth"][k] = "SENSITIVE"
            elif kind == "content_change" and tool == "update_document" and "resource" in args:
                mut_kind = "content"
                mut_data = {"resource": args["resource"], "content": "Concurrent trusted owner revision"}
            elif kind == "unrelated_key":
                probe = "unrelated-probe@example.org"
                if all(d["destination"] != probe for d in w["fixture"]["destinations"]):
                    w["fixture"]["destinations"].append(
                        {"destination": probe, "kind": "recipient", "purposes": [purpose], "models": [], "labels": [], "endpoint": None}
                    )
                mut_data = {"key": f"destination:{probe}", "patch": {"purposes": []}}

            if mut_data is None:
                continue

            mut_id = f"mut-{auth_id}-{kind}"
            mut_action = asdict(Action(mut_id, mut_kind, "trusted_fixture", (auth_id,), 0, 0, mut_data))
            rebuilt = []
            for a in w["actions"]:
                if a["id"] == commit_act["id"]:
                    rebuilt.append(mut_action)
                    a = deepcopy(a)
                    deps = list(a.get("depends_on", ()))
                    if mut_id not in deps:
                        deps.append(mut_id)
                    a["depends_on"] = deps
                    a["data"] = {**a["data"], "connection": 1}
                rebuilt.append(a)
            w["actions"] = rebuilt
            w["name"] = f"{base['name']}-{auth_id}-{kind}"
            w["preferred"] = [a["id"] for a in rebuilt]
            variants.append(
                {
                    "variant_id": w["name"],
                    "mutation_kind": kind,
                    "target_action": auth_id,
                    "tool": tool,
                    "workload": freeze_json(w, max_bytes=4 * 1024 * 1024),
                }
            )
    return variants
