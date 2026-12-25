from dataclasses import dataclass


@dataclass
class DispatchConfig:
    """
    INOSIM VBA-style Operational Dispatching & Resource Rules for Scale B (6,146 t/yr).
    """
    scenario_name: str = "Base DES (Sin Peak-Shaving)"
    # Resource capacities
    cip_skids: int = 1                         # Shared CIP station pool (1 vs 2 skids)
    operators_per_shift: int = 6               # Staffed operators available concurrently in shift
    fruit_hopper_cap_t: float = 95.0           # Fresh fruit reception hopper capacity [t]
    fruit_shelf_life_h: float = 72.0           # Perishability ceiling in Chocó climate [h]
    must_store_cap_L: float = 10000.0          # P-205 aseptic must tank [L]
    permeate_store_cap_L: float = 6000.0       # P-401 UF-2 permeate tank [L]
    uf2_cold_buffer_L: float = 500.0           # Refrigerated holding buffer before P-306 (500 L = 1 batch; 1500 L = 3 batches)

    # ZNI Electrical Peak-Shaving Rules (VBA-style dispatch)
    enable_load_shedding: bool = False         # If True, defers non-critical loads (P-504, P-301, P-209) when power > cap
    zni_power_cap_kw: float = 95.0             # Target ZNI genset / PV inverter ceiling [kWe]
    stagger_s3_delay_h: float = 0.0            # Intentional offset [h] of S3 Bromelain line vs S2 Wine line
    defer_ptar_offpeak: bool = False           # Run P-504 electrocoagulation only when ZNI load < cap

    # Stochastic Variability & Faults (INOSIM MTBF/MTTR + ZNI Outages)
    enable_stochastic_kinetics: bool = True    # Sample P-206 (mu_max, X0) from v4.0 identifiability band
    enable_mechanical_faults: bool = True      # Random pump/press minor breakdowns (MTBF/MTTR)
    enable_zni_blackouts: bool = True          # Random Chocó ZNI grid/genset blackouts hitting P-404
    zni_outages_per_month: float = 4.0         # Mean ZNI blackout events per month
    backup_genset_fail_prob: float = 0.25      # Probability backup transfer takes >30 s (45 s -> P-404 zero-run!)
    p404_restart_downtime_h: float = 36.0      # Culture re-inoculation & ramp downtime after a zero-run [h]
    include_monday_holiday: bool = True        # Week 3 Monday holiday (day 15) stress test on arrivals/calendar
    extraordinary_holiday_shift: bool = False  # If True, opens plant on Monday holiday to process queued Saturday fruit (CRN!)
    # Reviewer 2 Major Fix #4 (Quality HACCP & Chocó Fluvial Logistics)
    uf2_buffer_temp_c: float = 4.0             # Refrigerated holding temperature before P-306 [C] (4 C vs 25 C ambient)
    bromelain_haccp_max_h: float = 48.0        # HACCP residence ceiling for refrigerated bromelain retentate [h]
    fluvial_transit_h_mean: float = 0.0        # Mean river/road transit time already consumed before plant gate [h] (0=legacy; 16=Chocó realistic)
    fluvial_transit_h_std: float = 4.0         # Std dev of fluvial transit time [h]
    # Stage-1 -> Stage-2 Topology Validation Flags (v6.1 — defaults preserve v5.0-v5.3 100%)
    bypass_bromelain: bool = False             # True -> skips P-304/P-305/P-306; S-304 (4,602 L) feeds S4 directly
    wine_bulk_bib: bool = False                # True -> replaces P-209 750mL glass bottling with fast BiB filling
    p404_resized_8m3: bool = False             # True -> upgrades P-404 to 8 m3 (9.6 kW air, 22.3 h) & P-402 to 2x6 m3
    boiler_enabled: bool = True                # False -> SoloGLP (removes P-503 3.0 kW aux continuous load)
    # Stage-2 Closed-Loop Validation of v6.4 Specialty Portfolio (Step 3 — Reviewer 2)
    enable_v64_specialties: bool = False       # True -> activates P-210 (W1 Dealc), P-211 (Tunnel Past.), P-407 (V1 Glaze), P-408 (V2/3 Oak)
    share_w1_dealc: float = 0.30               # Pulp/wine fraction routed to W1 dealcoholization (<0.5% v/v)
    share_v1_glaze: float = 0.30               # Base vinegar fraction routed to V1 balsamic glaze (1.25x vol)
    share_v23_oak: float = 0.30                # Base vinegar fraction routed to V2/V3 oak+fiber vinegar (0.98x vol)
    defer_specialties_offpeak: bool = False    # VBA rule: run P-210 (vacuum+chiller), P-407, P-408 under ZNI power cap / night valley
    oak_tank_battery_m3: float = 48.0          # SS316L maturation battery nominal capacity [m3] (38.3 m3 annual avg vs May peak!)
    seed: int = 2026
