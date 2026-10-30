import math
import numpy as np

def estimate(history, horizon=1.5):
    points = list(history)
    velocity = np.zeros(2)
    recent = points[-15:]
    if len(recent) >= 2:
        values = np.asarray(recent, dtype=float)
        times = values[:, 0] - values[-1, 0]
        centered = times - times.mean()
        denominator = float(centered @ centered)
        if denominator > 1e-9:
            velocity = centered @ values[:, 1:] / denominator
    center = np.array(points[-1][1:]) if points else np.zeros(2)
    return {
        "label": "Image-space trajectory estimate",
        "history": [[p[1], p[2]] for p in points],
        "predicted": [(center + velocity * step).round(2).tolist()
                      for step in np.linspace(0, horizon, 9)],
        "velocity": velocity.round(2).tolist(),
        "speed": round(float(np.linalg.norm(velocity)), 2),
        "direction": round(math.degrees(math.atan2(velocity[1], velocity[0])) % 360, 1),
        "horizon": horizon,
    }

