def load_deck(path: str) -> list[int]:
    with open(path) as f:
        return [int(line.strip()) for line in f if line.strip()]


# Option types observed from the game engine
_ATTACK = 13
_ATTACH = 8
_PLAY   = 7
_BENCH  = 9   # place Basic Pokemon on bench during main phase
_END    = 14
_YES    = 1


def act(obs: dict, deck: list[int]) -> list[int]:
    if obs["select"] is None:
        return deck

    sel      = obs["select"]
    opts     = sel["option"]
    sel_type = sel["type"]
    context  = sel.get("context", 0)
    min_c    = max(sel.get("minCount", 1), 1)
    max_c    = sel.get("maxCount", 1)

    # YES/NO prompt
    if sel_type == 9:
        # Context 41 = choose who goes first. Going second is better (can attack T1).
        if context == 41:
            no = next((i for i, o in enumerate(opts) if o["type"] != _YES), 1)
            return [no]
        yes = next((i for i, o in enumerate(opts) if o["type"] == _YES), 0)
        return [yes]

    # Setup: place active Pokemon — pick first option
    if context == 1:
        return [0]

    # Setup: place bench Pokemon — fill bench
    if context == 2:
        return list(range(min(max_c, len(opts))))

    # Main turn decision
    if sel_type == 0:
        attacks  = [i for i, o in enumerate(opts) if o["type"] == _ATTACK]
        attaches = [i for i, o in enumerate(opts) if o["type"] == _ATTACH]
        plays    = [i for i, o in enumerate(opts) if o["type"] == _PLAY]
        benches  = [i for i, o in enumerate(opts) if o["type"] == _BENCH]
        end      = next((i for i, o in enumerate(opts) if o["type"] == _END), len(opts) - 1)

        current        = obs.get("current") or {}
        energy_attached = current.get("energyAttached", False)

        if attacks:
            return [attacks[-1]]
        if attaches and not energy_attached:
            return [attaches[0]]
        if plays:
            return [plays[0]]
        if benches:
            return [benches[0]]
        return [end]

    # Fallback: pick first N valid options
    return list(range(min(min_c, max_c, len(opts))))
