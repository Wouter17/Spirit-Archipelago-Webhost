import re

from Options import OptionError
from worlds.spirit_island.SpiritIslandLevels import Aspect, Spirit


def map_str_to_spirit_aspect(spirit_raw: str) -> Spirit | Aspect | None:
    spirit_match = re.fullmatch(r"\s*([^()]+?)\s*(?:\(([^()]+)\))?\s*", spirit_raw)
    if not spirit_match:
        return None

    spirit_name, aspect_name = spirit_match.groups()
    try:
        if aspect_name is not None:
            return Aspect(aspect_name)
        if spirit_name == "Any":
            return None
        return Spirit(spirit_name)
    except ValueError as err:
        raise OptionError(f"{spirit_raw} is not a valid spirit option") from err
