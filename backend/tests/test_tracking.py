import pytest
from app.vision.detector import Detection, MockDetector
from app.vision.tracker import MotionTracker
from app.vision.trajectory import estimate

def detection(x, y=20):
    return Detection([x-5,y-5,x+5,y+5], .95)

def test_ids_survive_reordered_detections():
    tracker = MotionTracker(gate=40)
    assert [t.id for t in tracker.update([detection(10), detection(300)], 0)] == [1,2]
    result = tracker.update([detection(290), detection(20)], 1)
    assert result[0].detection.center[0] == 20
    assert result[1].detection.center[0] == 290

def test_one_to_one_assignment():
    tracker = MotionTracker()
    tracker.update([detection(20), detection(40)], 0)
    result = tracker.update([detection(25)], 1)
    assert sum(t.visible for t in result) == 1
    assert len(result) == 2

def test_loss_reacquisition_and_expiry():
    tracker = MotionTracker(max_age=3)
    tracker.update([detection(20)], 0)
    assert tracker.update([], 1)[0].visible is False
    assert tracker.update([detection(21)], 2)[0].id == 1
    assert tracker.update([], 6) == []
    assert tracker.update([detection(22)], 7)[0].id == 2

def test_expired_track_cannot_reclaim_id():
    tracker = MotionTracker(max_age=1)
    tracker.update([detection(20)], 0)
    assert tracker.update([detection(20)], 2)[0].id == 2

def test_reset_does_not_recycle_ids():
    tracker = MotionTracker()
    tracker.update([detection(20)], 0)
    tracker.reset()
    assert tracker.update([detection(20)], 0)[0].id == 2

def test_distant_detection_gets_new_id():
    tracker = MotionTracker(gate=20)
    tracker.update([detection(20)], 0)
    result = tracker.update([detection(200)], .1)
    assert [(t.id,t.visible) for t in result] == [(1,False),(2,True)]

def test_trajectory_uses_time_not_frame_count():
    result = estimate([(0,0,10),(.25,2.5,15),(1,10,30)], horizon=2)
    assert result["velocity"] == [10,20]
    assert result["predicted"][-1] == [30,70]
    assert result["speed"] == pytest.approx(22.36)
    assert result["direction"] == pytest.approx(63.4)

def test_stationary_and_single_point_predictions():
    assert estimate([(0,5,5)])["velocity"] == [0,0]
    assert estimate([(0,5,5),(1,5,5)])["speed"] == 0
    assert estimate([])["speed"] == 0

def test_demo_has_repeatable_occlusion():
    detector = MockDetector()
    assert len(detector.detect(None, 15)) == 3
    assert len(detector.detect(None, 17)) == 2
    assert len(detector.detect(None, 19)) == 3

