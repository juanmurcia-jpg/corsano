from dataclasses import dataclass, field
from typing import List, Tuple
import numpy as np


@dataclass
class ShiftCalendar:
    """
    Colombian agro-industrial shift calendar for Bajo Atrato (Escala B):
    - Staffed units (S1-S3, P-504): Mon-Sat, 06:00-18:00 (2 shifts x 6 h = 12 h/day).
    - Sundays (day_idx % 7 == 6): CLOSED for staffed units; 24/7 units continue running.
    - Public holidays (e.g., Monday of Week 3 -> day_idx = 14): CLOSED for staffed units.
    """
    shift_start_h: float = 6.0
    shift_end_h: float = 18.0
    closed_weekdays: Tuple[int, ...] = (6,)         # 0=Mon .. 6=Sun
    holiday_days: Tuple[int, ...] = (14,)           # Monday of Week 3 (day 15 in 1-based)

    def is_working_day(self, day_idx: int) -> bool:
        return (day_idx % 7 not in self.closed_weekdays) and (day_idx not in self.holiday_days)

    def is_staffed_open(self, t_h: float) -> bool:
        day_idx = int(t_h // 24.0)
        hod = t_h % 24.0
        return self.is_working_day(day_idx) and (self.shift_start_h <= hod < self.shift_end_h)

    def time_until_next_shift_start(self, t_h: float, min_remaining_h: float = 0.0) -> float:
        """
        Returns wait time [h] until staffed operations can start (requiring at least
        'min_remaining_h' inside the current shift window, or waiting for next working day 06:00).
        """
        day_idx = int(t_h // 24.0)
        hod = t_h % 24.0
        if self.is_working_day(day_idx):
            if hod < self.shift_start_h:
                return self.shift_start_h - hod
            if hod + min_remaining_h <= self.shift_end_h + 1e-6:
                return 0.0
        # Advance to next working day at shift_start_h
        d = day_idx + 1
        while not self.is_working_day(d):
            d += 1
        return (d * 24.0 + self.shift_start_h) - t_h


def generate_may_peak_arrivals(
    total_fruit_t: float = 640.0,
    horizon_days: int = 30,
    calendar: ShiftCalendar = None,
    seed: int = 2026,
    arrival_cv: float = 0.14,
) -> List[Tuple[float, float]]:
    """
    Generates realistic river/road pineapple delivery batches for the peak month of May (640 t,
    EVA 2022 Chocó) across working days (Mon-Sat, skipping Sundays/holidays), arriving around 06:00.
    Returns list of (arrival_time_h, mass_t).
    """
    cal = calendar or ShiftCalendar()
    rng = np.random.default_rng(seed)
    work_days = [d for d in range(horizon_days) if cal.is_working_day(d)]
    raw_weights = np.clip(rng.normal(1.0, arrival_cv, size=len(work_days)), 0.65, 1.40)
    daily_t = (raw_weights / np.sum(raw_weights)) * total_fruit_t
    arrivals = []
    for d, mass in zip(work_days, daily_t):
        # Arrival jitter 05:30 - 07:00
        t_arr = d * 24.0 + float(rng.uniform(5.5, 6.8))
        arrivals.append((t_arr, float(mass)))
    return arrivals
