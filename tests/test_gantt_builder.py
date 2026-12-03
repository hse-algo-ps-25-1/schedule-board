from schedule_board.domain.schedule import Schedule
from schedule_board.domain.schedule_item import ScheduleItem
from schedule_board.domain.task import Task
from schedule_board.gantt_builder import GanttBuilder


def test_render_returns_png_bytes():
    lane = [ScheduleItem(Task("a", 1), 0, 1), ScheduleItem(None, 1, 1)]
    schedule = Schedule(2, 1, [lane])
    image = GanttBuilder().render(schedule)
    assert image.startswith(b"\x89PNG")
    assert len(image) > 8


def test_first_executor_is_the_top_row(monkeypatch):
    import matplotlib.pyplot as plt

    captured = {}
    real = plt.Figure.savefig

    def savefig(self, *args, **kwargs):
        axes = self.axes[0]
        captured["inverted"] = axes.yaxis_inverted()
        captured["labels"] = [tick.get_text() for tick in axes.get_yticklabels()]
        return real(self, *args, **kwargs)

    monkeypatch.setattr(plt.Figure, "savefig", savefig)
    lanes = [
        [ScheduleItem(Task("a", 1), 0, 1)],
        [ScheduleItem(Task("b", 1), 0, 1)],
    ]
    GanttBuilder().render(Schedule(1, 2, lanes))
    assert captured["inverted"]
    assert captured["labels"] == ["исполнитель 1", "исполнитель 2"]


def test_downtime_is_gray_and_labels_use_the_shipped_font(monkeypatch):
    import matplotlib.colors as mcolors
    import matplotlib.pyplot as plt

    from schedule_board.gantt_builder import _DOWNTIME_COLOR

    captured = {}
    real = plt.Figure.savefig

    def savefig(self, *args, **kwargs):
        axes = self.axes[0]
        captured["font"] = axes.get_yticklabels()[0].get_fontname()
        captured["job_font"] = axes.texts[0].get_fontname()
        captured["downtime"] = mcolors.to_hex(axes.patches[1].get_facecolor())
        return real(self, *args, **kwargs)

    monkeypatch.setattr(plt.Figure, "savefig", savefig)
    lane = [ScheduleItem(Task("a", 1), 0, 1), ScheduleItem(None, 1, 1)]
    GanttBuilder().render(Schedule(2, 1, [lane]))
    assert captured["font"] == "HSE Sans"
    assert captured["job_font"] == "HSE Sans"
    assert captured["downtime"].lower() == _DOWNTIME_COLOR.lower()


def test_each_job_has_its_own_color():
    from schedule_board.gantt_builder import _job_colors

    lane = [
        ScheduleItem(Task("a", 1), 0, 1),
        ScheduleItem(Task("b", 1), 1, 1),
    ]
    schedule = Schedule(2, 1, [lane])
    colors = _job_colors(schedule)
    assert colors["a"] != colors["b"]
    assert colors["a"].startswith("#")
