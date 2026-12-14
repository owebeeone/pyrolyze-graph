# fmt: off
#@pyrolyze
# fmt: on
from pyrolyze.api import pyrolyze, use_effect, use_memo
from pyrolyze_qt6.generated_library import PySide6UiLibrary as UI

from .mount import Mount
from .qt6 import attach


@pyrolyze
def GraphView(graph, select):
    owner = use_memo(lambda: Mount(attach), deps=())
    use_effect(lambda: owner.update(graph, select), deps=(graph, select))
    UI.CQWidget(on_mount=owner.mount, on_unmount=owner.unmount)
