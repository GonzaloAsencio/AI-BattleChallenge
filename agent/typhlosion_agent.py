"""
Ethan's Typhlosion agent (typed cg-lib API).

Strategy (unchanged):
- Go second (first-turn attack advantage).
- Fill bench with Cyndaquil early, evolve to Typhlosion via Rare Candy (skip Quilava).
- Bench Goldeen -> Seaking for early prizes, stronger under Festival Grounds.
- Play all 4 Ethan's Adventures ASAP -- each one in discard = +60 damage.
- Typhlosion: 40 + 60 x (Adventures in discard) with 1 Fire Energy (x2 vs Fire-weak).
- Prize mapping: 2-2-2 (single-prize advantage vs ex decks).

This file uses the typed cg.api (to_observation_class + IntEnums + all_card_data),
mirroring the official reference agents. Scores encode ORDER OF EXECUTION within a
turn (evolve/play/attach high, attack low), not raw strength.
"""

from cg.api import (
    AreaType, CardType, EnergyType, Observation, SelectContext, OptionType,
    Card, Pokemon, all_card_data, to_observation_class,
)

# ── Card metadata table ─────────────────────────────────────────────────
card_table = {c.cardId: c for c in all_card_data()}

# ── Card IDs ─────────────────────────────────────────────────────────────
CYNDAQUIL  = 352
QUILAVA    = 353
TYPHLOSION = 354
GOLDEEN    = 100
SEAKING    = 240

FIRE_ENERGY = 2

ETHAN_ADVENTURE  = 1215
BOSS_ORDERS      = 1182
CARMINE          = 1192
LILLIE_DET       = 1227
LANA_AID         = 1184
BUDDY_POFFIN     = 1086
POKE_PAD         = 1152
RARE_CANDY       = 1079
NIGHT_STRETCHER  = 1097
SWITCH_CARD      = 1123
PRIME_CATCHER    = 1088
FESTIVAL_GROUNDS = 1245
BATTLE_CAGE      = 1264

BASICS     = frozenset({CYNDAQUIL, GOLDEEN})
EVOLUTIONS = frozenset({QUILAVA, TYPHLOSION, SEAKING})
KEY_RECOVERY = frozenset({TYPHLOSION, CYNDAQUIL, QUILAVA, SEAKING, GOLDEEN, FIRE_ENERGY})

TYPHLOSION_BASE   = 40
TYPHLOSION_BONUS  = 60
TYPHLOSION_ENERGY = 1


def load_deck(path: str) -> list[int]:
    with open(path) as f:
        return [int(line.strip()) for line in f if line.strip()]


def get_card(obs: Observation, area: AreaType, index: int, player_index: int) -> Pokemon | Card | None:
    """Safely extract a Card or Pokemon object from a specific zone."""
    ps = obs.current.players[player_index]
    match area:
        case AreaType.DECK:
            return obs.select.deck[index]
        case AreaType.HAND:
            return ps.hand[index]
        case AreaType.DISCARD:
            return ps.discard[index]
        case AreaType.ACTIVE:
            return ps.active[index]
        case AreaType.BENCH:
            return ps.bench[index]
        case AreaType.PRIZE:
            return ps.prize[index]
        case AreaType.STADIUM:
            return obs.current.stadium[index]
        case AreaType.LOOKING:
            return obs.current.looking[index]
        case _:
            return None


def is_supporter(card_id: int) -> bool:
    data = card_table.get(card_id)
    return data is not None and data.cardType == CardType.SUPPORTER


def is_energy(card_id: int) -> bool:
    data = card_table.get(card_id)
    return data is not None and data.cardType in (CardType.BASIC_ENERGY, CardType.SPECIAL_ENERGY)


def act(obs_dict: dict, deck: list[int]) -> list[int]:
    obs = to_observation_class(obs_dict)
    if obs.select is None:
        # Initial selection: return the 60-card deck.
        return deck

    select   = obs.select
    opts     = select.option
    context  = select.context
    state    = obs.current
    my_index = state.yourIndex
    op_index = 1 - my_index
    my_state = state.players[my_index]
    op_state = state.players[op_index]

    # ── Go second: answer the "go first?" question with NO ──────────────
    if context == SelectContext.IS_FIRST:
        no = next((i for i, o in enumerate(opts) if o.type == OptionType.NO), None)
        if no is not None:
            return [no]

    # ── Field / hand / discard tallies ──────────────────────────────────
    my_active = my_state.active[0] if my_state.active and my_state.active[0] else None
    my_bench  = my_state.bench or []
    my_hand   = my_state.hand or []

    active_id     = my_active.id if my_active else None
    active_energy = len(my_active.energies) if my_active else 0
    active_hp     = my_active.hp if my_active else 999
    active_max_hp = my_active.maxHp if my_active else 999

    op_active = op_state.active[0] if op_state.active and op_state.active[0] else None
    op_hp     = op_active.hp if op_active else 999
    op_bench  = op_state.bench or []

    bench_ids = [p.id for p in my_bench if p]
    hand_ids  = [c.id for c in my_hand if c]
    discard_ids = [c.id for c in my_state.discard]

    bench_count = len(my_bench)
    adventures_in_discard = discard_ids.count(ETHAN_ADVENTURE)
    base_typh_damage = TYPHLOSION_BASE + TYPHLOSION_BONUS * adventures_in_discard

    # Weakness-aware effective damage for the KO decision (the improvement).
    def effective_damage(base: int, defender: Pokemon | None) -> int:
        if defender is None:
            return base
        data = card_table.get(defender.id)
        dmg = base
        if data is not None:
            if data.weakness == EnergyType.FIRE:
                dmg *= 2
            elif data.resistance == EnergyType.FIRE:
                dmg = max(0, dmg - 30)
        return dmg

    stadium_id = state.stadium[0].id if state.stadium else 0
    festival_active = (stadium_id == FESTIVAL_GROUNDS)

    active_is_typhlosion = (active_id == TYPHLOSION)
    active_is_seaking    = (active_id == SEAKING)

    bench_has_seaking = SEAKING in bench_ids
    bench_has_goldeen = GOLDEEN in bench_ids

    bench_max_energy = max((len(p.energies) for p in my_bench if p), default=0)

    supporter_played = state.supporterPlayed
    energy_attached  = state.energyAttached
    turn             = state.turn
    op_prizes_left   = len(op_state.prize)
    my_prizes_left   = len(my_state.prize)
    no_draw          = (my_state.deckCount <= 1)

    # ── Item scoring ────────────────────────────────────────────────────
    def score_item(card_id: int) -> int:
        if card_id == BUDDY_POFFIN:
            if bench_ids.count(CYNDAQUIL) < 3 or SEAKING not in bench_ids:
                return 48000
            return 20000
        if card_id == POKE_PAD:
            if (TYPHLOSION not in bench_ids or QUILAVA not in bench_ids
                    or SEAKING not in bench_ids):
                return 42000
            return 15000
        if card_id == RARE_CANDY:
            has_cyndaquil = (CYNDAQUIL in bench_ids or active_id == CYNDAQUIL)
            if has_cyndaquil and TYPHLOSION not in bench_ids and active_id != TYPHLOSION:
                return 38000
            return -1
        if card_id == NIGHT_STRETCHER:
            if any(cid in KEY_RECOVERY for cid in discard_ids):
                return 30000
            return -1
        if card_id == SWITCH_CARD:
            active_is_weak = active_id in (CYNDAQUIL, QUILAVA)
            ready_seaking = any(
                p.id == SEAKING and len(p.energies) >= 1 for p in my_bench if p
            )
            ready_typhlosion = any(
                p.id == TYPHLOSION and len(p.energies) >= TYPHLOSION_ENERGY
                for p in my_bench if p
            )
            if active_is_weak and ready_seaking:
                return 45000
            if ready_typhlosion and adventures_in_discard >= 1:
                return 38000
            return -1
        if card_id == PRIME_CATCHER:
            if op_bench and adventures_in_discard >= 2:
                return 32000
            return -1
        if card_id == BATTLE_CAGE:
            return 5000
        return 8000

    # ── Supporter scoring ───────────────────────────────────────────────
    def score_supporter(card_id: int) -> int:
        hand_size = len(hand_ids)
        if card_id == ETHAN_ADVENTURE:
            # Must play before attacking (attacking ends the turn).
            return 91000 if adventures_in_discard < 4 else -1
        if card_id == BOSS_ORDERS:
            # Close out: drag a bench target we can KO when on last prizes.
            if op_bench and my_prizes_left <= 2:
                can_ko_bench = any(
                    p.hp <= effective_damage(base_typh_damage, p)
                    for p in op_bench if p
                )
                return 50000 if can_ko_bench else -1
            return -1
        if card_id == LANA_AID:
            recoverable = sum(1 for cid in discard_ids if cid in KEY_RECOVERY)
            return 28000 if recoverable >= 2 else -1
        if card_id == LILLIE_DET:
            if hand_size <= 3 or op_prizes_left == 6:
                return 26000
            return 12000
        if card_id == CARMINE:
            return 22000 if hand_size <= 2 else -1
        return 8000

    # ── Energy attach scoring ───────────────────────────────────────────
    def score_attach_energy(target: Pokemon, active: bool) -> int:
        e = len(target.energies)
        if target.id == TYPHLOSION:
            return 36000 if e < TYPHLOSION_ENERGY else -1
        if target.id == QUILAVA:
            # Pre-load so Typhlosion can attack the turn it evolves.
            return 32000 if e < TYPHLOSION_ENERGY else -1
        if target.id == SEAKING:
            if e < 2:
                return 30000 if festival_active else 20000
            return -1
        if active and e < 2:
            return 15000
        return -1

    # ── Card-selection scoring (search / discard / promote) ─────────────
    def score_card_selection(o, card) -> int:
        cid = card.id if card else None
        if cid is None:
            return 50

        # Promote a benched Pokemon to active (after KO / retreat).
        if context in (SelectContext.SWITCH, SelectContext.TO_ACTIVE):
            if o.playerIndex == my_index and isinstance(card, Pokemon):
                e = len(card.energies)
                if cid == SEAKING:
                    return 9500 if e >= 1 else 6000
                if cid == TYPHLOSION:
                    return 8500 if e >= TYPHLOSION_ENERGY else 3000
                if cid == QUILAVA:
                    return 2000
                if cid in (CYNDAQUIL, GOLDEEN):
                    return 100  # never promote basics if avoidable
                return 500 + e
            return 50

        # Setup: choose active / bench Pokemon.
        if context == SelectContext.SETUP_ACTIVE_POKEMON:
            if cid == CYNDAQUIL:
                return 1000
            if cid == GOLDEEN:
                return 500
            return 100
        if context == SelectContext.SETUP_BENCH_POKEMON:
            if cid == CYNDAQUIL:
                return 1000
            if cid == GOLDEEN and not bench_has_seaking and not bench_has_goldeen:
                return 500
            return 100

        # Buddy Poffin basket: basics to bench.
        if context == SelectContext.TO_BENCH:
            if cid == CYNDAQUIL:
                return 10000
            if cid == GOLDEEN and not bench_has_seaking and not bench_has_goldeen:
                return 8000
            return 1000

        # Search to hand (Poke Pad / Ethan's Adventure / Lana's Aid).
        if context == SelectContext.TO_HAND:
            has_rare_candy   = RARE_CANDY in hand_ids
            quilava_on_bench = QUILAVA in bench_ids
            cyndaquil_count  = bench_ids.count(CYNDAQUIL)
            if cid == CYNDAQUIL:
                if bench_count == 0:
                    return 15000
                if bench_count < 4 and cyndaquil_count < 3:
                    return 11000
                return 2000
            if cid == ETHAN_ADVENTURE:
                return 13000 if adventures_in_discard < 4 else 500
            if cid == QUILAVA:
                return 10000 if (cyndaquil_count > 0 and not has_rare_candy) else 6000
            if cid == TYPHLOSION:
                return 10000 if (has_rare_candy or quilava_on_bench) else 3000
            if cid == SEAKING:
                return 9000
            if cid == GOLDEEN:
                already = bench_has_seaking or bench_has_goldeen
                return 7000 if not already else 500
            if cid == FIRE_ENERGY:
                if not energy_attached and (TYPHLOSION in bench_ids or QUILAVA in bench_ids):
                    return 7500
                return 4000
            return 1000

        # Discard from hand (Lillie / Carmine): high score = prefer to discard.
        if context == SelectContext.DISCARD:
            if cid == ETHAN_ADVENTURE:
                return 9000   # we WANT Ethan's Adventure in the discard
            if cid == FIRE_ENERGY:
                return 4000
            if cid in (TYPHLOSION, SEAKING):
                return -5000  # never pitch the main attackers
            if cid in (CYNDAQUIL, QUILAVA, GOLDEEN):
                return 2000
            return 1000

        return 200

    # ── Score every option ──────────────────────────────────────────────
    scores: list[int] = []
    for o in opts:
        ot = o.type
        score = 0

        if ot == OptionType.NUMBER:
            score = o.number

        elif ot == OptionType.YES:
            score = 100

        elif ot == OptionType.NO:
            score = -1

        elif ot == OptionType.ATTACK:
            if active_is_typhlosion:
                dmg = effective_damage(base_typh_damage, op_active)
                if dmg >= op_hp:
                    score = 90000            # KO available
                elif dmg * 2 >= op_hp:
                    score = 72000            # 2HKO worth committing
                else:
                    score = -1
            elif active_is_seaking:
                score = 82000 if festival_active else 68000
            else:
                score = -1

        elif ot == OptionType.PLAY:
            card = get_card(obs, AreaType.HAND, o.index, my_index)
            cid = card.id if card else None
            data = card_table.get(cid)
            if cid in BASICS:
                if cid == CYNDAQUIL and bench_count < my_state.benchMax:
                    score = 20000
                elif (cid == GOLDEEN and not bench_has_seaking
                      and not bench_has_goldeen and bench_count < my_state.benchMax):
                    score = 15000
                else:
                    score = -1
            elif data is not None and data.cardType == CardType.SUPPORTER:
                score = -1 if supporter_played else score_supporter(cid)
            elif data is not None and data.cardType == CardType.ITEM:
                if no_draw and cid in (POKE_PAD, BUDDY_POFFIN):
                    score = -1
                else:
                    score = score_item(cid)
            elif data is not None and data.cardType == CardType.STADIUM:
                # Re-play a stadium only if a different one is in play.
                score = 4000 if (stadium_id != 0 and stadium_id != cid) else -1
                if stadium_id == 0:
                    score = 4000
            else:
                score = 500

        elif ot == OptionType.ATTACH:
            card = get_card(obs, o.area, o.index, my_index)
            target = get_card(obs, o.inPlayArea, o.inPlayIndex, my_index)
            if card is None or target is None:
                score = -1
            elif is_energy(card.id):
                score = score_attach_energy(target, o.inPlayArea == AreaType.ACTIVE)
            elif card_table.get(card.id) and card_table[card.id].cardType == CardType.TOOL:
                score = 30000  # tools attach freely
            else:
                score = 5000

        elif ot == OptionType.EVOLVE:
            evo = get_card(obs, o.area, o.index, my_index)
            target = get_card(obs, o.inPlayArea, o.inPlayIndex, my_index)
            evo_id = evo.id if evo else None
            target_id = target.id if target else None
            if evo_id == TYPHLOSION and target_id == QUILAVA:
                score = 96000
            elif evo_id == QUILAVA and target_id == CYNDAQUIL:
                score = 95000
            elif evo_id == SEAKING and target_id == GOLDEEN:
                score = 88000
            else:
                score = -1

        elif ot == OptionType.ABILITY:
            card = get_card(obs, o.area, o.index, my_index)
            if card and card.id == 1267:  # Lumiose City-style draw lock
                score = 1
            elif no_draw:
                score = 1
            else:
                score = 20000

        elif ot == OptionType.RETREAT:
            if active_id in (SEAKING, GOLDEEN) and active_energy >= 1 and active_hp > 30:
                score = -1
            else:
                bench_typh = next((p for p in my_bench if p and p.id == TYPHLOSION), None)
                typh_e = len(bench_typh.energies) if bench_typh else 0
                bench_sk = next((p for p in my_bench if p and p.id == SEAKING), None)
                sk_e = len(bench_sk.energies) if bench_sk else 0
                if bench_typh and typh_e >= TYPHLOSION_ENERGY and base_typh_damage >= op_hp:
                    score = 45000
                elif bench_sk and sk_e >= 1 and active_id not in (SEAKING, GOLDEEN):
                    score = 35000
                elif active_hp <= 30 and bench_max_energy >= 1:
                    score = 20000
                else:
                    score = -1

        elif ot == OptionType.END:
            score = 0

        elif ot == OptionType.CARD:
            card = get_card(obs, o.area, o.index, o.playerIndex)
            score = score_card_selection(o, card)

        elif ot in (OptionType.ENERGY, OptionType.ENERGY_CARD):
            # Discarding energy (retreat cost etc.): prefer our own, low priority.
            score = 10

        scores.append(score)

    # ── Pick: sort descending, honour minCount, drop negatives ──────────
    output: list[int] = []
    if scores:
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        for i in range(min(select.maxCount, len(order))):
            idx = order[i]
            if scores[idx] >= 0 or select.minCount > i:
                output.append(idx)
    if not output:
        end = next((i for i, o in enumerate(opts) if o.type == OptionType.END), 0)
        output = [end]
    return output
