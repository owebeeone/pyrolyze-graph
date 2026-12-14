"""Qt adapter. Coordinates are already device-independent."""

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QVBoxLayout, QWidget

from .scene import Scene


class Canvas(QWidget):
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("Graph")
        self.setToolTip("Select a node · Drag to move · Scroll to zoom · Home to fit")
        scene.invalidate = self.refresh
        self.refresh()

    def refresh(self):
        if self.scene.remaining and self.isVisible() and not self.timer.isActive():
            self.timer.start(16)
        self.update()

    def advance(self):
        self.scene.step()
        if not self.scene.remaining:
            self.timer.stop()
        self.update()

    def showEvent(self, e):
        self.refresh()

    def hideEvent(self, e):
        self.timer.stop()

    def resizeEvent(self, e):
        self.scene.resize(self.width(), self.height())

    def paintEvent(self, e):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.fillRect(self.rect(), QColor(self.scene.graph.palette.background))
            self.p = p
            self.scene.paint(self)

    def line(self, points, color, width):
        self.p.setPen(QPen(QColor(color), width))
        self.p.drawPolyline(QPolygonF([QPointF(*pt) for pt in points]))

    def card(self, center, w, h, fill, stroke, weight):
        x, y = center
        self.p.setPen(QPen(QColor(stroke), weight))
        self.p.setBrush(QColor(fill))
        self.p.drawRoundedRect(QRectF(x - w / 2, y - h / 2, w, h), h * 0.3, h * 0.3)

    def text(self, center, label, color, size):
        x, y = center
        font = self.font()
        font.setPixelSize(max(1, round(size)))
        font.setWeight(font.Weight.DemiBold)
        self.p.setFont(font)
        self.p.setPen(QColor(color))
        self.p.drawText(QRectF(x - 500, y - 100, 1000, 200), Qt.AlignCenter, label)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.scene.down(e.position().x(), e.position().y())

    def mouseMoveEvent(self, e):
        x, y = e.position().toTuple()
        self.scene.move(x, y)
        self.setCursor(
            Qt.PointingHandCursor if self.scene.hit(x, y) else Qt.OpenHandCursor
        )

    def leaveEvent(self, e):
        self.scene.hover = None
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.scene.up(*e.position().toTuple())

    def wheelEvent(self, e):
        self.scene.wheel(*e.position().toTuple(), e.angleDelta().y())

    def keyPressEvent(self, e):
        key = (Qt.Key(e.key()).name or "").removeprefix("Key_")
        if not self.scene.key("Return" if key == "Enter" else key):
            super().keyPressEvent(e)


def attach(parent, scene: Scene):
    layout = QVBoxLayout(parent)
    layout.setContentsMargins(0, 0, 0, 0)
    canvas = Canvas(scene, parent)
    layout.addWidget(canvas)
    return canvas.timer.stop
