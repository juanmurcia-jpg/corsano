import heapq
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple


@dataclass
class StateInterval:
    equip_id: str
    unit_slot: str
    section: str
    state: str          # 'PROCESSING', 'CIP', 'WAITING_RESOURCE', 'BLOCKED', 'DOWNTIME', 'IDLE'
    batch_id: int
    start_h: float
    end_h: float
    power_kw: float = 0.0
    cooling_kw: float = 0.0
    note: str = ""


class Event:
    """Discrete-event future object (SimPy-style)."""
    def __init__(self, env: "DESEnvironment"):
        self.env = env
        self.triggered = False
        self.value: Any = None
        self.callbacks: List[Callable] = []

    def succeed(self, value: Any = None) -> None:
        if self.triggered:
            return
        self.triggered = True
        self.value = value
        for cb in self.callbacks:
            self.env.schedule_now(cb, self)
        self.callbacks.clear()


class DESEnvironment:
    """Lightweight heap-driven Discrete-Event Simulation engine (zero external dependencies)."""
    def __init__(self):
        self.now: float = 0.0
        self._queue: List[Tuple[float, int, Callable, Tuple]] = []
        self._seq: int = 0
        self.state_log: List[StateInterval] = []
        self.event_log: List[Dict[str, Any]] = []

    def schedule(self, delay: float, callback: Callable, *args) -> None:
        if delay < 0:
            delay = 0.0
        self._seq += 1
        heapq.heappush(self._queue, (self.now + delay, self._seq, callback, args))

    def schedule_now(self, callback: Callable, *args) -> None:
        self.schedule(0.0, callback, *args)

    def timeout(self, delay: float, value: Any = None) -> Event:
        ev = Event(self)
        self.schedule(delay, ev.succeed, value)
        return ev

    def process(self, generator: Generator) -> Event:
        done_ev = Event(self)

        def _step(prev_ev: Optional[Event] = None):
            try:
                val = prev_ev.value if prev_ev is not None else None
                next_ev = generator.send(val) if prev_ev is not None else next(generator)
            except StopIteration as stop:
                done_ev.succeed(stop.value)
                return
            if not isinstance(next_ev, Event):
                raise TypeError(f"DES process yielded non-Event object: {type(next_ev)}")
            if next_ev.triggered:
                self.schedule_now(_step, next_ev)
            else:
                next_ev.callbacks.append(_step)

        self.schedule_now(_step, None)
        return done_ev

    def log_state(
        self,
        equip_id: str,
        unit_slot: str,
        section: str,
        state: str,
        batch_id: int,
        start_h: float,
        end_h: float,
        power_kw: float = 0.0,
        cooling_kw: float = 0.0,
        note: str = "",
    ) -> None:
        if end_h > start_h + 1e-6:
            self.state_log.append(StateInterval(
                equip_id=equip_id, unit_slot=unit_slot, section=section,
                state=state, batch_id=batch_id, start_h=start_h, end_h=end_h,
                power_kw=power_kw, cooling_kw=cooling_kw, note=note
            ))

    def log_event(self, category: str, unit: str, batch_id: int, message: str, value: float = 0.0) -> None:
        self.event_log.append({
            "time_h": round(self.now, 2),
            "day": int(self.now // 24) + 1,
            "category": category,
            "unit": unit,
            "batch_id": batch_id,
            "message": message,
            "value": round(value, 3),
        })

    def run(self, until: float) -> None:
        while self._queue:
            t_ev, _, cb, args = self._queue[0]
            if t_ev > until:
                break
            heapq.heappop(self._queue)
            self.now = t_ev
            cb(*args)
        self.now = until


class PriorityPool:
    """
    INOSIM-style Priority Resource Pool (for Equipment Pools, CIP Skids, and Operators).
    Tracks exact unit slot assignment (e.g., P-206 vs STG01>>P-206) and queue wait times.
    """
    def __init__(self, env: DESEnvironment, name: str, capacity: int = 1, slot_names: Optional[List[str]] = None):
        self.env = env
        self.name = name
        self.capacity = capacity
        self.free_slots: List[str] = list(slot_names) if slot_names else (
            [name] if capacity == 1 else [name] + [f"STG{i:02d}>>{name}" for i in range(1, capacity)]
        )
        self._waiters: List[Tuple[int, int, Event]] = []
        self._seq: int = 0
        self.total_wait_h: float = 0.0
        self.wait_count: int = 0

    def request(self, priority: int = 10) -> Event:
        ev = Event(self.env)
        if self.free_slots:
            slot = self.free_slots.pop(0)
            ev.succeed(slot)
        else:
            self._seq += 1
            heapq.heappush(self._waiters, (priority, self._seq, ev))
        return ev

    def release(self, slot: str) -> None:
        if self._waiters:
            _, _, ev = heapq.heappop(self._waiters)
            ev.succeed(slot)
        else:
            self.free_slots.append(slot)


class FiniteBuffer:
    """
    INOSIM-style Finite Tank / Buffer (equivalent to simpy.Container) with exact
    level trajectory logging and blocking/starving coordination.
    """
    def __init__(self, env: DESEnvironment, name: str, capacity: float, init_level: float = 0.0, unit: str = "L"):
        self.env = env
        self.name = name
        self.capacity = float(capacity)
        self.level = float(init_level)
        self.unit = unit
        self._put_waiters: List[Tuple[int, float, Event]] = []
        self._get_waiters: List[Tuple[int, float, Event]] = []
        self._seq: int = 0
        self.history_t: List[float] = [0.0]
        self.history_lvl: List[float] = [float(init_level)]

    def _record(self) -> None:
        self.history_t.append(self.env.now)
        self.history_lvl.append(self.level)

    def put(self, amount: float) -> Event:
        ev = Event(self.env)
        if self.level + amount <= self.capacity + 1e-6:
            self.level += amount
            self._record()
            ev.succeed(amount)
            self._trigger_getters()
        else:
            self._seq += 1
            self._put_waiters.append((self._seq, amount, ev))
        return ev

    def get(self, amount: float) -> Event:
        ev = Event(self.env)
        if self.level + 1e-6 >= amount:
            self.level = max(0.0, self.level - amount)
            self._record()
            ev.succeed(amount)
            self._trigger_putters()
        else:
            self._seq += 1
            self._get_waiters.append((self._seq, amount, ev))
        return ev

    def _trigger_getters(self) -> None:
        remaining = []
        for seq, amt, ev in self._get_waiters:
            if not ev.triggered and self.level + 1e-6 >= amt:
                self.level = max(0.0, self.level - amt)
                self._record()
                ev.succeed(amt)
            else:
                remaining.append((seq, amt, ev))
        self._get_waiters = remaining

    def _trigger_putters(self) -> None:
        remaining = []
        for seq, amt, ev in self._put_waiters:
            if not ev.triggered and self.level + amt <= self.capacity + 1e-6:
                self.level += amt
                self._record()
                ev.succeed(amt)
                self._trigger_getters()
            else:
                remaining.append((seq, amt, ev))
        self._put_waiters = remaining
