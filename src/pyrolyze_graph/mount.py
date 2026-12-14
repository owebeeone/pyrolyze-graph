"""One scene per mounted graph. Remounts preserve the logical tab's input."""

from .scene import Scene


class Mount:
    def __init__(self, attach):
        self.scene = Scene()
        self.attach = attach
        self.stop = None

    def mount(self, parent):
        self.stop = self.attach(parent, self.scene)

    def unmount(self, parent):
        self.scene.invalidate = lambda: None
        if self.stop:
            self.stop()
            self.stop = None

    def update(self, graph, select):
        self.scene.update(graph, select)
