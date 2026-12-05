import argparse
import copy
import math
import random
import sys
import time
from dataclasses import dataclass, field
EPS = 1e-9
@dataclass
class City:
    x: float
    y: float


@dataclass
class Village:
    x: float
    y: float
    population: int


@dataclass
class Helicopter:
    home_city: int
    wcap: float
    dcap: float
    fixed_cost: float
    alpha: float


@dataclass
class Drop:
    village_id: int
    dry: int
    wet: int
    other: int


@dataclass
class Trip:
    heli_id: int
    home_city: int
    drops: list[Drop] = field(default_factory=list)
    load_dry: int = 0
    load_wet: int = 0
    load_other: int = 0
    distance: float = 0.0

    @property
    def village_ids(self) -> list[int]:
        return [d.village_id for d in self.drops]

    def refresh(self, prob: "Problem") -> None:
        self.load_dry = sum(d.dry for d in self.drops)
        self.load_wet = sum(d.wet for d in self.drops)
        self.load_other = sum(d.other for d in self.drops)
        self.distance = prob.route_dist(self.home_city, self.village_ids)


class Problem:
    def __init__(self, path: str):
        tokens = open(path).read().split()
        self._it = iter(tokens)

        self.time_limit_min = self._num(float)
        self.d_max = self._num(float)
        (self.wd, self.vd,
         self.wp, self.vp,
         self.wo, self.vo) = (self._num(float) for _ in range(6))

        self.cities = [City(self._num(float), self._num(float))
                       for _ in range(self._num(int))]
        self.villages = [Village(self._num(float), self._num(float), self._num(int))
                         for _ in range(self._num(int))]
        self.helis = []
        for _ in range(self._num(int)):
            raw_home = self._num(int)
            wcap, dcap = self._num(float), self._num(float)
            fixed_cost, alpha = self._num(float), self._num(float)
            self.helis.append(Helicopter(raw_home - 1, wcap, dcap, fixed_cost, alpha))

        self.dist_cv = [[self._dist(c.x, c.y, v.x, v.y) for v in self.villages]
                        for c in self.cities]
        self.dist_vv = [[self._dist(a.x, a.y, b.x, b.y) for b in self.villages]
                        for a in self.villages]

    def _num(self, cast):
        try:
            return cast(next(self._it))
        except StopIteration:
            raise SystemExit("Input file ended unexpectedly — check the format.")

    @staticmethod
    def _dist(x1, y1, x2, y2) -> float:
        return math.hypot(x2 - x1, y2 - y1)

    def route_dist(self, home_city: int, village_ids: list[int]) -> float:

        if not village_ids:
            return 0.0
        d = self.dist_cv[home_city][village_ids[0]]
        for a, b in zip(village_ids, village_ids[1:]):
            d += self.dist_vv[a][b]
        d += self.dist_cv[home_city][village_ids[-1]]
        return d

    def village_value(self, pop: int, dry: int, wet: int, other: int) -> float:
    
        max_meals = 9 * pop
        wet_cred = min(wet, max_meals)
        dry_cred = min(dry, max_meals - wet_cred)
        oth_cred = min(other, pop)
        return dry_cred * self.vd + wet_cred * self.vp + oth_cred * self.vo

    def weight_of(self, dry: int, wet: int, other: int) -> float:
        return dry * self.wd + wet * self.wp + other * self.wo


def validate_and_score(prob: Problem, trips: list[Trip]):
    """Return (is_valid, objective_score). score = total value - total cost."""
    heli_dist = [0.0] * len(prob.helis)
    delivered = [[0, 0, 0] for _ in prob.villages]

    total_cost = 0.0
    for t in trips:
        if not (0 <= t.heli_id < len(prob.helis)) or not t.drops:
            return False, 0.0
        heli = prob.helis[t.heli_id]
        if t.home_city != heli.home_city:
            return False, 0.0
        if min(t.load_dry, t.load_wet, t.load_other) < 0:
            return False, 0.0
        if prob.weight_of(t.load_dry, t.load_wet, t.load_other) > heli.wcap + EPS:
            return False, 0.0

        dist = prob.route_dist(t.home_city, t.village_ids)
        if dist > heli.dcap + EPS:
            return False, 0.0
        heli_dist[t.heli_id] += dist
        if heli_dist[t.heli_id] > prob.d_max + EPS:
            return False, 0.0

        sum_d = sum(d.dry for d in t.drops)
        sum_w = sum(d.wet for d in t.drops)
        sum_o = sum(d.other for d in t.drops)
        for d in t.drops:
            if not (0 <= d.village_id < len(prob.villages)):
                return False, 0.0
            if min(d.dry, d.wet, d.other) < 0:
                return False, 0.0
            delivered[d.village_id][0] += d.dry
            delivered[d.village_id][1] += d.wet
            delivered[d.village_id][2] += d.other
        if sum_d > t.load_dry or sum_w > t.load_wet or sum_o > t.load_other:
            return False, 0.0

        total_cost += heli.fixed_cost + heli.alpha * dist

    total_val = 0.0
    for v, village in enumerate(prob.villages):
        dry, wet, other = delivered[v]
        if dry + wet > 9 * village.population or other > village.population:
            return False, 0.0
        total_val += prob.village_value(village.population, dry, wet, other)

    return True, total_val - total_cost


def unmet_demand(prob: Problem, trips: list[Trip]) -> list[list[int]]:
    """Per village: [unmet meals (dry+wet), unmet other packets]."""
    unmet = [[9 * v.population, v.population] for v in prob.villages]
    for t in trips:
        for d in t.drops:
            unmet[d.village_id][0] -= d.dry + d.wet
            unmet[d.village_id][1] -= d.other
    return unmet


def heli_used_dist(prob: Problem, trips: list[Trip]) -> list[float]:
    used = [0.0] * len(prob.helis)
    for t in trips:
        used[t.heli_id] += t.distance
    return used


def construct_multi_stop_trip(prob: Problem, h: int, unmet: list[list[int]],
                              rem_dmax: float) -> Trip | None:
    """Greedily build one profitable multi-stop trip for helicopter h.

    At each step, try appending every unvisited village to the route, pack it
    greedily by packet value-per-weight, and keep the village with the best
    marginal profit per added distance. Stop when nothing profitable remains.
    """
    heli = prob.helis[h]
    home = heli.home_city
    max_trip_dist = min(heli.dcap, rem_dmax)

    weights = (prob.wd, prob.wp, prob.wo)
    values = (prob.vd, prob.vp, prob.vo)
    order = sorted(range(3), key=lambda t: values[t] / weights[t], reverse=True)

    drops: list[Drop] = []
    visited = [False] * len(prob.villages)
    rem_weight = heli.wcap
    tot = [0, 0, 0]
    tot_reward = 0.0

    while rem_weight > EPS and len(drops) < len(prob.villages):
        best_choice = None          # (ratio, village_id, pack)
        best_ratio = 0.0

        for v in range(len(prob.villages)):
            if visited[v] or unmet[v][0] + unmet[v][1] <= 0:
                continue

            ids = [d.village_id for d in drops] + [v]
            new_dist = prob.route_dist(home, ids)
            if new_dist > max_trip_dist + EPS:
                continue
            prev_dist = prob.route_dist(home, [d.village_id for d in drops]) if drops else 0.0
            added_dist = new_dist - prev_dist

            temp_w = rem_weight
            meals_left, other_left = unmet[v]
            pack = [0, 0, 0]
            for pt in order:
                by_weight = math.floor((temp_w + EPS) / weights[pt])
                by_demand = other_left if pt == 2 else meals_left
                take = min(by_weight, by_demand)
                if take > 0:
                    pack[pt] = take
                    temp_w -= take * weights[pt]
                    if pt == 2:
                        other_left -= take
                    else:
                        meals_left -= take

            if sum(pack) == 0:
                continue

            reward = sum(pack[i] * values[i] for i in range(3))
            added_cost = (heli.fixed_cost if not drops else 0.0) + heli.alpha * added_dist
            marginal_profit = reward - added_cost
            if marginal_profit > 0.0:
                ratio = marginal_profit / max(added_dist, 0.1)
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_choice = (v, pack)

        if best_choice is None:
            break

        v, pack = best_choice
        visited[v] = True
        drops.append(Drop(v, pack[0], pack[1], pack[2]))
        for i in range(3):
            tot[i] += pack[i]
        rem_weight -= sum(pack[i] * weights[i] for i in range(3))
        tot_reward += sum(pack[i] * values[i] for i in range(3))

    if not drops:
        return None

    trip = Trip(heli_id=h, home_city=home, drops=drops)
    trip.refresh(prob)

    final_cost = heli.fixed_cost + heli.alpha * trip.distance
    if tot_reward <= final_cost:
        return None
    return trip


def generate_initial_plan(prob: Problem) -> list[Trip]:
    """Repeatedly add the single most distance-efficient profitable trip
    (across all helicopters) until no more are possible."""
    trips: list[Trip] = []
    unmet = unmet_demand(prob, trips)
    used = [0.0] * len(prob.helis)

    while True:
        best_trip, best_eff, best_h = None, 0.0, -1
        for h in range(len(prob.helis)):
            rem = prob.d_max - used[h]
            if rem <= EPS:
                continue
            cand = construct_multi_stop_trip(prob, h, unmet, rem)
            if cand is None:
                continue
            reward = cand.load_dry * prob.vd + cand.load_wet * prob.vp + cand.load_other * prob.vo
            cost = prob.helis[h].fixed_cost + prob.helis[h].alpha * cand.distance
            eff = (reward - cost) / max(cand.distance, 0.1)
            if eff > best_eff:
                best_trip, best_eff, best_h = cand, eff, h
        if best_trip is None:
            break
        trips.append(best_trip)
        used[best_h] += best_trip.distance
        for d in best_trip.drops:
            unmet[d.village_id][0] -= d.dry + d.wet
            unmet[d.village_id][1] -= d.other
    return trips


def move_add_trip(prob, trips, rng):
    h = rng.randrange(len(prob.helis))
    rem = prob.d_max - heli_used_dist(prob, trips)[h]
    if rem <= EPS:
        return
    trip = construct_multi_stop_trip(prob, h, unmet_demand(prob, trips), rem)
    if trip:
        trips.append(trip)


def move_remove_trip(prob, trips, rng):
    if trips:
        del trips[rng.randrange(len(trips))]


def move_reorder_route(prob, trips, rng):
    candidates = [t for t in trips if len(t.drops) >= 2]
    if not candidates:
        return
    t = rng.choice(candidates)
    i, j = rng.sample(range(len(t.drops)), 2)
    t.drops[i], t.drops[j] = t.drops[j], t.drops[i]
    t.refresh(prob)


def move_merge_trips(prob, trips, rng):
    if len(trips) < 2:
        return
    i, j = rng.sample(range(len(trips)), 2)
    t1, t2 = trips[i], trips[j]
    if t1.heli_id != t2.heli_id:
        return
    heli = prob.helis[t1.heli_id]
    merged_drops = t1.drops + t2.drops
    merged_weight = prob.weight_of(t1.load_dry + t2.load_dry,
                                   t1.load_wet + t2.load_wet,
                                   t1.load_other + t2.load_other)
    if merged_weight > heli.wcap + EPS:
        return
    new_dist = prob.route_dist(t1.home_city, [d.village_id for d in merged_drops])
    if new_dist > heli.dcap + EPS:
        return
    t1.drops = merged_drops
    t1.refresh(prob)
    del trips[j]


def move_reassign_heli(prob, trips, rng):
    if not trips or len(prob.helis) < 2:
        return
    t = rng.choice(trips)
    new_h = rng.randrange(len(prob.helis))
    if new_h == t.heli_id:
        return
    t.heli_id = new_h
    t.home_city = prob.helis[new_h].home_city
    t.refresh(prob)


def write_output(prob: Problem, trips: list[Trip], filename: str) -> None:
    lines = []
    for h, heli in enumerate(prob.helis):
        h_trips = [t for t in trips if t.heli_id == h]
        lines.append(f"{h + 1} {len(h_trips)}")
        for t in h_trips:
            parts = [str(t.load_dry), str(t.load_wet),
                     str(t.load_other), str(len(t.drops))]
            for d in t.drops:
                parts += [str(d.village_id + 1), str(d.dry), str(d.wet), str(d.other)]
            lines.append(" ".join(parts))
        lines.append("-1")
    with open(filename, "w") as fp:
        fp.write("\n".join(lines) + "\n")



@dataclass
class AnnealConfig:
    temp_start: float = 50.0
    temp_end: float = 0.05
    time_margin_sec: float = 1.5
    min_budget_sec: float = 0.5
    checkpoint_sec: float = 1.0

    move_weights: tuple = (("add", 3), ("merge", 2), ("reorder", 2),
                           ("reassign", 2), ("remove", 1))


def _weighted_move(rng, weights):
    total = sum(w for _, w in weights)
    r = rng.uniform(0, total)
    acc = 0.0
    for name, w in weights:
        acc += w
        if r <= acc:
            return name
    return weights[-1][0]


def simulated_annealing(prob: Problem, trips: list[Trip], output_path: str,
                        cfg: AnnealConfig, rng: random.Random):
    budget = max(cfg.min_budget_sec, prob.time_limit_min * 60.0 - cfg.time_margin_sec)
    start = time.perf_counter()

    ok, current_score = validate_and_score(prob, trips)
    assert ok, "greedy seed plan must be valid"
    best = copy.deepcopy(trips)
    best_score = current_score
    write_output(prob, best, output_path)

    moves = {"add": move_add_trip, "merge": move_merge_trips,
             "reorder": move_reorder_route, "reassign": move_reassign_heli,
             "remove": move_remove_trip}

    iterations = 0
    last_checkpoint = 0.0
    while True:
        elapsed = time.perf_counter() - start
        if elapsed >= budget:
            break
        progress = elapsed / budget
        temp = cfg.temp_start * (cfg.temp_end / cfg.temp_start) ** progress

        neighbor = copy.deepcopy(trips)
        moves[_weighted_move(rng, cfg.move_weights)](prob, neighbor, rng)

        ok, cand_score = validate_and_score(prob, neighbor)
        if ok:
            delta = cand_score - current_score
            if delta > 0.0 or rng.random() < math.exp(delta / temp):
                trips = neighbor
                current_score = cand_score

                if cand_score > best_score:
                    best = copy.deepcopy(trips)
                    best_score = cand_score
                    if elapsed - last_checkpoint >= cfg.checkpoint_sec:
                        write_output(prob, best, output_path)
                        last_checkpoint = elapsed
        iterations += 1

    write_output(prob, best, output_path)
    return best_score, iterations, time.perf_counter() - start



def main() -> int:
    parser = argparse.ArgumentParser(description="Helicopter food-drop optimizer")
    parser.add_argument("input", help="problem instance file")
    parser.add_argument("output", help="where to write the solution")
    parser.add_argument("--seed", type=int, default=None,
                        help="random seed for reproducible runs")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    prob = Problem(args.input)
    cfg = AnnealConfig()

    trips = generate_initial_plan(prob)
    best_score, iterations, elapsed = simulated_annealing(prob, trips, args.output, cfg, rng)

    print(f"Local Search (Simulated Annealing) completed in {elapsed:.2f}s ({iterations} iterations)")
    print(f"Best Valid Objective Score: {best_score:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
