from beamhold.model import Mode, ProjectionState


def test_freeze_holds_old_content_and_unfreeze_jumps_to_current_content():
    state = ProjectionState()
    state.start()
    public_frame = bytearray(b"database")
    assert state.receive(public_frame) == b"database"
    assert state.freeze(bytes)
    public_frame[:] = b"changed!"
    assert state.presented == b"database"
    for private_frame in (b"notes", b"copying", b"database again"):
        assert state.receive(private_frame) is None
        assert state.presented == b"database"
    assert state.live() == b"database again"
    assert state.mode == Mode.LIVE


def test_black_before_first_capture_does_not_leak_first_frame():
    state = ProjectionState()
    state.start()
    assert state.black()
    assert state.receive(b"private desktop") is None
    assert state.mode == Mode.BLACK
    assert state.presented is None
    assert state.live() == b"private desktop"


def test_error_and_stop_discard_pending_content_and_never_resume_via_hotkey():
    state = ProjectionState()
    state.start()
    state.receive(b"first")
    state.stop(error=True)
    assert state.receive(b"late capture") is None
    assert state.live() is None
    assert not state.freeze(bytes)
    assert state.latest is state.presented is None
    state.start()
    assert state.mode == Mode.STARTING
    assert state.latest is None
    assert state.receive(b"new session") == b"new session"


def test_repeated_freeze_does_not_update_still():
    state = ProjectionState()
    state.start()
    state.receive(b"public")
    assert state.freeze(bytes)
    state.receive(b"private")
    assert not state.freeze(bytes)
    assert state.presented == b"public"


def test_failed_snapshot_is_not_reported_as_frozen():
    state = ProjectionState()
    state.start()
    state.receive(b"public")
    def broken(frame):
        raise RuntimeError("GPU mapping failed")
    import pytest
    with pytest.raises(RuntimeError):
        state.freeze(broken)
    assert state.mode == Mode.LIVE
