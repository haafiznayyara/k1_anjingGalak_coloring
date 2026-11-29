from collections import deque
from typing import Any, Dict, List, Set, Tuple
from algorithms.registry import AlgorithmRegistry
from core.base_algorithm import BaseGraphAlgorithm
from core.graph_model import SpatialGraphModel


class GreedyColoring(BaseGraphAlgorithm):
    """Algoritma Basic (Baseline): Sequential Greedy Coloring + Full Re-coloring."""

    SUPPORTED_EVENT_TYPES = frozenset({"CONFLICT_NODE_TRIGGER"})

    def __init__(self, model: SpatialGraphModel):
        super().__init__(model)
        self.colors: Dict[int, int] = {}
        self.conflict_nodes: Set[int] = set()
        self.start_node: int = 0
        self.goal_node: int = 0

    def _get_undirected_neighbors(self, node: int) -> Set[int]:
        neighbors = set(self.graph.successors(node)) | set(self.graph.predecessors(node))
        neighbors.discard(node)
        return neighbors

    def _compute_safe_evacuation_path(self, start: int, goal: int) -> Tuple[List[int], float]:
        queue = deque([(start, [start])])
        visited = {start}

        while queue:
            curr, path = queue.popleft()
            if curr == goal:
                total_colors = len(set(self.colors.values())) if self.colors else 0
                return path, float(total_colors)

            for nxt in sorted(self.graph.successors(curr)):
                if nxt not in visited and (nxt not in self.conflict_nodes or nxt == goal):
                    visited.add(nxt)
                    queue.append((nxt, path + [nxt]))

        queue = deque([(start, [start])])
        visited = {start}
        while queue:
            curr, path = queue.popleft()
            if curr == goal:
                total_colors = len(set(self.colors.values())) if self.colors else 0
                return path, float(total_colors)
            for nxt in sorted(self.graph.successors(curr)):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, path + [nxt]))

        return [], float("inf")

    def run(self, start_node: int, goal_node: int):
        self.start_node = start_node
        self.goal_node = goal_node
        self.colors = {}

        nodes_ordered = sorted(self.graph.nodes())

        self.log_step(
            event_type="INITIALIZATION",
            state_mutations={
                "strategy": "Sequential Greedy Coloring (Basic)",
                "node_order": nodes_ordered,
                "conflict_nodes": sorted(self.conflict_nodes),
            },
        )

        for node in nodes_ordered:
            neighbor_colors = {
                self.colors[nbr]
                for nbr in self._get_undirected_neighbors(node)
                if nbr in self.colors
            }

            color = 1 if node in self.conflict_nodes else 0
            while color in neighbor_colors:
                color += 1

            self.colors[node] = color

            self.log_step(
                event_type="ASSIGN_COLOR",
                state_mutations={
                    "node": node,
                    "assigned_slot": color,
                    "neighbor_slots": sorted(neighbor_colors),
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
        target_node = event_data.get("target_node")
        if target_node is not None:
            self.conflict_nodes.add(target_node)

        self.log_step(
            event_type="CONFLICT_DETECTED_FULL_RESET",
            state_mutations={
                "trigger_node": target_node,
                "action": "Reset all node colors and re-run Greedy from scratch",
                "active_conflicts": sorted(self.conflict_nodes),
            },
        )

        start = event_data.get("start", self.start_node)
        goal = event_data.get("goal", self.goal_node)
        return self.run(start, goal)


AlgorithmRegistry.register("greedy_coloring", GreedyColoring)