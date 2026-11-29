from typing import Any, Dict, Set
from algorithms.coloring.greedy_coloring import GreedyColoring
from algorithms.registry import AlgorithmRegistry


class DSATURDynamicColoring(GreedyColoring):
    """
    Algoritma Advanced (SOTA): DSATUR + Incremental Local Repair.
    - Mewarisi GreedyColoringBaseline (Open/Closed Principle).
    - Fase awal memilih node berdasarkan Saturation Degree tertinggi
      (jumlah warna berbeda pada tetangga) + Degree tertinggi.
    - Fase dinamis hanya melakukan perbaikan lokal pada node konflik & tetangganya
      tanpa mewarnai ulang seluruh graf.
    """

    def _select_next_dsatur_node(self, uncolored: Set[int]) -> int:
        def priority_key(node: int):
            neighbors = self._get_undirected_neighbors(node)
            distinct_neighbor_colors = len(
                {self.colors[nbr] for nbr in neighbors if nbr in self.colors}
            )
            degree = len(neighbors)
            # Prioritaskan saturation degree tertinggi, lalu degree tertinggi, lalu ID terkecil
            return (-distinct_neighbor_colors, -degree, node)

        return min(uncolored, key=priority_key)

    def run(self, start_node: int, goal_node: int):
        self.start_node = start_node
        self.goal_node = goal_node
        self.colors = {}

        uncolored = set(self.graph.nodes)

        self.log_step(
            event_type="INITIALIZATION_DSATUR",
            state_mutations={
                "strategy": "DSATUR + Incremental Local Repair (Advanced SOTA)",
                "total_nodes": len(uncolored),
                "conflict_nodes": sorted(self.conflict_nodes),
            },
        )

        while uncolored:
            node = self._select_next_dsatur_node(uncolored)
            uncolored.remove(node)

            neighbors = self._get_undirected_neighbors(node)
            neighbor_colors = {self.colors[nbr] for nbr in neighbors if nbr in self.colors}

            color = 1 if node in self.conflict_nodes else 0
            while color in neighbor_colors:
                color += 1

            self.colors[node] = color

            self.log_step(
                event_type="DSATUR_ASSIGN_COLOR",
                state_mutations={
                    "selected_node": node,
                    "saturation_degree": len(neighbor_colors),
                    "node_degree": len(neighbors),
                    "assigned_slot": color,
                    "color_map": self.colors.copy(),
                },
            )

        safe_path, chromatic_cost = self._compute_safe_evacuation_path(start_node, goal_node)
        total_slots = len(set(self.colors.values()))

        self.log_step(
            event_type="COLORING_COMPLETE",
            state_mutations={
                "total_time_slots": total_slots,
                "color_assignment": self.colors.copy(),
                "evacuation_path": safe_path,
            },
        )

        return safe_path, chromatic_cost

    def handle_dynamic_event(self, event_data: Dict[str, Any]):
        """
        Override: Incremental Local Repair.
        Tidak mereset seluruh graf; hanya mengevaluasi target_node dan tetangga
        yang jadwalnya bentrok.
        """
        target_node = event_data.get("target_node")
        start = event_data.get("start", self.start_node)
        goal = event_data.get("goal", self.goal_node)

        if target_node is None or target_node not in self.colors:
            return self.run(start, goal)

        self.conflict_nodes.add(target_node)
        old_color = self.colors[target_node]

        # Cek apakah warna saat ini (misal slot 0 umum) perlu diisolasi ke slot khusus
        neighbors = self._get_undirected_neighbors(target_node)
        neighbor_colors = {self.colors[nbr] for nbr in neighbors if nbr in self.colors}

        new_color = 1
        while new_color in neighbor_colors:
            new_color += 1

        self.colors[target_node] = new_color

        self.log_step(
            event_type="LOCAL_REPAIR_CONFLICT",
            state_mutations={
                "repaired_node": target_node,
                "old_slot": old_color,
                "new_isolated_slot": new_color,
                "untouched_nodes": len(self.colors) - 1,
                "color_map": self.colors.copy(),
            },
        )

        safe_path, chromatic_cost = self._compute_safe_evacuation_path(start, goal)
        return safe_path, chromatic_cost


AlgorithmRegistry.register("dsatur_coloring", DSATURDynamicColoring)
AlgorithmRegistry.register_alias("coloring", "dsatur_coloring")