"""First-order design equations for optical payloads in low Earth orbit.

Functions in the modules take SI units (m, s, rad). ``Payload`` takes the
units engineers normally quote (km, mm, um, nm) and converts them.
"""
from .payload import Payload

__all__ = ["Payload"]
__version__ = "0.1.0"
