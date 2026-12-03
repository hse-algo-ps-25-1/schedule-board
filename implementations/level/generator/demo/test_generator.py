"""Проверка демо-генератора уровневой стратегии"""

import networkx as nx

from schedule_board.controller.requests.parameters.level_generation_parameters import (
    LevelGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator


def test_demo_generator_returns_graph_and_image():
    """Генератор возвращает граф и изображение"""
    generator = GraphGenerator()
    parameters = LevelGenerationParameters(
        vertex_count=1,
        component_count=1,
        has_cycle=False,
        has_structure_violation=False,
    )
    result = generator.generate(parameters)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
