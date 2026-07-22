"""Provider registry."""
from .base import Provider
from .fake import FakeProvider
from .elsevier import ElsevierProvider
from .oa_publishers import (
    MDPIProvider, FrontiersProvider, PLOSProvider, CopernicusProvider, BMCProvider,
)
from .springer import SpringerProvider

__all__ = [
    "Provider", "FakeProvider", "ElsevierProvider",
    "MDPIProvider", "FrontiersProvider", "PLOSProvider",
    "CopernicusProvider", "BMCProvider", "SpringerProvider",
]
