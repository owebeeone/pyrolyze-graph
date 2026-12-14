# fmt: off
#@pyrolyze
# fmt: on
from pyrolyze.api import pyrolyze, use_effect, use_memo
from pyrolyze_appkit.generated_library import AppKitUiLibrary as UI

from .appkit import attach
from .mount import Mount


@pyrolyze
def GraphView(graph, select):
    owner = use_memo(lambda: Mount(attach), deps=())
    use_effect(lambda: owner.update(graph, select), deps=(graph, select))
    UI.view(on_mount=owner.mount, on_unmount=owner.unmount)
