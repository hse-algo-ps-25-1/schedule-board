import networkx as nx

from schedule_board.graph_codec import GraphCodec


def test_restore_keeps_nodes_and_edges():
    graph = nx.DiGraph()
    graph.add_edge("a", "b")
    codec = GraphCodec()
    restored = codec.restore(codec.serialize(graph))
    assert set(restored.nodes) == {"a", "b"}
    assert set(restored.edges) == {("a", "b")}
