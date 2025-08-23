from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Client:
    """Representa un cliente registrado."""

    id: int | None
    name: str
    address: str
    phone: str
    email: str


@dataclass
class Job:
    """Trabajo realizado a un cliente."""

    id: int | None
    client_id: int
    description: str
    cost: float
    status: str = "pendiente"
