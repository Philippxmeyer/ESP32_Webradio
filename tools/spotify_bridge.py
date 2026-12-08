#!/usr/bin/env python3
"""Spotify Connect -> PCM -> continuous MP3/HTTP for ESP32 Webradio (Linux)."""
import argparse
import json
import logging
import math
import os
from pathlib import Path
import queue
import selectors
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RATE = 44100
FRAMES = 882  # 20 ms, stereo signed 16-bit little-endian
BLOCK = FRAMES * 4
PERIOD = FRAMES / RATE
LOG = logging.getLogger("spotify-bridge")


def ffmpeg_command(binary, bitrate):
    return [binary, "-hide_banner", "-loglevel", "warning", "-nostdin",
            "-probesize", "32", "-analyzeduration", "0",
            "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
            "-c:a", "libmp3lame", "-b:a", f"{bitrate}k", "-reservoir", "0",
            "-write_xing", "0", "-id3v2_version", "0", "-flush_packets", "1",
            "-f", "mp3", "pipe:1"]


def librespot_command(binary, name, cache):
    return [binary, "--name", name, "--backend", "pipe", "--format", "S16",
            "--bitrate", "160", "--initial-volume", "70",
            "--zeroconf-backend", "libmdns", "--cache", str(cache),
            "--disable-audio-cache"]


class Fanout:
    """Bounded queues; slow listeners are disconnected, never block the encoder."""
    def __init__(self, max_clients=4, queue_size=32):
        self.max_clients = max_clients
        self.queue_size = queue_size
        self.clients = set()
        self.lock = threading.Lock()

    def subscribe(self):
        with self.lock:
            if len(self.clients) >= self.max_clients:
                return None
            client = queue.Queue(self.queue_size)
            self.clients.add(client)
            return client

    def unsubscribe(self, client):
        with self.lock:
            self.clients.discard(client)

    @staticmethod
    def finish(client):
        # Replace the backlog with an EOF marker.
        while True:
            try:
                client.get_nowait()
            except queue.Empty:
                break
        client.put_nowait(None)

    def publish(self, data):
        with self.lock:
            for client in list(self.clients):
                try:
                    client.put_nowait(data)
                except queue.Full:
                    self.clients.remove(client)
                    self.finish(client)

    def close(self):
        with self.lock:
            for client in self.clients:
                self.finish(client)
            self.clients.clear()

    def count(self):
        with self.lock:
            return len(self.clients)


class Bridge:
    def __init__(self, args):
        self.args = args
        self.stop = threading.Event()
        self.failed = threading.Event()
        self.fanout = Fanout()
        self.encoder = None
        self.player = None
        self.threads = []

    def healthy(self):
        return (not self.stop.is_set() and not self.failed.is_set()
                and self.encoder is not None and self.encoder.poll() is None
                and (self.args.test_tone or
                     (self.player is not None and self.player.poll() is None)))

    def start(self):
        if not self.args.test_tone:
            cache = self.args.cache.expanduser().resolve()
            cache.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.chmod(cache, 0o700)
            # Ignore inherited LIBRESPOT_* settings that could redirect PCM,
            # disable discovery or inject credentials into the child process.
            env = {k: v for k, v in os.environ.items() if not k.startswith("LIBRESPOT_")}
            self.player = subprocess.Popen(
                librespot_command(self.args.librespot, self.args.name, cache),
                stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env)
        self.encoder = subprocess.Popen(
            ffmpeg_command(self.args.ffmpeg, self.args.bitrate),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        for target in (self.feed, self.broadcast):
            thread = threading.Thread(target=self.guarded, args=(target,), daemon=True)
            self.threads.append(thread)
            thread.start()

    def guarded(self, target):
        try:
            target()
        except Exception:
            if not self.stop.is_set():
                LOG.exception("Audio-Pipeline fehlgeschlagen")
                self.failed.set()

    def feed(self):
        selector = selectors.DefaultSelector()
        pending = bytearray()
        if self.player:
            os.set_blocking(self.player.stdout.fileno(), False)
            selector.register(self.player.stdout, selectors.EVENT_READ)
        deadline = time.monotonic()
        frame = 0
        try:
            while not self.stop.is_set():
                deadline += PERIOD
                if self.player:
                    while len(pending) < BLOCK:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not selector.select(remaining):
                            break
                        data = os.read(self.player.stdout.fileno(), BLOCK - len(pending))
                        if not data:
                            raise RuntimeError("librespot hat die PCM-Ausgabe beendet")
                        pending.extend(data)
                    # Preserve incomplete stereo frames between reads.
                    available = min(len(pending), BLOCK) // 4 * 4
                    block = bytes(pending[:available]) + bytes(BLOCK - available)
                    del pending[:available]
                else:
                    block = bytearray()
                    for i in range(FRAMES):
                        value = int(2000 * math.sin(2 * math.pi * 440 * (frame + i) / RATE))
                        block.extend(struct.pack("<hh", value, value))
                    frame += FRAMES
                if self.stop.wait(max(0, deadline - time.monotonic())):
                    break
                # A pipe write can be partial. Keep every PCM byte.
                view = memoryview(block)
                while view and not self.stop.is_set():
                    written = self.encoder.stdin.write(view)
                    if not written:
                        raise RuntimeError("FFmpeg nimmt keine PCM-Daten mehr an")
                    view = view[written:]
                if time.monotonic() - deadline > 0.25:
                    deadline = time.monotonic()
        finally:
            selector.close()

    def broadcast(self):
        while not self.stop.is_set():
            data = self.encoder.stdout.read(1024)
            if not data:
                if not self.stop.is_set():
                    raise RuntimeError("FFmpeg hat die MP3-Ausgabe beendet")
                break
            self.fanout.publish(data)

    def close(self):
        self.stop.set()
        self.fanout.close()
        processes = [p for p in (self.player, self.encoder) if p is not None]
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for thread in self.threads:
            thread.join(timeout=2)
        for process in processes:
            for stream in (process.stdin, process.stdout):
                if stream:
                    stream.close()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, bridge):
        self.bridge = bridge
        self.slots = threading.BoundedSemaphore(12)
        super().__init__(address, Handler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    # HTTP/1.0 close-delimited audio; compatible with ESP32-audioI2S.
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, fmt, *args):
        LOG.info("%s %s", self.client_address[0], fmt % args)

    def reply(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        bridge = self.server.bridge
        if self.path == "/health":
            data = json.dumps({"ready": bridge.healthy(),
                               "mode": "test-tone" if bridge.args.test_tone else "spotify",
                               "clients": bridge.fanout.count()}).encode()
            self.reply(200 if bridge.healthy() else 503, "application/json", data)
            return
        if self.path != "/spotify.mp3":
            self.reply(404, "text/plain; charset=utf-8", b"/spotify.mp3 | /health\n")
            return
        if not bridge.healthy():
            self.reply(503, "text/plain", b"Audio pipeline unavailable\n")
            return
        client = bridge.fanout.subscribe()
        if client is None:
            self.reply(503, "text/plain", b"Too many listeners\n")
            return
        try:
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.send_header("icy-name", "Spotify Webradio")
            self.send_header("icy-br", str(bridge.args.bitrate))
            self.end_headers()
            if self.command == "HEAD":
                return
            while bridge.healthy():
                try:
                    data = client.get(timeout=1)
                except queue.Empty:
                    continue
                if data is None:
                    break
                self.wfile.write(data)
        except (OSError, socket.timeout):
            pass
        finally:
            bridge.fanout.unsubscribe(client)


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", default="0.0.0.0", help="HTTP listen IP (default: all IPv4)")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--name", default="Webradio", help="Name in Spotify Connect")
    parser.add_argument("--cache", type=Path,
                        default=Path("~/.local/state/webradio-spotify"))
    parser.add_argument("--bitrate", type=int, choices=(128, 160, 192), default=128)
    parser.add_argument("--librespot", default="librespot", help="librespot executable")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable")
    parser.add_argument("--test-tone", action="store_true",
                        help="440-Hz test instead of Spotify; no account/librespot needed")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port muss zwischen 1 und 65535 liegen")
    if sys.byteorder != "little":
        parser.error("Die Bridge benoetigt einen Little-Endian-Linux-Rechner")
    for binary in ([args.ffmpeg] if args.test_tone else [args.ffmpeg, args.librespot]):
        if not shutil.which(binary):
            parser.error(f"{binary} fehlt. Installation: docs/SPOTIFY.md")
    return args


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = arguments(argv)
    bridge = Bridge(args)
    server = None
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: bridge.stop.set())
    try:
        server = Server((args.bind, args.port), bridge)
        server.timeout = 0.25
        bridge.start()
        LOG.info("Stream: http://<LAN-IP>:%d/spotify.mp3 | Diagnose: /health", args.port)
        while not bridge.stop.is_set():
            if not bridge.healthy():
                raise RuntimeError("Audio-Pipeline beendet; siehe librespot/FFmpeg-Meldungen")
            server.handle_request()
        return 0
    except (OSError, RuntimeError) as error:
        LOG.error("%s", error)
        return 1
    finally:
        bridge.close()
        if server:
            server.server_close()


if __name__ == "__main__":
    sys.exit(main())
