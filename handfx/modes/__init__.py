from .bubbles import Bubbles
from .draw import Draw
from .portal import Portal
from .saber import Saber
from .shapes import Shapes
from .slice import Slice
from .sparks import Sparks
from .track import Track
from .volume import Volume


def all_modes():
    return [Portal(), Track(), Shapes(), Slice(), Saber(), Draw(), Sparks(), Bubbles(), Volume()]
