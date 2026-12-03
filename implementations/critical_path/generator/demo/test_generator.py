"""Проверка демо-генератора метода критического пути"""

import networkx as nx

from schedule_board.controller.requests.parameters.critical_path_generation_parameters import (
    CriticalPathGenerationParameters,
)
from schedule_board.domain.graph import GeneratedGraph

from .generator import GraphGenerator


def test_demo_generator_returns_graph_and_image():
    """Генератор возвращает граф и изображение"""
    generator = GraphGenerator()
    parameters = CriticalPathGenerationParameters(
        vertex_count=1,
        component_count=1,
        has_cycle=False,
        min_duration=1,
        max_duration=1,
    )
    result = generator.generate(parameters)
    assert isinstance(result, GeneratedGraph)
    assert isinstance(result.graph, nx.DiGraph)
    assert isinstance(result.image, bytes)
