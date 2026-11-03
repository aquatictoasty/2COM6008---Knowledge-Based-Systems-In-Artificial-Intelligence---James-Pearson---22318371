"""Create the facts collected during one home internet diagnosis."""

FACT_NAMES = [
    "router_power",
    "restart_fixed",
    "broadband_light",
    "internet_light",
    "modem_ont_present",
    "modem_ont_light",
    "cables_secure",
    "device_scope",
    "wired_works",
    "wifi_works",
    "dial_tone_ok",
    "microfilter_fitted",
    "ont_los_light",
    "outage_page",
    "outage_reports_present",
    "account_overdue",
    "device_fails_elsewhere",
    "wifi_password",
    "slowdown_during_heavy_use",
    "peak_time_slowdown",
    "device_far",
    "nearby_interference",
    "separate_modem_restart_fixed",
    "dsl_sync_drops",
    "single_device_scope",
    "wireless_path_problem",
]

def new_facts():
    """Return a fresh set of facts. None means that no answer was recorded."""
    facts = {}
    for name in FACT_NAMES:
        facts[name] = None
    return facts
