import networkx as nx
from networkx.readwrite import json_graph

from schedule_board.controller.requests.serialized_graph import SerializedGraph


class GraphRestoreError(Exception):
    """Сериализованный граф не восстановлен"""


class GraphCodec:
    """Переводит орграф в JSON node-link и собирает его обратно"""

    def serialize(self, graph: nx.DiGraph) -> SerializedGraph:
        """Записывает орграф. Изображение в значение не входит."""
        payload = json_graph.node_link_data(graph, edges="links")
        return SerializedGraph(payload)

    def restore(self, serialized: SerializedGraph) -> nx.DiGraph:
        """Собирает орграф из сериализованного значения"""
        payload = serialized.root
        if not isinstance(payload, dict) or not isinstance(payload.get("nodes"), list):
            raise GraphRestoreError
        try:
            graph = json_graph.node_link_graph(payload, edges="links")
        except (TypeError, ValueError, KeyError) as error:
            raise GraphRestoreError from error
        if not isinstance(graph, nx.DiGraph):
            graph = nx.DiGraph(graph)
        return graph
