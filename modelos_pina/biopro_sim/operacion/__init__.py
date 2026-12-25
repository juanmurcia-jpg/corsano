"""Operation layer: discrete-event simulation of the peak month (own SimPy-style kernel, finite buffers, dispatch
rules, Monte Carlo with common random numbers), the batch scheduler that reads each unit's recipe (EOC), and the
12-month seasonal programme. Formerly biopro_sim/des/ and biopro_sim/scheduling/, moved unchanged."""
from .kernel import DESEnvironment, PriorityPool, FiniteBuffer, StateInterval
from .calendar import ShiftCalendar, generate_may_peak_arrivals
from .dispatch_rules import DispatchConfig
from .engine import LivePowerTracker, DESSimulationResult, run_des_peak_month
from .des_plots import plot_des_gantt_and_states, plot_des_zni_peakshaving_and_buffers
from .mc_des import (
    KPIStats, PairedDiffStats, MCScenarioDESResult, KPI_META,
    run_des_monte_carlo_suite, plot_mc_des_dashboard
)
from .scheduler import BatchScheduler, ScheduledEvent, BottleneckReport
from .eoc_plot import plot_eoc_gantt, plot_utility_profiles
from .seasonal import EVA_2022_MONTHLY_FRUIT_T, SeasonalSimulationResult, run_seasonal_12m_simulation, plot_seasonal_dashboard
