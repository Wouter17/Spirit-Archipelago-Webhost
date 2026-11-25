from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from math import prod
from random import Random
from typing import ClassVar, Literal, NotRequired, cast

from schema import And, Optional, Or, Schema, Use
from typing_extensions import TypedDict

from Options import OptionDict, OptionError

from ..SpiritIslandLevels import Adversary, Aspect, Spirit
from ..utils.Math import Polynomial
from ..utils.StringParse import map_str_to_spirit_aspect
from ..utils.Tree import Internal, Leaf

_RESERVED = frozenset(("min", "max"))
_COUNT = And(int, lambda n: n >= 1)

type GoalTuple = tuple[Adversary, int, Spirit | Aspect | None]


def _build_schema(remaining: Sequence, weighted: bool):
    if len(remaining) == 1:
        head = remaining[0]
        if weighted:
            return {head: _COUNT}
        return [head]
    return Or(
        *(
            Schema(
                {
                    Optional(schema): _build_schema(tuple(r for r in remaining if r is not schema), weighted),
                    Optional("min"): _COUNT,
                    Optional("max"): _COUNT,
                }
            )
            for schema in remaining
        )
    )


def _sum_pairs(pairs: Sequence[tuple[int, int]]) -> tuple[int, int]:
    a_sum = sum(a for a, _ in pairs)
    b_sum = sum(b for _, b in pairs)
    return (a_sum, b_sum)


type SpiritLike = Spirit | Aspect | Literal["Any"]


def _parse_str(
    raw: str,
) -> tuple[Literal["adversary"], Adversary] | tuple[Literal["spirit"], SpiritLike] | tuple[Literal["level"], int]:
    candidates = []

    for enum_cls in (Spirit, Aspect):
        try:
            member = enum_cls(map_str_to_spirit_aspect(raw))
        except ValueError:
            continue
        candidates.append(("spirit", member))

    if raw in Adversary:
        candidates.append(("adversary", Adversary(raw)))
    if raw == "Any":
        candidates.append(("spirit", "Any"))
    if raw.isdigit():
        candidates.append(("level", int(raw)))

    if len(candidates) != 1:
        raise ValueError(f"Cannot classify {raw!r}: matched {candidates}")
    return candidates[0]


type Node = Group | Sequence | int


class Group(TypedDict, extra_items=Node):
    min: NotRequired[int]
    max: NotRequired[int]


def _set_bounds(item: Node, path: tuple[str, ...] = ()) -> tuple[int, int]:
    if isinstance(item, int):
        return (0, 1)
    if isinstance(item, Sequence):
        return (0, len(item))

    min_bound, max_bound = _sum_pairs([_set_bounds(v, (*path, k)) for k, v in item.items() if k not in _RESERVED])

    local_min = item.setdefault("min", min_bound)
    local_max = item.setdefault("max", max_bound)

    new_min, new_max = max(local_min, min_bound), min(local_max, max_bound)
    if new_min > new_max:
        where = " -> ".join(str(x) for x in path) if path else "the root"
        raise OptionError(
            f"When propagating bounds, found that minimum number of (sub-)goals ({new_min}) "
            f"is larger than the maximum ({new_max}) for {where}."
        )
    return (new_min, new_max)


@dataclass(frozen=True, slots=True)
class Goal:
    adversary: Adversary
    spirit: Spirit | Aspect | Literal["Any"]
    level: int

    @classmethod
    def from_strings(cls, raws: Iterable[str]) -> "Goal":
        adversary: Adversary | None = None
        spirit: SpiritLike | None = None
        level: int | None = None

        for raw in raws:
            match _parse_str(raw):
                case ("adversary", value):
                    adversary = value
                case ("spirit", value):
                    spirit = value
                case ("level", value):
                    level = value

        if adversary is None or spirit is None or level is None:
            raise ValueError(f"Missing a field in {raws}")
        return cls(adversary, spirit, level)

    def to_tuple(self) -> GoalTuple:
        return (self.adversary, self.level, None if self.spirit == "Any" else self.spirit)


@dataclass(kw_only=True, slots=True)
class MinMaxLeaf(Leaf[str]):
    weight: int
    poly: Polynomial = field(init=False)

    def __post_init__(self):
        self.poly = Polynomial((1, self.weight))


@dataclass(kw_only=True, slots=True)
class MinMaxTree(Internal[str, MinMaxLeaf]):
    min: int
    max: int
    poly: Polynomial = field(init=False)
    suffix: list[Polynomial] = field(init=False)

    def __post_init__(self):
        poly = prod((c.poly for c in self.children), start=Polynomial([1]))
        self.poly = Polynomial([w if self.min <= i <= self.max else 0 for i, w in enumerate(poly)])

        self.suffix = [Polynomial([1])]
        for p in reversed([c.poly for c in self.children]):
            self.suffix.insert(0, p * self.suffix[0])


# Tree functions

type DictTree = dict[str, DictTree] | list[str] | int


def _standardize_tree(item: dict[str, DictTree]):
    if isinstance(item, int):
        return
    for k, v in item.items():
        if k in _RESERVED or isinstance(v, int):
            continue
        if isinstance(v, list):
            item[k] = dict.fromkeys(v, 1)
        else:
            _standardize_tree(v)


class ParseDict(TypedDict, extra_items="ParseDict | int"):
    min: int
    max: int


def _parse_tree(name: str, value: ParseDict | int):
    if isinstance(value, dict):
        minimum = value.get("min", 0)
        maximum = value.get("max", sum(1 for k in value.keys() if k not in _RESERVED))
        return MinMaxTree(
            value=name,
            min=minimum,
            max=maximum,
            children=[_parse_tree(i, j) for i, j in value.items() if i not in _RESERVED],
        )
    return MinMaxLeaf(value=name, weight=value)


class AdvancedGoals(OptionDict):
    display_name = "Advanced Victory Goals"

    Level_schema: ClassVar[And] = And(int, lambda n: 0 <= n <= 10, Schema(Use(str)))
    Adversary_schema: ClassVar[And] = And(str, lambda s: s in Adversary)
    Spirit_schema: ClassVar[And] = And(str, lambda s: s in [n.full_name for n in list(Spirit) + list(Aspect)] + ["Any"])

    default: ClassVar = {}

    schema: ClassVar = Schema(
        Or(
            _build_schema((Level_schema, Adversary_schema, Spirit_schema), False),
            _build_schema((Level_schema, Adversary_schema, Spirit_schema), True),
        )
    )

    def verify(self, world, player_name, plando_options):
        super().verify(world, player_name, plando_options)
        if self.value == {}:
            return

        # We cast here, as the dict is not strict enough to guarantee min and max are followed by integers.
        _set_bounds(cast(Group, self.value))

        # Standardize the goal tree to be weighted.
        _standardize_tree(self.value)

        # Get the list of goals to ensure there are no duplicates.
        goals: set[Goal] = set()
        for key_1, value_1 in self.value.items():
            if key_1 in _RESERVED:
                continue
            for key_2, value_2 in value_1.items():
                if key_2 in _RESERVED:
                    continue
                for key_3 in value_2.keys():
                    if key_3 in _RESERVED:
                        continue
                    goal = Goal.from_strings((str(key_1), str(key_2), str(key_3)))
                    if goal in goals:
                        raise OptionError(
                            f"Found multiple instances of goal {goal}. "
                            "Please make sure a level + adversary + spirit combination is only present once."
                        )
                    goals.add(goal)

    def parsed(self, random: Random) -> list[GoalTuple] | None:
        if self.value == {}:
            return None

        # We cast here, since the `verify` step should change the tree to the intended shape.
        tree = _parse_tree("root", cast(ParseDict, self.value))

        def select(tree: MinMaxTree | MinMaxLeaf, remaining: int, path: tuple[str, ...] = ()) -> list[Goal]:
            if isinstance(tree, Leaf):
                return [Goal.from_strings((*path[1:], tree.value))] if remaining else []

            selected: list[Goal] = []
            for rest, c in zip(tree.suffix[1:], tree.children, strict=True):
                weights = [
                    poly * rest[remaining - count] if 0 <= remaining - count < len(rest) else 0
                    for count, poly in enumerate(c.poly)
                ]
                selected_count = random.choices(range(len(weights)), weights)[0]
                selected += select(c, selected_count, (*path, tree.value))
                remaining -= selected_count
            return selected

        number_of_goals = random.choices(range(len(tree.poly)), weights=tree.poly.coef)[0]
        goals = select(tree, number_of_goals)
        return [g.to_tuple() for g in goals]
