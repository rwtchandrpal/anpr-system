from gate_worker.capture import LatestFrameReader, is_file


def test_file_without_realtime_reads_every_frame_in_order(video):
    reader = LatestFrameReader(str(video), realtime=False).start()
    seqs, seen = [], 0
    while (frame := reader.read(after_seq=seen, timeout=3)) is not None:
        seen = frame.seq
        seqs.append(frame.seq)
        assert frame.image.shape == (480, 640, 3)
    reader.stop()
    assert seqs == list(range(1, 46))
    assert reader.finished.is_set() and reader.fps == 15


def test_realtime_reader_skips_to_latest(video):
    import time

    reader = LatestFrameReader(str(video), realtime=True).start()
    first = reader.read(timeout=3)
    time.sleep(0.5)  # a slow consumer: several frames go by
    later = reader.read(after_seq=first.seq, timeout=3)
    reader.stop()
    assert later.seq - first.seq > 3


def test_missing_file_finishes(tmp_path):
    source = str(tmp_path / "none.avi")
    assert not is_file(source)
    reader = LatestFrameReader(source, realtime=False, reconnect_max_s=0.1).start()
    # Not a file on disk, so it is treated like a stream and retried; stop must still work.
    assert reader.read(timeout=0.3) is None
    reader.stop()
    assert not reader.connected


def test_is_file(video):
    assert is_file(str(video))
    assert not is_file("0") and not is_file("rtsp://cam/stream")
