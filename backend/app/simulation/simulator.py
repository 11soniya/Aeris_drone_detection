def simulate(targets, width, height, enabled=True):
    locked = next((t for t in targets if t["state"] == "LOCKED" and t["visible"]), None)
    return {
        "enabled": enabled,
        "active": bool(enabled and locked),
        "label": "SIMULATION: CAMERA TRACKING TARGET" if enabled and locked else "SIMULATION: CAMERA IDLE",
        "target_id": locked["id"] if enabled and locked else None,
        "position": [locked["center"][0] / width, locked["center"][1] / height]
                    if enabled and locked else [.5, .5],
        "hardware_connected": False,
    }

