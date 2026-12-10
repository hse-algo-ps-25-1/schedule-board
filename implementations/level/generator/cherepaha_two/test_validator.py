import networkx as nx

from .validator import LevelGraphValidator


def test_valid_in_tree_forest() -> None:
    """Лес из двух деревьев, ориентированных к корням-стокам."""
    graph = nx.DiGraph()
    # Дерево 1: a -> c, b -> c (сток c)
    # Дерево 2: d -> e (сток e)
    graph.add_nodes_from(["a", "b", "c", "d", "e"])
    graph.add_edges_from([("a", "c"), ("b", "c"), ("d", "e")])

    validator = LevelGraphValidator()
    comp_count, cycle, broken = validator.validate(graph)

    assert comp_count == 2
    assert cycle == []
    assert broken is False


def test_single_node_is_valid_in_tree() -> None:
    """Одна изолированная вершина — валидное дерево с единственным стоком."""
    graph = nx.DiGraph()
    graph.add_node("a")

    validator = LevelGraphValidator()
    comp_count, cycle, broken = validator.validate(graph)

    assert comp_count == 1
    assert cycle == []
    assert broken is False


def test_cycle_is_reported_and_counts_as_violation() -> None:
    """Наличие цикла возвращается в списке и считается нарушением структуры."""
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("b", "c"), ("c", "a")])

    validator = LevelGraphValidator()
    comp_count, cycle, broken = validator.validate(graph)

    assert comp_count == 1
    assert len(cycle) >= 4
    assert cycle[0] == cycle[-1]
    assert broken is True


def test_more_than_one_outgoing_edge_violates_structure() -> None:
    """Если из вершины выходит больше одной дуги — нарушение структуры."""
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "b"), ("a", "c")])

    validator = LevelGraphValidator()
    comp_count, cycle, broken = validator.validate(graph)

    assert comp_count == 1
    assert cycle == []
    assert broken is True


def test_two_sinks_in_weak_component_violates_structure() -> None:
    """Слабо связная компонента с двумя стоками нарушает структуру."""
    graph = nx.DiGraph()
    graph.add_edges_from([("a", "c"), ("b", "c"), ("a", "b")])

    validator = LevelGraphValidator()
    comp_count, cycle, broken = validator.validate(graph)

    assert comp_count == 1
    assert cycle == []
    assert broken is True
