import pytest
from app.targets.state_manager import StateManager, State, Target
from app.vision.tracker import MotionTracker
from app.vision.detector import Detection
from app.simulation.simulator import simulate

def setup():
    events = []
    state = StateManager(lambda *event: events.append(event))
    tracker = MotionTracker()
    tracks = tracker.update([Detection([0,0,10,10], .999)], 0)
    state.sync(tracks)
    return state, tracker, events

def test_detection_cannot_lock_by_itself():
    state, _, _ = setup()
    assert state.get(1).state == State.TRACKING
    with pytest.raises(ValueError): state.action(1, "confirm")
    with pytest.raises(ValueError): state.transition(Target(99), State.LOCKED, operator=True)
    with pytest.raises(ValueError): state.transition(state.get(1), State.LOCKED)

def test_confirmation_requires_selected_pending_target():
    state, _, _ = setup()
    state.action(1, "select")
    assert state.get(1).state == State.AWAITING_CONFIRMATION
    with pytest.raises(ValueError): state.transition(state.get(1), State.LOCKED)
    state.action(1, "confirm")
    assert state.get(1).state == State.LOCKED
    assert state.get(1).confirmed
    with pytest.raises(ValueError): state.action(1, "confirm")

def test_confirmed_loss_and_reacquisition():
    state, tracker, events = setup()
    state.action(1,"select")
    state.action(1,"confirm")
    state.sync(tracker.update([],1))
    assert state.get(1).state == State.TEMPORARILY_LOST
    with pytest.raises(ValueError): state.action(1,"confirm")
    state.sync(tracker.update([Detection([1,0,11,10], .9)],2))
    assert state.get(1).state == State.LOCKED
    assert "target_reacquired" in [e[0] for e in events]
    assert "target_lost" in [e[0] for e in events]

def test_pending_loss_requires_new_review():
    state, tracker, _ = setup()
    state.action(1,"select")
    state.sync(tracker.update([],1))
    state.sync(tracker.update([Detection([1,0,11,10], .9)],2))
    assert state.get(1).state == State.TRACKING
    assert state.selected_id is None
    with pytest.raises(ValueError): state.action(1,"confirm")

def test_reject_release_and_reselect():
    state, _, _ = setup()
    state.action(1,"select")
    state.action(1,"reject")
    assert state.get(1).state == State.REJECTED
    assert not state.get(1).confirmed
    with pytest.raises(ValueError): state.action(1,"confirm")
    state.action(1,"release")
    assert state.get(1).state == State.RELEASED
    state.action(1,"select")
    state.action(1,"confirm")
    assert state.get(1).confirmed

def test_expiry_never_autoconfirms_replacement():
    state, tracker, _ = setup()
    state.action(1,"select")
    state.action(1,"confirm")
    state.sync(tracker.update([],4))
    assert state.targets == {}
    state.sync(tracker.update([Detection([0,0,10,10], .99)],5))
    assert state.get(2).state == State.TRACKING
    assert not state.get(2).confirmed

def test_only_one_track_can_be_confirmed():
    state, tracker, _ = setup()
    state.action(1,"select")
    state.action(1,"confirm")
    state.sync(tracker.update([Detection([0,0,10,10], .99),Detection([400,0,410,10], .99)],1))
    state.action(2,"select")
    state.action(2,"confirm")
    assert state.get(1).state == State.RELEASED
    assert not state.get(1).confirmed
    assert state.get(2).confirmed

def test_simulator_requires_visible_locked_target():
    base = {"id":1,"state":"TRACKING","visible":True,"center":[25,50]}
    assert not simulate([base],100,100)["active"]
    base["state"] = "LOCKED"
    assert simulate([base],100,100)["position"] == [.25,.5]
    assert not simulate([base],100,100,False)["active"]
    base["visible"] = False
    assert not simulate([base],100,100)["active"]

