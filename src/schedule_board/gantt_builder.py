from io import BytesIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib import font_manager

from schedule_board.domain.schedule import Schedule

_DOWNTIME_COLOR = "#C6C6C6"
_LABEL_COLOR = "#0F2D69"
_FONT_PATH = Path(__file__).resolve().parent / "page" / "fonts" / "HSESans-Regular.otf"


def _job_colors(schedule: Schedule) -> dict[str, str]:
    """Цвет каждой работы: разные имена получают разные цвета"""
    names: list[str] = []
    for index in range(schedule.executor_count):
        for item in schedule.get_schedule_for_executor(index):
            if not item.is_downtime and item.task_name not in names:
                names.append(item.task_name)
    total = len(names)
    colors = {}
    for index, name in enumerate(names):
        hue = 0 if total <= 1 else index / total
        red, green, blue = mcolors.hsv_to_rgb((hue, 0.62, 0.55))
        colors[name] = mcolors.to_hex((red, green, blue))
    return colors


class GanttBuilder:
    """Построитель диаграммы Ганта"""

    def render(self, schedule: Schedule) -> bytes:
        """Возвращает PNG диаграммы по расписанию"""
        colors = _job_colors(schedule)
        font = font_manager.FontProperties(fname=str(_FONT_PATH))
        figure, axes = plt.subplots(
            figsize=(8, max(3, 0.55 * schedule.executor_count + 1.2))
        )
        for index in range(schedule.executor_count):
            for item in schedule.get_schedule_for_executor(index):
                color = _DOWNTIME_COLOR if item.is_downtime else colors[item.task_name]
                axes.barh(
                    index, item.duration, left=item.start, height=0.6, color=color
                )
                if not item.is_downtime and item.task_name:
                    axes.text(
                        item.start + item.duration / 2,
                        index,
                        item.task_name,
                        ha="center",
                        va="center",
                        color="white",
                        fontproperties=font,
                    )
        labels = [
            f"исполнитель {index + 1}" for index in range(schedule.executor_count)
        ]
        axes.set_yticks(range(schedule.executor_count), labels=labels)
        for label in axes.get_yticklabels():
            label.set_fontproperties(font)
            label.set_color(_LABEL_COLOR)
        axes.invert_yaxis()
        axes.set_xlabel("время", fontproperties=font, color=_LABEL_COLOR)
        figure.tight_layout()
        for label in axes.get_xticklabels():
            label.set_fontproperties(font)
            label.set_color(_LABEL_COLOR)
        buffer = BytesIO()
        figure.savefig(buffer, format="png")
        plt.close(figure)
        return buffer.getvalue()
