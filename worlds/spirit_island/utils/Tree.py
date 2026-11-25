from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, Self


class Tree[V](Protocol):
    @property
    def value(self) -> V: ...


@dataclass(slots=True)
class Leaf[V]:
    value: V


if TYPE_CHECKING:
    _: Tree[int] = Leaf(2)


@dataclass(slots=True)
class Internal[V, L: Leaf]:
    value: V
    children: list[Self | L] = field(default_factory=list)


if TYPE_CHECKING:
    _: Tree[int] = Internal(2, [])
