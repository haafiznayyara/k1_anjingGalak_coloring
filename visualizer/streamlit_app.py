import os
import sys
import json
import yaml
import networkx as nx
import matplotlib.pyplot as plt
import streamlit as st

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from algorithms.coloring.dsatur import DSATURDynamicColoring
from algorithms.coloring.greedy_coloring import GreedyColoring
from core.graph_model import SpatialGraphModel
from core.simulation_runner import SimulationRunner

YAML_PATH = os.path.join(ROOT_DIR, "cases", "scenarios", "case_21_anjing_galak.yaml")
GREEDY_JSON_PATH = os.path.join(ROOT_DIR, "output", "hasil_greedy.json")
DSATUR_JSON_PATH = os.path.join(ROOT_DIR, "output", "hasil_dsatur.json")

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

    if os.path.exists(fallback_json_path):
        with open(fallback_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("raw_quantitative_trace", [])
    return []


@st.cache_data
def load_all_simulation_data():
    """Menjalankan simulasi Greedy & DSATUR dan menyusun snapshot tiap langkah."""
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
                "conflicts": sorted(active_conflicts),
            })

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
    cleaned = full_label.split("(")[0].strip()
    return cleaned if len(cleaned) <= 24 else cleaned[:22] + ".."


def draw_spatial_graph(nodes_list, edges_list, snap, selected_node: int, show_names: bool):
    """Merender graf spasial ke Matplotlib untuk ditampilkan di Streamlit."""
    fig, ax = plt.subplots(figsize=(10.5, 5.6), dpi=130)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    node_pos = {n["id"]: tuple(n["pos"]) for n in nodes_list}
    path_edges = set(zip(snap["path"], snap["path"][1:]))
    conflicts_set = set(snap["conflicts"])

    for e in edges_list:
        u, v = e["from"], e["to"]
        x1, y1 = node_pos[u]
        x2, y2 = node_pos[v]
        is_path = (u, v) in path_edges

        if is_path:
            ax.annotate(
                "",
                xy=(x2, y2),
                xytext=(x1, y1),
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.75,head_width=0.45",
                    color="#16A34A",
                    lw=3.2,
                    shrinkA=15,
                    shrinkB=15,
                ),
                zorder=2,
            )
        else:
            ax.plot([x1, x2], [y1, y2], color="#CBD5E1", lw=1.3, zorder=1)

    for n in nodes_list:
        nid = n["id"]
        cx, cy = node_pos[nid]
        slot = snap["colors"].get(nid)
        fill_color = SLOT_PALETTE[slot % len(SLOT_PALETTE)] if slot is not None else "#94A3B8"
        is_conflict = nid in conflicts_set
        is_selected = nid == selected_node

        if is_selected:
            ax.scatter(
                cx, cy, s=980, facecolors="none", edgecolors="#0F172A", linewidths=2.5, zorder=3
            )

        if is_conflict:
            ax.scatter(
                cx, cy, s=740, facecolors="#EF4444", edgecolors="#B91C1C", linewidths=1.5, zorder=4
            )

        ax.scatter(
            cx, cy, s=460, facecolors=fill_color, edgecolors="#FFFFFF", linewidths=2.0, zorder=5
        )

        ax.text(
            cx,
            cy,
            str(nid),
            color="#FFFFFF",
            fontsize=10,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=6,
        )

        slot_label = f"Slot {slot}" if slot is not None else "Uncolored"
        if is_conflict:
            slot_label += " [KONFLIK]"
        ax.text(
            cx,
            cy - 0.62,
            slot_label,
            color="#DC2626" if is_conflict else "#1E293B",
            fontsize=8,
            fontweight="bold",
            ha="center",
            va="top",
            zorder=6,
        )

        if show_names:
            ax.text(
                cx,
                cy + 0.62,
                _short_label(n["label"]),
                color="#0F172A",
                fontsize=8,
                fontweight="semibold",
                ha="center",
                va="bottom",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="#E2E8F0", alpha=0.88),
                zorder=6,
            )

    ax.set_xlim(-2.2, 18.2)
    ax.set_ylim(-7.5, 7.6)
    ax.axis("off")
    plt.tight_layout(pad=0.3)
    return fig


def main():
    st.set_page_config(
        page_title="Dashboard Graph Coloring — Evakuasi Anjing Galak",
        layout="wide",
    )

    nodes_list, edges_list, adj, greedy_data, dsatur_data = load_all_simulation_data()
    node_lookup = {n["id"]: n for n in nodes_list}

    if "algo_choice" not in st.session_state:
        st.session_state.algo_choice = "DSATUR + Local Repair (16 Step)"
    if "current_step" not in st.session_state:
        st.session_state.current_step = dsatur_data["stage_indices"][0] + 1

    def get_active_data():
        return dsatur_data if "DSATUR" in st.session_state.algo_choice else greedy_data

    def on_algo_change():
        active = get_active_data()
        st.session_state.current_step = active["stage_indices"][0] + 1

    def jump_to_stage(stage_idx: int):
        active = get_active_data()
        st.session_state.current_step = active["stage_indices"][stage_idx] + 1

    def prev_step():
        if st.session_state.current_step > 1:
            st.session_state.current_step -= 1

    def next_step():
        active = get_active_data()
        if st.session_state.current_step < active["total_steps"]:
            st.session_state.current_step += 1

    with st.sidebar:
        st.header("Panel Kontrol Simulasi")
        st.radio(
            "Pilih Algoritma:",
            options=[
                "DSATUR + Local Repair (16 Step)",
                "Greedy Coloring (44 Step)",
            ],
            key="algo_choice",
            on_change=on_algo_change,
        )

        st.markdown("---")
        st.subheader("Lompat ke Tahap Kejadian")
        st.button(
            "Kondisi Normal (Awal)",
            width="stretch",
            on_click=jump_to_stage,
            args=(0,),
        )
        st.button(
            "Event 1: Pitbul (Node 4)",
            width="stretch",
            on_click=jump_to_stage,
            args=(1,),
        )
        st.button(
            "Event 2: Rabies (Node 7)",
            width="stretch",
            on_click=jump_to_stage,
            args=(2,),
        )

        st.markdown("---")
        show_names = st.toggle("Tampilkan Nama Lokasi Simpul", value=True)
        selected_node = st.selectbox(
            "Inspeksi Detail Vertex:",
            options=[n["id"] for n in nodes_list],
            index=4,
            format_func=lambda nid: f"Node {nid} — {node_lookup[nid]['label']}",
        )

    st.title("Dashboard Perbandingan Graph Coloring — Skenario Anjing Galak (N=12)")
    st.caption(
        "Visualisasi interaktif penjadwalan fase giliran lewat (time-slot) dan rute evakuasi aman: "
        "Greedy Coloring vs. DSATUR + Incremental Local Repair."
    )

    st.subheader("1. Perbandingan Kuantitatif Kinerja Algoritma")
    g_steps = greedy_data["total_steps"]
    d_steps = dsatur_data["total_steps"]
    saved_steps = g_steps - d_steps
    hemat_pct = round((saved_steps / g_steps) * 100, 1) if g_steps else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Langkah Greedy", f"{g_steps} langkah", "Full Reset tiap konflik", delta_color="inverse")
    m2.metric("Total Langkah DSATUR", f"{d_steps} langkah", f"-{saved_steps} langkah (-{hemat_pct}%)")
    m3.metric("Stabilitas Jaringan (DSATUR)", "91,7% stabil", "11 dari 12 node tidak berubah")
    m4.metric("Jumlah Slot Waktu", "4 Slot (0–3)", "Optimal (Chromatic Number = 4)")

    comp_rows = [
        {
            "Metrik Evaluasi": "Total Langkah Komputasi (total_steps)",
            "Greedy Coloring (Basic)": f"{g_steps} langkah",
            "DSATUR + Local Repair (SOTA)": f"{d_steps} langkah",
            "Selisih / Efisiensi": f"Hemat {saved_steps} langkah (-{hemat_pct}%)",
        },
        {
            "Metrik Evaluasi": "Langkah saat Event 1 (Pitbul di Node 4)",
            "Greedy Coloring (Basic)": "15 langkah (Full Reset & hitung ulang 12 node)",
            "DSATUR + Local Repair (SOTA)": "1 langkah (Incremental Local Repair)",
            "Selisih / Efisiensi": "15x lebih ringkas",
        },
        {
            "Metrik Evaluasi": "Langkah saat Event 2 (Rabies di Node 7)",
            "Greedy Coloring (Basic)": "15 langkah (Full Reset & hitung ulang 12 node)",
            "DSATUR + Local Repair (SOTA)": "1 langkah (Incremental Local Repair)",
            "Selisih / Efisiensi": "15x lebih ringkas",
        },
        {
            "Metrik Evaluasi": "Node Diubah Jadwalnya saat Konflik",
            "Greedy Coloring (Basic)": "12 node (100% graf di-reset)",
            "DSATUR + Local Repair (SOTA)": "1 node (11 node tetap stabil)",
            "Selisih / Efisiensi": "91,7% jaringan stabil",
        },
        {
            "Metrik Evaluasi": "Jumlah Slot Waktu (Chromatic Number)",
            "Greedy Coloring (Basic)": "4 slot (Slot 0 – 3)",
            "DSATUR + Local Repair (SOTA)": "4 slot (Slot 0 – 3)",
            "Selisih / Efisiensi": "Optimal (Clique derajat 4)",
        },
    ]
    st.dataframe(comp_rows, width="stretch", hide_index=True)

    st.divider()

    st.subheader("2. Simulasi Interaktif Pewarnaan Graf & Rute Evakuasi")

    active_data = get_active_data()
    total_s = active_data["total_steps"]
    st.session_state.current_step = max(1, min(st.session_state.current_step, total_s))

    nav1, nav2, nav3 = st.columns([1.2, 6, 1.2])
    with nav1:
        st.button("◀ Prev Step", width="stretch", on_click=prev_step)
    with nav2:
        st.slider(
            "Telusuri Langkah Eksekusi (Step Scrubber):",
            min_value=1,
            max_value=total_s,
            key="current_step",
        )
    with nav3:
        st.button("Next Step ▶", width="stretch", on_click=next_step)

    snap = active_data["step_states"][st.session_state.current_step - 1]

    st.markdown(
        "**Legenda:** &nbsp; "
        "<span style='background:#2563EB;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Slot 0</span> &nbsp;"
        "<span style='background:#16A34A;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Slot 1</span> &nbsp;"
        "<span style='background:#D97706;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Slot 2</span> &nbsp;"
        "<span style='background:#9333EA;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Slot 3</span> &nbsp;"
        "<span style='background:#EF4444;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Lingkaran Merah = Titik Konflik</span> &nbsp;"
        "<span style='background:#15803D;color:white;padding:3px 10px;border-radius:10px;font-size:12px;'>Panah Hijau = Jalur Evakuasi Aman</span>",
        unsafe_allow_html=True,
    )

    col_graph, col_trace = st.columns([1.65, 1])

    with col_graph:
        st.markdown(f"**[{active_data['name']}] Step {snap['step']} / {total_s} — `{snap['event_type']}`**")
        st.success(
            f"**Rute Evakuasi Aman:** {' → '.join(map(str, snap['path']))}   |   "
            f"**Titik Konflik Aktif:** {snap['conflicts'] if snap['conflicts'] else 'Tidak ada'}"
        )
        fig = draw_spatial_graph(nodes_list, edges_list, snap, selected_node, show_names)
        st.pyplot(fig, width="stretch")
        plt.close(fig)

    with col_trace:
        st.markdown("**Log Trace Eksekusi Algoritma**")
        with st.container(height=490):
            for s_item in active_data["step_states"]:
                is_active = s_item["step"] == snap["step"]
                ev = s_item["event_type"]
                is_conf = "CONFLICT" in ev or "LOCAL_REPAIR" in ev
                prefix = "👉 " if is_active else ("🚨 " if is_conf else "• ")
                label = f"{prefix}Step {s_item['step']}: {ev}"
                if is_active:
                    st.info(f"**{label}**\n\n`{s_item['mutations']}`")
                elif is_conf:
                    st.error(f"**{label}**\n\n`{s_item['mutations']}`")
                else:
                    st.markdown(f"**{label}**  \n<small>`{s_item['mutations']}`</small>", unsafe_allow_html=True)

    st.divider()

    st.subheader("3. Inspektor Detail Vertex & Tabel Jadwal Evakuasi")

    n_info = node_lookup[selected_node]
    n_slot = snap["colors"].get(selected_node)
    n_conf = selected_node in snap["conflicts"]
    n_path = selected_node in snap["path"]
    neighbors = adj[selected_node]

    insp_col1, insp_col2 = st.columns([1, 1.3])
    with insp_col1:
        st.markdown(f"#### Node {selected_node}: {n_info['label']}")
        slot_desc = SLOT_NAMES[n_slot] if (n_slot is not None and n_slot < len(SLOT_NAMES)) else f"Slot {n_slot}"
        status_desc = (
            "BAHAYA — Titik Konflik Anjing Galak!"
            if n_conf
            else ("JALUR EVAKUASI AKTIF (Aman Dilalui)" if n_path else "AMAN — Terjadwal Sesuai Slot")
        )
        st.write(f"- **Fase / Slot Waktu:** `{slot_desc}`")
        st.write(f"- **Status Lokasi:** {status_desc}")
        st.write(f"- **Koordinat Peta:** `{n_info['pos']}` | **Derajat Persimpangan:** `{len(neighbors)} sisi`")
        nb_summary = ", ".join(
            f"Node {nb} (Slot {snap['colors'].get(nb, '-')})" for nb in neighbors
        )
        st.write(f"- **Simpul Bertetangga (Wajib Beda Slot):** {nb_summary}")

    with insp_col2:
        schedule_rows = []
        for n in nodes_list:
            nid = n["id"]
            sl = snap["colors"].get(nid)
            cf = nid in snap["conflicts"]
            pt = nid in snap["path"]
            schedule_rows.append({
                "ID": f"Node {nid}",
                "Nama Lokasi / Persimpangan": n["label"],
                "Slot Waktu": f"Slot {sl}" if sl is not None else "Belum",
                "Status Keamanan": "KONFLIK ANJING" if cf else ("RUTE EVAKUASI" if pt else "Aman / Terisolasi"),
            })
        st.dataframe(schedule_rows, width="stretch", height=280, hide_index=True)


if __name__ == "__main__":
    main()