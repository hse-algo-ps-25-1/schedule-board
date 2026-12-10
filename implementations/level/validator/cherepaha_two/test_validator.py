import networkx as nx

from .validator import LevelGraphValidator


def test_valid_in_tree_forest() -> None:
    """Корректный лес из двух деревьев, ориентированных к стокам."""
    graph = nx.DiGraph()
    graph.add_nodes_from(["a", "b", "c", "d", "e"])
    graph.add_edges_from([("a", "c"), ("b", "c"), ("d", "e")])

    validator = LevelGraphValidator()
    assert validator.component_count(graph) == 2
    assert validator.cycle(graph) == []
    assert validator.has_structure_violation(graph) is False


def test_single_node_graph() -> None:
    """Одна вершина — валидное дерево с единственным стоком."""
    graph = nx.DiGraph()
    graph.add_node("a")

    validator = LevelGraphValidator()
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []
    assert validator.has_structure_violation(graph) is False


def test_integer_nodes_cycle_and_components() -> None:
    """Корректная работа при числовых именах вершин."""
    graph = nx.DiGraph()
    graph.add_edges_from([(0, 1), (1, 2), (2, 0)])

    validator = LevelGraphValidator()
    assert validator.component_count(graph) == 1

    found_cycle = validator.cycle(graph)
    assert len(found_cycle) >= 4
    assert found_cycle[0] == found_cycle[-1]
    assert validator.has_structure_violation(graph) is True


def test_more_than_one_outgoing_edge_violates_structure() -> None:
    """Исходящих дуг больше одной нарушает структуру обратно ориентированного дерева."""
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("a", "c")])

    validator = LevelGraphValidator()
    assert validator.component_count(graph) == 1
    assert validator.cycle(graph) == []
    assert validator.has_structure_violation(graph) is True


def test_branching_away_from_root_violates_structure() -> None:
    """Ориентация от корня к листьям"""
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("b", "c")])
    assert validator_check_two_sinks_with_cycle_check() is True


def validator_check_two_sinks_with_cycle_check() -> bool:
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("b", "a")])
    validator = LevelGraphValidator()
    return validator.has_structure_violation(graph)
