"""Optional adapter checks. Run each toolkit on its native desktop."""

import sys

import pytest
from pyrolyze_graph import Graph, Node, Scene


def example():
    scene = Scene()
    selected = []
    scene.update(
        Graph((Node("root", "Root"), Node("child", "Child", ("root",))), animate=False),
        selected.append,
    )
    return scene, selected


def test_tk():
    tk = pytest.importorskip("tkinter")
    from pyrolyze_graph.tk import Canvas

    try:
        window = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    scene, selected = example()
    try:
        window.geometry("320x240")
        canvas = Canvas(window, scene)
        canvas.pack(fill="both", expand=True)
        window.update()
        assert len(canvas.find_all()) >= 5
        x, y = scene.screen("child")
        canvas.event_generate("<ButtonPress-1>", x=int(x), y=int(y))
        canvas.event_generate("<ButtonRelease-1>", x=int(x), y=int(y))
        assert selected == ["child"]
    finally:
        window.destroy()


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")
def test_appkit():
    A = pytest.importorskip("AppKit")
    from pyrolyze_graph.appkit import attach

    A.NSApplication.sharedApplication()
    window = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        ((100, 100), (320, 240)),
        A.NSWindowStyleMaskTitled,
        A.NSBackingStoreBuffered,
        False,
    )
    window.setReleasedWhenClosed_(False)
    scene, selected = example()
    stop = attach(window.contentView(), scene)
    try:
        window.orderFrontRegardless()
        window.display()
        view = window.contentView().subviews()[0]
        bitmap = view.bitmapImageRepForCachingDisplayInRect_(view.bounds())
        view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
        assert scene.size == (320, 240)

        def mouse(kind, handler, location):
            point = view.convertPoint_toView_(location, None)
            event = A.NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
                kind, point, 0, 0, window.windowNumber(), None, 1, 1, 1
            )
            handler(event)

        for layout in ("hierarchy", "force"):
            scene.update(
                Graph(scene.graph.nodes, layout=layout, animate=False), selected.append
            )
            view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
            start = scene.screen("child")
            mouse(A.NSEventTypeLeftMouseDown, view.mouseDown_, start)
            mouse(A.NSEventTypeLeftMouseUp, view.mouseUp_, start)
            assert selected == ["child"]
            selected.clear()
            end = (start[0] + 45, start[1] - 10)
            mouse(A.NSEventTypeLeftMouseDown, view.mouseDown_, start)
            mouse(A.NSEventTypeLeftMouseDragged, view.mouseDragged_, end)
            assert scene.screen("child") == pytest.approx(end)
            mouse(A.NSEventTypeLeftMouseUp, view.mouseUp_, end)
            assert not selected and scene.press is None
        window.setContentSize_((420, 320))
        bitmap = view.bitmapImageRepForCachingDisplayInRect_(view.bounds())
        view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
        assert scene.size == (420, 320)
    finally:
        stop()
        window.close()
