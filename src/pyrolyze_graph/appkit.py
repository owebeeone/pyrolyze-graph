"""AppKit renderer with flipped logical coordinates."""

import AppKit as A
import objc
from objc import super

from .scene import Scene


def color(value):
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(
        *(v / 255 for v in bytes.fromhex(value[1:])), 1
    )


class Painter:
    def line(self, points, ink, width):
        path = A.NSBezierPath.bezierPath()
        path.moveToPoint_(points[0])
        for point in points[1:]:
            path.lineToPoint_(point)
        color(ink).setStroke()
        path.setLineWidth_(width)
        path.stroke()

    def card(self, center, w, h, fill, stroke, weight):
        x, y = center
        path = A.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            ((x - w / 2, y - h / 2), (w, h)), h * 0.3, h * 0.3
        )
        color(fill).setFill()
        path.fill()
        color(stroke).setStroke()
        path.setLineWidth_(weight)
        path.stroke()

    def text(self, center, label, ink, size):
        attrs = {
            A.NSFontAttributeName: A.NSFont.boldSystemFontOfSize_(size),
            A.NSForegroundColorAttributeName: color(ink),
        }
        text = A.NSString.stringWithString_(label)
        w, h = text.sizeWithAttributes_(attrs)
        text.drawAtPoint_withAttributes_((center[0] - w / 2, center[1] - h / 2), attrs)


class PyRolyzeGraphCanvas(A.NSView):
    def isFlipped(self):
        return True

    def acceptsFirstResponder(self):
        return True

    @objc.python_method
    def refresh(self):
        self.setNeedsDisplay_(True)
        if self.timer is None and self.scene.remaining:
            self.timer = A.NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
                1 / 60, True, self.tick
            )

    @objc.python_method
    def tick(self, timer):
        self.scene.step()
        self.setNeedsDisplay_(True)
        if not self.scene.remaining:
            self.stop()

    @objc.python_method
    def stop(self):
        if self.timer is not None:
            self.timer.invalidate()
            self.timer = None

    def drawRect_(self, rect):
        self.scene.resize(*self.bounds().size)
        color(self.scene.graph.palette.background).setFill()
        A.NSRectFill(rect)
        self.scene.paint(Painter())

    @objc.python_method
    def point(self, event):
        return self.convertPoint_fromView_(event.locationInWindow(), None)

    def updateTrackingAreas(self):
        super().updateTrackingAreas()
        if getattr(self, "tracker", None) is not None:
            self.removeTrackingArea_(self.tracker)
        options = (
            A.NSTrackingMouseMoved
            | A.NSTrackingMouseEnteredAndExited
            | A.NSTrackingInVisibleRect
            | A.NSTrackingActiveInKeyWindow
        )
        self.tracker = A.NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            self.bounds(), options, self, None
        )
        self.addTrackingArea_(self.tracker)

    def mouseMoved_(self, event):
        self.scene.move(*self.point(event))

    def mouseExited_(self, event):
        self.scene.hover = None
        self.setNeedsDisplay_(True)

    def mouseDown_(self, event):
        self.window().makeFirstResponder_(self)
        self.scene.down(*self.point(event))

    def mouseDragged_(self, event):
        self.scene.move(*self.point(event))

    def mouseUp_(self, event):
        self.scene.up(*self.point(event))

    def scrollWheel_(self, event):
        self.scene.wheel(*self.point(event), event.scrollingDeltaY())

    def keyDown_(self, event):
        keys = {
            123: "Left",
            124: "Right",
            125: "Down",
            126: "Up",
            115: "Home",
            53: "Escape",
            36: "Return",
            49: "space",
        }
        if not self.scene.key(keys.get(event.keyCode(), event.characters())):
            super().keyDown_(event)


def attach(parent, scene: Scene):
    canvas = PyRolyzeGraphCanvas.alloc().initWithFrame_(parent.bounds())
    canvas.scene = scene
    canvas.timer = None
    canvas.setAutoresizingMask_(A.NSViewWidthSizable | A.NSViewHeightSizable)
    parent.addSubview_(canvas)
    scene.invalidate = canvas.refresh
    canvas.refresh()
    return canvas.stop
