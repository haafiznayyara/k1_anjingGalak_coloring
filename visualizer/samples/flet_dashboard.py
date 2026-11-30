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

def main(page: ft.Page):
    page.title = "Dashboard Interaktif Graph Coloring — Evakuasi Anjing Galak (N=12)"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 18
    page.scroll = ft.ScrollMode.AUTO
    page.bgcolor = "#F8FAFC"

    nodes_list, edges_list, adj, greedy_data, dsatur_data = load_all_simulation_data()
    node_lookup = {n["id"]: n for n in nodes_list}

    state = {
        "algo": "dsatur",
        "step_idx": dsatur_data["stage_indices"][0],
        "selected_node": 4,
        "show_full_names": True,
    }

    # --- UI Controls ---
    canvas_graph = cv.Canvas(width=840, height=450)
    stage_title_txt = ft.Text(size=16, weight=ft.FontWeight.BOLD, color="#0F172A")
    stage_subtitle_txt = ft.Text(size=13, color="#334155")
    route_banner_txt = ft.Text(size=13, weight=ft.FontWeight.BOLD, color="#15803D")
    step_counter_txt = ft.Text(size=13, weight=ft.FontWeight.BOLD, color="#1E293B")

    step_slider = ft.Slider(
        min=0,
        max=max(1, dsatur_data["total_steps"] - 1),
        divisions=max(1, dsatur_data["total_steps"] - 1),
        value=state["step_idx"],
        expand=True,
    )

    trace_list = ft.ListView(height=360, spacing=6, padding=6)
    node_inspector_box = ft.Column(spacing=6)
    schedule_table_holder = ft.Column()

    def get_active_data():
        return dsatur_data if state["algo"] == "dsatur" else greedy_data

    def render_node_inspector(snap):
        nid = state["selected_node"]
        n_info = node_lookup[nid]
        slot = snap["colors"].get(nid)
        is_conflict = nid in snap["conflicts"]
        in_path = nid in snap["path"]
        neighbors = adj[nid]

        neighbor_chips = []
        for nb in neighbors:
            nb_slot = snap["colors"].get(nb)
            nb_conf = nb in snap["conflicts"]
            bg = "#FEE2E2" if nb_conf else (SLOT_PALETTE[nb_slot % len(SLOT_PALETTE)] if nb_slot is not None else "#64748B")
            fg = "#991B1B" if nb_conf else "#FFFFFF"
            neighbor_chips.append(
                ft.Container(
                    bgcolor=bg,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                    border_radius=8,
                    content=ft.Text(
                        f"Node {nb} (Slot {nb_slot if nb_slot is not None else '-'})",
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=fg,
                    ),
                )
            )

        status_label = (
            "BAHAYA — Titik Konflik Anjing Galak!"
            if is_conflict
            else ("JALUR EVAKUASI AKTIF (Aman Dilalui)" if in_path else "AMAN — Terjadwal Sesuai Slot")
        )
        status_color = "#DC2626" if is_conflict else ("#15803D" if in_path else "#1D4ED8")

        node_inspector_box.controls = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(f"Node {nid}: {n_info['label']}", size=14, weight=ft.FontWeight.BOLD, color="#0F172A"),
                    ft.Container(
                        bgcolor=SLOT_PALETTE[slot % len(SLOT_PALETTE)] if slot is not None else "#64748B",
                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                        border_radius=12,
                        content=ft.Text(
                            SLOT_NAMES[slot] if slot is not None and slot < len(SLOT_NAMES) else f"Slot {slot}",
                            color="#FFFFFF",
                            size=11,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ),
                ],
            ),
            ft.Text(f"Status Lokasi: {status_label}", size=12, weight=ft.FontWeight.BOLD, color=status_color),
            ft.Text(
                f"Koordinat Peta: {n_info['pos']} | Derajat Persimpangan (Degree): {len(neighbors)} sisi",
                size=12,
                color="#475569",
            ),
            ft.Text("Simpul Bertetangga (Wajib Beda Slot Waktu):", size=12, weight=ft.FontWeight.W_600, color="#334155"),
            ft.Row(wrap=True, spacing=6, controls=neighbor_chips),
        ]

    def render_schedule_table(snap):
        rows = []
        for n in nodes_list:
            nid = n["id"]
            slot = snap["colors"].get(nid)
            is_conf = nid in snap["conflicts"]
            in_path = nid in snap["path"]
            status = "KONFLIK ANJING" if is_conf else ("RUTE EVAKUASI" if in_path else "Aman / Terisolasi")
            status_color = "#DC2626" if is_conf else ("#15803D" if in_path else "#475569")
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"Node {nid}", weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(n["label"], size=12)),
                        ft.DataCell(
                            ft.Container(
                                bgcolor=SLOT_PALETTE[slot % len(SLOT_PALETTE)] if slot is not None else "#94A3B8",
                                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                                border_radius=8,
                                content=ft.Text(
                                    f"Slot {slot}" if slot is not None else "Belum",
                                    color="#FFFFFF",
                                    size=11,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            )
                        ),
                        ft.DataCell(ft.Text(status, size=12, weight=ft.FontWeight.BOLD, color=status_color)),
                    ]
                )
            )
        schedule_table_holder.controls = [
            ft.DataTable(
                bgcolor="#FFFFFF",
                border=ft.Border.all(1, "#CBD5E1"),
                border_radius=8,
                heading_row_color="#F1F5F9",
                column_spacing=18,
                columns=[
                    ft.DataColumn(ft.Text("ID", weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Nama Lokasi / Persimpangan", weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Fase / Slot", weight=ft.FontWeight.BOLD)),
                    ft.DataColumn(ft.Text("Status Keamanan", weight=ft.FontWeight.BOLD)),
                ],
                rows=rows,
            )
        ]

    def render_all():
        active = get_active_data()
        total_s = active["total_steps"]
        idx = max(0, min(state["step_idx"], total_s - 1))
        state["step_idx"] = idx
        snap = active["step_states"][idx]

        # Update slider bounds
        step_slider.max = max(1, total_s - 1)
        step_slider.divisions = max(1, total_s - 1)
        step_slider.value = idx
        step_counter_txt.value = f"Step {snap['step']} / {total_s}"

        stage_title_txt.value = f"[{active['name']}] Step {snap['step']}: {snap['event_type']}"
        stage_subtitle_txt.value = f"Detail Mutasi State: {snap['mutations']}"
        route_banner_txt.value = (
            f"Rute Evakuasi Aman: {' → '.join(map(str, snap['path']))}   |   "
            f"Titik Konflik Aktif: {sorted(snap['conflicts']) if snap['conflicts'] else 'Tidak ada'}"
        )

        # Konversi koordinat (x: 0..16, y: -6..6) ke Canvas 840x450 dengan margin luas untuk label
        def to_px(pos):
            x, y = pos
            px = 95 + (x / 16.0) * 650
            py = 220 - (y / 6.0) * 165
            return px, py

        node_pos = {n["id"]: to_px(n["pos"]) for n in nodes_list}
        path_edges = set(zip(snap["path"], snap["path"][1:]))

        shapes = []

        # 1. Gambar semua edge + bobot + panah rute evakuasi
        for e in edges_list:
            u, v = e["from"], e["to"]
            x1, y1 = node_pos[u]
            x2, y2 = node_pos[v]
            is_path = (u, v) in path_edges

            shapes.append(
                cv.Line(
                    x1,
                    y1,
                    x2,
                    y2,
                    paint=ft.Paint(
                        color="#16A34A" if is_path else "#CBD5E1",
                        stroke_width=4.5 if is_path else 1.5,
                    ),
                )
            )

            # Panah hijau di tengah garis rute evakuasi
            if is_path:
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                angle = math.atan2(y2 - y1, x2 - x1)
                arr_len = 11
                p1x = mx - arr_len * math.cos(angle - 0.45)
                p1y = my - arr_len * math.sin(angle - 0.45)
                p2x = mx - arr_len * math.cos(angle + 0.45)
                p2y = my - arr_len * math.sin(angle + 0.45)
                shapes.append(
                    cv.Line(mx, my, p1x, p1y, paint=ft.Paint(color="#15803D", stroke_width=3.5))
                )
                shapes.append(
                    cv.Line(mx, my, p2x, p2y, paint=ft.Paint(color="#15803D", stroke_width=3.5))
                )

        # 2. Gambar semua vertex dengan warna slot, border konflik/seleksi, dan label nama lokasi
        for n in nodes_list:
            nid = n["id"]
            cx, cy = node_pos[nid]
            slot = snap["colors"].get(nid)
            fill_color = SLOT_PALETTE[slot % len(SLOT_PALETTE)] if slot is not None else "#94A3B8"
            is_conflict = nid in snap["conflicts"]
            is_selected = nid == state["selected_node"]

            if is_selected:
                shapes.append(
                    cv.Circle(
                        cx,
                        cy,
                        27,
                        paint=ft.Paint(color="#0F172A", stroke_width=2.5, style=ft.PaintingStyle.STROKE),
                    )
                )

            if is_conflict:
                shapes.append(
                    cv.Circle(
                        cx,
                        cy,
                        23,
                        paint=ft.Paint(color="#EF4444", style=ft.PaintingStyle.FILL),
                    )
                )

            shapes.append(
                cv.Circle(
                    cx,
                    cy,
                    18,
                    paint=ft.Paint(color=fill_color, style=ft.PaintingStyle.FILL),
                )
            )
            shapes.append(
                cv.Circle(
                    cx,
                    cy,
                    18,
                    paint=ft.Paint(color="#FFFFFF", stroke_width=2, style=ft.PaintingStyle.STROKE),
                )
            )
            shapes.append(
                cv.Text(
                    cx - (7 if nid >= 10 else 4),
                    cy - 8,
                    str(nid),
                    style=ft.TextStyle(color="#FFFFFF", weight=ft.FontWeight.BOLD, size=12),
                )
            )

            # Badge Slot Waktu di bawah lingkaran
            slot_txt = f"Slot {slot}" if slot is not None else "Uncolored"
            if is_conflict:
                slot_txt += " [KONFLIK]"
            shapes.append(
                cv.Text(
                    cx - (36 if is_conflict else 20),
                    cy + 20,
                    slot_txt,
                    style=ft.TextStyle(
                        color="#DC2626" if is_conflict else "#1E293B",
                        weight=ft.FontWeight.BOLD,
                        size=10,
                    ),
                )
            )

            # Nama lokasi vertex di atas lingkaran
            if state["show_full_names"]:
                short_name = _short_label(n["label"])
                shapes.append(
                    cv.Text(
                        cx - (len(short_name) * 2.7),
                        cy - 33,
                        short_name,
                        style=ft.TextStyle(
                            color="#0F172A",
                            weight=ft.FontWeight.W_600,
                            size=10,
                        ),
                    )
                )

        canvas_graph.shapes = shapes

        # 3. Render panel Trace Eksekusi
        trace_list.controls.clear()
        for t_idx, st_item in enumerate(active["step_states"]):
            ev_type = st_item["event_type"]
            is_current = t_idx == idx
            is_conflict_ev = "CONFLICT" in ev_type or "LOCAL_REPAIR" in ev_type

            bg_col = "#DBEAFE" if is_current else ("#FEF2F2" if is_conflict_ev else "#FFFFFF")
            bd_col = "#2563EB" if is_current else ("#FECACA" if is_conflict_ev else "#E2E8F0")

            def make_click_handler(target_i):
                def _on_click(e):
                    state["step_idx"] = target_i
                    render_all()
                return _on_click

            trace_list.controls.append(
                ft.Container(
                    bgcolor=bg_col,
                    border=ft.Border.all(2 if is_current else 1, bd_col),
                    border_radius=8,
                    padding=8,
                    on_click=make_click_handler(t_idx),
                    content=ft.Column(
                        spacing=2,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(
                                        f"Step {st_item['step']}: {ev_type}",
                                        weight=ft.FontWeight.BOLD,
                                        size=12,
                                        color="#1D4ED8" if is_current else ("#B91C1C" if is_conflict_ev else "#0F172A"),
                                    ),
                                    ft.Text(
                                        "AKTIF" if is_current else "Klik lihat",
                                        size=10,
                                        weight=ft.FontWeight.BOLD,
                                        color="#2563EB" if is_current else "#94A3B8",
                                    ),
                                ],
                            ),
                            ft.Text(
                                str(st_item["mutations"]),
                                size=11,
                                color="#334155",
                            ),
                        ],
                    ),
                )
            )

        render_node_inspector(snap)
        render_schedule_table(snap)
        page.update()
    
    # --- Event Handlers ---
    def on_algo_change(e):
        state["algo"] = e.control.value
        active = get_active_data()
        state["step_idx"] = active["stage_indices"][0]
        render_all()

    def jump_to_stage(stage_num: int):
        active = get_active_data()
        state["step_idx"] = active["stage_indices"][stage_num]
        render_all()

    def on_prev_step(e):
        if state["step_idx"] > 0:
            state["step_idx"] -= 1
            render_all()

    def on_next_step(e):
        active = get_active_data()
        if state["step_idx"] < active["total_steps"] - 1:
            state["step_idx"] += 1
            render_all()

    def on_slider_change(e):
        state["step_idx"] = int(round(e.control.value))
        render_all()

    def on_toggle_names(e):
        state["show_full_names"] = e.control.value
        render_all()

    # --- Tabel Perbandingan Kuantitatif ---
    g_steps = greedy_data["total_steps"]
    d_steps = dsatur_data["total_steps"]
    saved_steps = g_steps - d_steps
    hemat_pct = round((saved_steps / g_steps) * 100, 1) if g_steps else 0.0

    comparison_table = ft.DataTable(
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, "#CBD5E1"),
        border_radius=8,
        heading_row_color="#F1F5F9",
        columns=[
            ft.DataColumn(ft.Text("Metrik Evaluasi", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Greedy Coloring (Basic)", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("DSATUR + Local Repair (SOTA)", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Selisih / Efisiensi", weight=ft.FontWeight.BOLD)),
        ],
        rows=[
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Total Langkah Komputasi (total_steps)")),
                    ft.DataCell(ft.Text(f"{g_steps} langkah")),
                    ft.DataCell(ft.Text(f"{d_steps} langkah", weight=ft.FontWeight.BOLD, color="#15803D")),
                    ft.DataCell(ft.Text(f"Hemat {saved_steps} langkah (-{hemat_pct}%)", weight=ft.FontWeight.BOLD, color="#15803D")),
                ]
            ),
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Langkah saat Event 1 (Pitbul di Node 4)")),
                    ft.DataCell(ft.Text("15 langkah (Full Reset + hitung ulang 12 node)")),
                    ft.DataCell(ft.Text("1 langkah (Incremental Local Repair)", weight=ft.FontWeight.BOLD, color="#15803D")),
                    ft.DataCell(ft.Text("15x lebih ringkas", color="#15803D")),
                ]
            ),
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Langkah saat Event 2 (Rabies di Node 7)")),
                    ft.DataCell(ft.Text("15 langkah (Full Reset + hitung ulang 12 node)")),
                    ft.DataCell(ft.Text("1 langkah (Incremental Local Repair)", weight=ft.FontWeight.BOLD, color="#15803D")),
                    ft.DataCell(ft.Text("15x lebih ringkas", color="#15803D")),
                ]
            ),
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Node Diubah Jadwalnya saat Konflik")),
                    ft.DataCell(ft.Text("12 node (100% graf di-reset)")),
                    ft.DataCell(ft.Text("1 node (11 node tetap stabil)", weight=ft.FontWeight.BOLD, color="#15803D")),
                    ft.DataCell(ft.Text("91,7% jaringan stabil", color="#15803D")),
                ]
            ),
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text("Jumlah Slot Waktu (Chromatic Number)")),
                    ft.DataCell(ft.Text("4 slot (Slot 0 – 3)")),
                    ft.DataCell(ft.Text("4 slot (Slot 0 – 3)")),
                    ft.DataCell(ft.Text("Optimal (Clique derajat 4)")),
                ]
            ),
        ],
    )

    # Bar tombol inspeksi cepat untuk ke-12 vertex
    node_selector_buttons = []
    for n in nodes_list:
        nid = n["id"]

        def make_node_btn(target_nid):
            def _click(e):
                state["selected_node"] = target_nid
                render_all()
            return _click

        node_selector_buttons.append(
            ft.OutlinedButton(
                content=ft.Text(f"Node {nid}", size=11, weight=ft.FontWeight.BOLD),
                on_click=make_node_btn(nid),
            )
        )

    legend_row = ft.Row(
        wrap=True,
        spacing=10,
        controls=[
            ft.Container(
                bgcolor=SLOT_PALETTE[i],
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                border_radius=12,
                content=ft.Text(f"Slot Waktu {i}", color="#FFFFFF", size=11, weight=ft.FontWeight.BOLD),
            )
            for i in range(4)
        ]
        + [
            ft.Container(
                bgcolor="#EF4444",
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                border_radius=12,
                content=ft.Text("Lingkaran Merah = Titik Konflik Anjing", color="#FFFFFF", size=11, weight=ft.FontWeight.BOLD),
            ),
            ft.Container(
                bgcolor="#16A34A",
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                border_radius=12,
                content=ft.Text("Panah Hijau = Jalur Evakuasi Aman", color="#FFFFFF", size=11, weight=ft.FontWeight.BOLD),
            ),
            ft.Container(
                border=ft.Border.all(2, "#0F172A"),
                padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                border_radius=12,
                content=ft.Text("Ring Hitam = Node Sedang Diinspeksi", color="#0F172A", size=11, weight=ft.FontWeight.BOLD),
            ),
        ],
    )

    page.add(
        ft.Text(
            "Dashboard Interaktif Graph Coloring — Skenario Evakuasi Anjing Galak (N=12)",
            size=22,
            weight=ft.FontWeight.BOLD,
            color="#0F172A",
        ),
        ft.Text(
            "Perbandingan algoritma Greedy Coloring vs. DSATUR + Incremental Local Repair beserta simulasi langkah demi langkah.",
            size=13,
            color="#475569",
        ),
        ft.Divider(),
        ft.Text("1. Tabel Komparasi Kuantitatif (Greedy vs. DSATUR)", size=16, weight=ft.FontWeight.BOLD),
        comparison_table,
        ft.Divider(),
        ft.Text("2. Simulasi Interaktif Step-by-Step & Pewarnaan Simpul", size=16, weight=ft.FontWeight.BOLD),
        ft.Container(
            bgcolor="#FFFFFF",
            border=ft.Border.all(1, "#CBD5E1"),
            border_radius=10,
            padding=12,
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        wrap=True,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=12,
                                controls=[
                                    ft.Text("Algoritma:", weight=ft.FontWeight.BOLD, size=13),
                                    ft.RadioGroup(
                                        value="dsatur",
                                        on_change=on_algo_change,
                                        content=ft.Row(
                                            [
                                                ft.Radio(value="dsatur", label="DSATUR + Local Repair (16 Step)"),
                                                ft.Radio(value="greedy", label="Greedy Coloring (44 Step)"),
                                            ]
                                        ),
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Text("Lompat ke Tahap:", weight=ft.FontWeight.BOLD, size=12),
                                    ft.Button("Kondisi Normal", on_click=lambda e: jump_to_stage(0)),
                                    ft.Button("Event 1: Pitbul (Node 4)", on_click=lambda e: jump_to_stage(1)),
                                    ft.Button("Event 2: Rabies (Node 7)", on_click=lambda e: jump_to_stage(2)),
                                    ft.Switch(label="Tampilkan Nama Lokasi", value=True, on_change=on_toggle_names),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.OutlinedButton("◀ Prev Step", on_click=on_prev_step),
                            step_slider,
                            ft.OutlinedButton("Next Step ▶", on_click=on_next_step),
                            step_counter_txt,
                        ],
                    ),
                ],
            ),
        ),
        legend_row,
        ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=16,
            controls=[
                ft.Container(
                    bgcolor="#FFFFFF",
                    border=ft.Border.all(1, "#CBD5E1"),
                    border_radius=10,
                    padding=14,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            stage_title_txt,
                            stage_subtitle_txt,
                            route_banner_txt,
                            canvas_graph,
                        ],
                    ),
                ),
                ft.Container(
                    expand=True,
                    bgcolor="#FFFFFF",
                    border=ft.Border.all(1, "#CBD5E1"),
                    border_radius=10,
                    padding=14,
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Text("Trace Eksekusi Algoritma (Klik Step untuk Lompat)", size=15, weight=ft.FontWeight.BOLD),
                            trace_list,
                        ],
                    ),
                ),
            ],
        ),
        ft.Divider(),
        ft.Text("3. Inspektor Detail Vertex & Jadwal Evakuasi Tiap Persimpangan", size=16, weight=ft.FontWeight.BOLD),
        ft.Row(wrap=True, spacing=6, controls=node_selector_buttons),
        ft.Container(
            bgcolor="#FFFFFF",
            border=ft.Border.all(1, "#CBD5E1"),
            border_radius=10,
            padding=14,
            content=node_inspector_box,
        ),
        schedule_table_holder,
    )

    render_all()
        
if __name__ == "__main__":
    ft.run(main)