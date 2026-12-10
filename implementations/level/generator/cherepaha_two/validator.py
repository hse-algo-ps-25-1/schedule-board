from collections import deque

import networkx as nx

from schedule_board.domain.roles import (
    LevelGraphValidator as LevelGraphValidatorBase,
)


class LevelGraphValidator(LevelGraphValidatorBase):
    """Валидатор графа для уровневой стратегии."""

    def component_count(self, graph: nx.DiGraph) -> int:
        """Число деревьев леса, ориентированного к корню."""
        if graph.number_of_nodes() == 0:
            return 0
        return nx.number_weakly_connected_components(graph)

    def cycle(self, graph: nx.DiGraph) -> list[str]:
        """Имена вершин одного цикла в порядке обхода.
        Пустой список означает, что цикла нет.
        """
        state: dict[str, int] = {str(node): 0 for node in graph.nodes()}
        path: list[str] = []

        def dfs(u: str) -> list[str]:
            state[u] = 1
            path.append(u)

            for v in graph.successors(u):
                sv = str(v)
                v_state = state.get(sv, 0)
                if v_state == 1:
                    start_idx = path.index(sv)
                    return path[start_idx:] + [sv]
                if v_state == 0:
                    found = dfs(sv)
                    if found:
                        return found

            path.pop()
            state[u] = 2
            return []

        for node in graph.nodes():
            snode = str(node)
            if state[snode] == 0:
                found_cycle = dfs(snode)
                if found_cycle:
                    return found_cycle

        return []

    def has_structure_violation(self, graph: nx.DiGraph) -> bool:
        """Признак нарушения структуры обратно ориентированного дерева."""
        if self.cycle(graph):
            return True

        if graph.number_of_nodes() == 0:
            return False

        for node in graph.nodes():
            if graph.out_degree(node) > 1:
                return True

        for comp_nodes in nx.weakly_connected_components(graph):
            comp_list = [str(n) for n in comp_nodes]
            comp_set = set(comp_list)

            undirected_edges_twice = 0
            visited: set[str] = set()
            queue: deque[str] = deque([comp_list[0]])
            visited.add(comp_list[0])

            while queue:
                curr = queue.popleft()
                neighbors: set[str] = set()
                for pred in graph.predecessors(curr):
                    sp = str(pred)
                    if sp in comp_set:
                        neighbors.add(sp)
                for succ in graph.successors(curr):
                    ss = str(succ)
                    if ss in comp_set:
                        neighbors.add(ss)
                undirected_edges_twice += len(neighbors)
                for nxt in neighbors:
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append(nxt)

            if len(visited) != len(comp_list):
                return True

            if undirected_edges_twice // 2 != len(comp_list) - 1:
                return True

            sinks = [
                n
                for n in comp_list
                if sum(1 for v in graph.successors(n) if str(v) in comp_set) == 0
            ]
            if len(sinks) != 1:
                return True

        return False
