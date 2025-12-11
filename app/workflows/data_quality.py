import random

def profile_data(state):
    # Mock profiling
    data_points = state.get("data_points", 100)
    return {"profile": f"Data has {data_points} rows"}

def identify_anomalies(state):
    # Mock anomaly count (random decreasing)
    prev_anomalies = state.get("anomaly_count", 20)
    # Reduce anomalies by random amount to simulate cleaning
    new_anomalies = max(0, prev_anomalies - random.randint(1, 5))
    return {"anomaly_count": new_anomalies}

def generate_rules(state):
    count = state.get("anomaly_count", 0)
    rules = [f"Rule_{i}" for i in range(count)]
    return {"rules": rules}

def apply_rules(state):
    # Does nothing but log
    return {"status": "rules_applied"}

def anomaly_condition(state) -> str:
    if state.get("anomaly_count", 0) <= 2:
        return None # End
    return "profile_data" # Loop back to start? or identify_anomalies?
    # Usually: Profile -> Identify -> Generate -> Apply -> (Loop to Identify?)
    # "Loop until anomaly count is small". If we apply rules, anomalies should go down.
    # So we should re-identify.
    # We will loop back to identify_anomalies.
