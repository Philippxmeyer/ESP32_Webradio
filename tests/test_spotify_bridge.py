"""Bridge regression tests. Run: python3 -m unittest discover -s tests -v"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spotify_bridge", ROOT / "tools/spotify_bridge.py")
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


class FanoutTests(unittest.TestCase):
    def test_limit_disconnect_and_reconnect(self):
        fanout = bridge.Fanout(max_clients=1, queue_size=2)
        client = fanout.subscribe()
        self.assertIsNone(fanout.subscribe())
        fanout.unsubscribe(client)
        self.assertIsNotNone(fanout.subscribe())

    def test_slow_listener_does_not_block_other_listener(self):
        fanout = bridge.Fanout(queue_size=1)
        slow, fast = fanout.subscribe(), fanout.subscribe()
        fanout.publish(b"first")
        self.assertEqual(fast.get_nowait(), b"first")
        fanout.publish(b"second")
        self.assertIsNone(slow.get_nowait())
        self.assertEqual(fast.get_nowait(), b"second")
        self.assertEqual(fanout.count(), 1)

    def test_close_wakes_readers(self):
        fanout = bridge.Fanout()
        client = fanout.subscribe()
        fanout.publish(b"old")
        fanout.close()
        self.assertIsNone(client.get_nowait())
        self.assertEqual(fanout.count(), 0)

    def test_no_replay_of_old_audio(self):
        fanout = bridge.Fanout()
        fanout.publish(b"before subscription")
        client = fanout.subscribe()
        self.assertTrue(client.empty())


class PipelineTests(unittest.TestCase):
    def test_commands_use_pcm_not_passthrough_and_no_password(self):
        cmd = bridge.librespot_command("librespot", "Webradio", Path("/tmp/cache"))
        self.assertIn("S16", cmd)
        self.assertIn("pipe", cmd)
        self.assertNotIn("--passthrough", cmd)
        self.assertNotIn("--password", cmd)
        self.assertIn("--disable-audio-cache", cmd)
        cmd = bridge.ffmpeg_command("ffmpeg", 128)
        self.assertIn("s16le", cmd)
        self.assertIn("libmp3lame", cmd)
        self.assertEqual(cmd[cmd.index("-reservoir") + 1], "0")

    def test_pauses_insert_silence_preserve_partial_frames_and_resume(self):
        """Use a real OS pipe with interrupted PCM input, not a fake selector."""
        read_fd, write_fd = os.pipe()
        reader = os.fdopen(read_fd, "rb", buffering=0)
        app = bridge.Bridge(argparse.Namespace(test_tone=False))
        app.player = argparse.Namespace(stdout=reader)
        output = []

        class Sink:
            def write(self, data):
                output.append(bytes(data))
                if len(output) >= 6:
                    app.stop.set()
                return len(data)

        app.encoder = argparse.Namespace(stdin=Sink())
        worker = threading.Thread(target=app.feed)
        try:
            # Split an individual 4-byte stereo frame across pauses.
            sample = struct.pack("<hh", 1234, -1234)
            os.write(write_fd, sample[:3])
            worker.start()
            time.sleep(0.055)
            os.write(write_fd, sample[3:])
            worker.join(2)
            self.assertFalse(worker.is_alive())
            pcm = b"".join(output)
            self.assertEqual(len(pcm) % bridge.BLOCK, 0)
            self.assertEqual(pcm.count(sample), 1)
            self.assertEqual(pcm.replace(sample, b""), bytes(len(pcm) - 4))
            self.assertEqual(output[0], bytes(bridge.BLOCK))
        finally:
            app.stop.set()
            worker.join(2)
            reader.close()
            os.close(write_fd)

    def test_unexpected_eof_marks_failure(self):
        app = bridge.Bridge(argparse.Namespace(test_tone=True))
        def failed():
            raise RuntimeError("simulated FFmpeg EOF")
        with self.assertLogs("spotify-bridge", level="ERROR"):
            app.guarded(failed)
        self.assertTrue(app.failed.is_set())


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg not installed")
class HTTPIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Server uses an OS-assigned port; only loopback is exposed by this test.
        cls.app = bridge.Bridge(argparse.Namespace(test_tone=True, ffmpeg="ffmpeg", bitrate=128))
        cls.server = bridge.Server(("127.0.0.1", 0), cls.app)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        try:
            cls.app.start()
            cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
            cls.thread.start()
        except Exception:
            cls.app.close()
            cls.server.server_close()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.app.close()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(2)

    def test_health_head_and_missing_path(self):
        with urllib.request.urlopen(self.base + "/health", timeout=5) as response:
            self.assertEqual(json.load(response)["mode"], "test-tone")
        req = urllib.request.Request(self.base + "/spotify.mp3", method="HEAD")
        with urllib.request.urlopen(req, timeout=5) as response:
            self.assertEqual(response.headers["Content-Type"], "audio/mpeg")
            self.assertEqual(response.read(), b"")
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(self.base + "/not-found", timeout=5)
        self.assertEqual(caught.exception.code, 404)

    def test_two_clients_receive_decodable_live_mp3(self):
        with urllib.request.urlopen(self.base + "/spotify.mp3", timeout=10) as one:
            with urllib.request.urlopen(self.base + "/spotify.mp3", timeout=10) as two:
                first, second = one.read(20000), two.read(20000)
        for data in (first, second):
            result = subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error",
                 "-f", "mp3", "-i", "pipe:0", "-f", "s16le", "pipe:1"],
                input=data, capture_output=True, timeout=10, check=True)
            self.assertGreater(len(result.stdout), bridge.RATE * 4 // 2)
            self.assertNotEqual(result.stdout, bytes(len(result.stdout)))

    def test_listener_limit_returns_503(self):
        with urllib.request.urlopen(self.base + "/spotify.mp3", timeout=10) as response:
            response.read(1024)
        # Previous disconnected HTTP readers are removed on their next write.
        deadline = time.monotonic() + 3
        while self.app.fanout.count() and time.monotonic() < deadline:
            time.sleep(0.05)
        clients = [self.app.fanout.subscribe() for _ in range(4)]
        try:
            self.assertTrue(all(c is not None for c in clients))
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(self.base + "/spotify.mp3", timeout=5)
            self.assertEqual(caught.exception.code, 503)
        finally:
            for client in clients:
                self.app.fanout.unsubscribe(client)

    def test_z_failed_pipeline_is_not_reported_ready(self):
        self.app.encoder.terminate()
        self.app.encoder.wait(timeout=5)
        for path in ("/health", "/spotify.mp3"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(self.base + path, timeout=5)
            self.assertEqual(caught.exception.code, 503)


if __name__ == "__main__":
    unittest.main()
