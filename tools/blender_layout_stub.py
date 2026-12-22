"""A layout stand-in that keeps what a panel drew, for the Blender checks (no window needed)."""
from types import SimpleNamespace

from blender_performance_checks import HeadlessLayout


class RecordingLayout(HeadlessLayout):
    """HeadlessLayout that also keeps the buttons and draws every collapsible section open."""
    def __init__(self):
        super().__init__()
        self.operators = []             # [(text, operator properties)] in drawing order

    def panel(self, *args, **kwargs):
        return self, self

    def operator(self, *args, **kwargs):
        button = SimpleNamespace(bl_idname=args[0])
        self.operators.append((kwargs.get('text', ''), button))
        return button
