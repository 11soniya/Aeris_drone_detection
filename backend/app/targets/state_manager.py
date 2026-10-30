from dataclasses import dataclass
from enum import StrEnum

class State(StrEnum):
    SEARCHING = "SEARCHING"
    DETECTED = "DETECTED"
    TRACKING = "TRACKING"
    SELECTED = "SELECTED"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    LOCKED = "LOCKED"
    TEMPORARILY_LOST = "TEMPORARILY_LOST"
    REACQUIRED = "REACQUIRED"
    REJECTED = "REJECTED"
    RELEASED = "RELEASED"

ALLOWED = {
    State.DETECTED: {State.TRACKING, State.RELEASED},
    State.TRACKING: {State.SELECTED, State.TEMPORARILY_LOST, State.RELEASED},
    State.SELECTED: {State.AWAITING_CONFIRMATION, State.RELEASED},
    State.AWAITING_CONFIRMATION: {State.LOCKED, State.REJECTED, State.TRACKING, State.TEMPORARILY_LOST, State.RELEASED},
    State.LOCKED: {State.TEMPORARILY_LOST, State.REJECTED, State.RELEASED},
    State.TEMPORARILY_LOST: {State.REACQUIRED, State.RELEASED},
    State.REACQUIRED: {State.LOCKED, State.TRACKING, State.REJECTED},
    State.REJECTED: {State.SELECTED, State.TEMPORARILY_LOST, State.RELEASED},
    State.RELEASED: {State.SELECTED, State.TEMPORARILY_LOST},
}

@dataclass
class Target:
    id: int
    state: State = State.DETECTED
    confirmed: bool = False
    resume_state: State = State.TRACKING

class StateManager:
    def __init__(self, emit):
        self.targets = {}
        self.selected_id = None
        self.emit = emit

    def transition(self, target, state, event="target_state_changed", operator=False):
        if state not in ALLOWED.get(target.state, set()):
            raise ValueError(f"Invalid transition: {target.state} → {state}")
        if state == State.LOCKED and not (operator or target.confirmed):
            raise ValueError("Explicit operator confirmation is required")
        old = target.state
        target.state = state
        self.emit(event, target.id, f"Drone #{target.id:02d}: {old} → {state}")

    def sync(self, tracks):
        current = {track.id for track in tracks}
        for target_id in list(self.targets):
            if target_id not in current:
                target = self.targets[target_id]
                if target.state != State.RELEASED:
                    self.transition(target, State.RELEASED, "target_expired")
                del self.targets[target_id]
                if self.selected_id == target_id:
                    self.selected_id = None
        for track in tracks:
            target = self.targets.get(track.id)
            if target is None:
                target = Target(track.id)
                self.targets[track.id] = target
                self.emit("target_detected", track.id, f"Drone #{track.id:02d} detected")
                self.transition(target, State.TRACKING, "tracking_started")
            if not track.visible and target.state != State.TEMPORARILY_LOST:
                target.resume_state = target.state
                self.transition(target, State.TEMPORARILY_LOST, "target_lost")
            elif track.visible and target.state == State.TEMPORARILY_LOST:
                self.transition(target, State.REACQUIRED, "target_reacquired")
                restored = State.LOCKED if target.confirmed else (
                    State.REJECTED if target.resume_state == State.REJECTED else State.TRACKING)
                self.transition(target, restored)
                if self.selected_id == target.id and not target.confirmed:
                    self.selected_id = None

    def get(self, target_id):
        if target_id not in self.targets:
            raise KeyError(target_id)
        return self.targets[target_id]

    def action(self, target_id, action):
        target = self.get(target_id)
        if action == "select":
            if target.state not in {State.TRACKING, State.REJECTED, State.RELEASED, State.LOCKED}:
                raise ValueError("Only a visible, unconfirmed track can be selected")
            if self.selected_id is not None:
                old = self.get(self.selected_id)
                if old.state == State.AWAITING_CONFIRMATION:
                    self.transition(old, State.TRACKING)
            self.selected_id = target_id
            if target.state == State.LOCKED:
                self.emit("target_selected", target.id, f"Drone #{target.id:02d}: confirmed track selected")
                return
            self.transition(target, State.SELECTED, "target_selected")
            self.transition(target, State.AWAITING_CONFIRMATION)
        elif action == "confirm":
            if self.selected_id != target_id or target.state != State.AWAITING_CONFIRMATION:
                raise ValueError("Select a visible target before confirming")
            for other in self.targets.values():
                if other.confirmed:
                    other.confirmed = False
                    self.transition(other, State.RELEASED, "target_released")
            self.transition(target, State.LOCKED, "target_confirmed", operator=True)
            target.confirmed = True
        elif action == "reject":
            if self.selected_id != target_id or target.state not in {State.AWAITING_CONFIRMATION, State.LOCKED}:
                raise ValueError("Only the selected, visible target can be rejected")
            self.transition(target, State.REJECTED, "target_rejected")
            target.confirmed = False
        elif action == "release":
            if target.state == State.RELEASED:
                raise ValueError("Target is already released")
            self.transition(target, State.RELEASED, "target_released")
            target.confirmed = False
            if self.selected_id == target_id:
                self.selected_id = None
        else:
            raise ValueError("Unknown operator action")

    def reset(self):
        for target in self.targets.values():
            if target.state != State.RELEASED:
                self.transition(target, State.RELEASED, "target_released")
        self.targets.clear()
        self.selected_id = None

