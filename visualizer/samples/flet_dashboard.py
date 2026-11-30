import json
import os
import math
import yaml
import networkx as nx
import flet as ft
import flet.canvas as cv
from algorithms.coloring.dsatur import DSATURDynamicColoring
from algorithms.coloring.greedy_coloring import GreedyColoring
from core.graph_model import SpatialGraphModel
from core.simulation_runner import SimulationRunner

YAML_PATH = "cases/scenarios/case_21_anjing_galak.yaml"
GREEDY_JSON_PATH = "output/hasil_greedy.json"
DSATUR_JSON_PATH = "output/hasil_dsatur.json"

SLOT_PALETTE = [
    "#2563EB",  # Slot 0 - Biru
    "#16A34A",  # Slot 1 - Hijau
    "#D97706",  # Slot 2 - Oranye
    "#9333EA",  # Slot 3 - Ungu
    "#0891B2",  # Slot 4 - Cyan
]

SLOT_NAMES = [
    "Slot 0 (Gelombang 1)",
    "Slot 1 (Gelombang 2)",
    "Slot 2 (Gelombang 3)",
    "Slot 3 (Gelombang 4)",
    "Slot 4 (Gelombang 5)",
]


def _extract_raw_trace(solver, fallback_json_path: str):
    """Mengambil raw_quantitative_trace dari solver atau fallback ke file JSON hasil run."""
    # 1. Coba berbagai atribut standar pada BaseGraphAlgorithm / ExecutionTracer
    for attr in ("tracer", "logger", "_tracer", "_logger"):
        obj = getattr(solver, attr, None)
        if obj is not None:
            if hasattr(obj, "to_dict") and callable(obj.to_dict):
                data = obj.to_dict()
                if isinstance(data, dict) and data.get("raw_quantitative_trace"):
                    return data["raw_quantitative_trace"]
                if isinstance(data, list) and data:
                    return data
            for sub_attr in ("steps", "entries", "records", "_steps", "_entries", "trace"):
                val = getattr(obj, sub_attr, None)
                if val:
                    out = []
                    for i, item in enumerate(val, start=1):
                        if isinstance(item, dict):
                            out.append({
                                "step": item.get("step", i),
                                "event_type": item.get("event_type", ""),
                                "mutations": item.get("mutations") or item.get("state_mutations") or {},
                            })
                        else:
                            out.append({
                                "step": getattr(item, "step", i),
                                "event_type": getattr(item, "event_type", ""),
                                "mutations": getattr(item, "state_mutations", None) or getattr(item, "mutations", {}),
                            })
                    if out:
                        return out

    # 2. Fallback langsung ke output JSON hasil simulasi
    if os.path.exists(fallback_json_path):
        with open(fallback_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("raw_quantitative_trace", [])
    return []


def load_all_simulation_data():
    with open(YAML_PATH, "r", encoding="utf-8") as f:
        raw_yaml = yaml.safe_load(f)

    nodes_list = raw_yaml["nodes"]
    edges_list = raw_yaml["edges"]
    execution_plan = raw_yaml["execution_plan"]
    metadata = {
        "case_id": raw_yaml.get("case_id", ""),
        "title": raw_yaml.get("title", ""),
        "description": raw_yaml.get("description", ""),
    }

    # Adjacency list & info node untuk inspeksi interaktif
    adj = {n["id"]: [] for n in nodes_list}
    for e in edges_list:
        u, v = e["from"], e["to"]
        if v not in adj[u]:
            adj[u].append(v)
        if u not in adj[v]:
            adj[v].append(u)
    for k in adj:
        adj[k].sort()

    def build_nx_graph():
        g = nx.DiGraph()
        for n in nodes_list:
            g.add_node(n["id"], label=n.get("label", ""), pos=tuple(n["pos"]))
        for e in edges_list:
            g.add_edge(
                e["from"],
                e["to"],
                weight=float(e.get("weight", 1.0)),
                capacity=float(e.get("capacity", 10.0)),
            )
        return g

    def run_single(algo_cls, fallback_path: str):
        model = SpatialGraphModel(build_nx_graph())
        solver = algo_cls(model)
        runner = SimulationRunner(solver, execution_plan, metadata)
        sim_res = runner.execute()
        raw_trace = _extract_raw_trace(solver, fallback_path)

        # Rekonstruksi state pada setiap step untuk Step-by-Step Scrubber!
        step_states = []
        current_colors = {}
        current_path = list(sim_res.initial_path)
        active_conflicts = set()
        reroute_cursor = 0

        for idx, item in enumerate(raw_trace):
            ev = item.get("event_type", "")
            mut = item.get("mutations", {})

            if ev in ("INITIALIZATION", "INITIALIZATION_DSATUR"):
                current_colors = {}
                c_nodes = mut.get("conflict_nodes", [])
                if c_nodes:
                    active_conflicts.update(int(x) for x in c_nodes)
            elif ev in ("ASSIGN_COLOR", "DSATUR_ASSIGN_COLOR"):
                cmap = mut.get("color_map", {})
                if cmap:
                    current_colors = {int(k): int(v) for k, v in cmap.items()}
                else:
                    n_id = mut.get("node", mut.get("selected_node"))
                    slot = mut.get("assigned_slot")
                    if n_id is not None and slot is not None:
                        current_colors[int(n_id)] = int(slot)
            elif ev == "COLORING_COMPLETE":
                cmap = mut.get("color_assignment", {})
                if cmap:
                    current_colors = {int(k): int(v) for k, v in cmap.items()}
                if mut.get("evacuation_path"):
                    current_path = list(mut["evacuation_path"])
            elif ev == "CONFLICT_DETECTED_FULL_RESET":
                trig = mut.get("trigger_node")
                if trig is not None:
                    active_conflicts.add(int(trig))
                if reroute_cursor < len(sim_res.reroutes):
                    current_path = list(sim_res.reroutes[reroute_cursor].path)
                    reroute_cursor += 1
            elif ev == "LOCAL_REPAIR_CONFLICT":
                trig = mut.get("repaired_node")
                if trig is not None:
                    active_conflicts.add(int(trig))
                cmap = mut.get("color_map", {})
                if cmap:
                    current_colors = {int(k): int(v) for k, v in cmap.items()}
                if reroute_cursor < len(sim_res.reroutes):
                    current_path = list(sim_res.reroutes[reroute_cursor].path)
                    reroute_cursor += 1

            step_states.append({
                "step": item.get("step", idx + 1),
                "event_type": ev,
                "mutations": mut,
                "colors": current_colors.copy(),
                "path": list(current_path),
                "conflicts": set(active_conflicts),
            })

        # Tentukan indeks step untuk 3 tahap utama (Normal, Event 1, Event 2)
        stage_indices = [0, len(step_states) - 1, len(step_states) - 1]
        if algo_cls is GreedyColoring:
            completes = [i for i, s in enumerate(step_states) if s["event_type"] == "COLORING_COMPLETE"]
            if len(completes) >= 3:
                stage_indices = [completes[0], completes[1], completes[2]]
        else:
            completes = [i for i, s in enumerate(step_states) if s["event_type"] == "COLORING_COMPLETE"]
            repairs = [i for i, s in enumerate(step_states) if s["event_type"] == "LOCAL_REPAIR_CONFLICT"]
            if completes and len(repairs) >= 2:
                stage_indices = [completes[0], repairs[0], repairs[1]]

        total_ms = sim_res.initial_elapsed_ms + sum(r.elapsed_ms for r in sim_res.reroutes)
        return {
            "name": sim_res.algorithm_name,
            "total_steps": len(step_states),
            "total_ms": round(total_ms, 3),
            "step_states": step_states,
            "stage_indices": stage_indices,
        }

    greedy_data = run_single(GreedyColoring, GREEDY_JSON_PATH)
    dsatur_data = run_single(DSATURDynamicColoring, DSATUR_JSON_PATH)
    return nodes_list, edges_list, adj, greedy_data, dsatur_data


def _short_label(full_label: str) -> str:
    """Mempersingkat nama node agar pas di kanvas tanpa kehilangan makna lokasi."""
    cleaned = full_label.split("(")[0].strip()
    if len(cleaned) <= 24:
        return cleaned
    return cleaned[:22] + ".."

if __name__ == "__main__":
    ft.run(main)