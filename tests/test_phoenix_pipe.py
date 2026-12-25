"""Connects through a real Windows pipe that behaves like Discord Phoenix."""

import ctypes
import json
import struct
import sys
import threading
import time
import unittest
from unittest import mock

import pypresence
from pypresence import baseclient

import discord_ipc


class PhoenixPipe:
    """One pipe instance that needs a moment before it takes the next client."""

    def __init__(self, number):
        from ctypes import wintypes

        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.CreateNamedPipeW.restype = wintypes.HANDLE
        self.api.CreateNamedPipeW.argtypes = [
            wintypes.LPCWSTR, *[wintypes.DWORD] * 6, wintypes.LPVOID
        ]
        self.api.ConnectNamedPipe.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
        self.api.DisconnectNamedPipe.argtypes = [wintypes.HANDLE]
        for call in (self.api.ReadFile, self.api.WriteFile):
            call.argtypes = [
                wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                wintypes.LPVOID, wintypes.LPVOID,
            ]
        duplex, one_instance = 3, 1
        self.handle = self.api.CreateNamedPipeW(
            f"\\\\.\\pipe\\discord-ipc-{number}",
            duplex, 0, one_instance, 65536, 65536, 0, None,
        )
        if self.handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        self.handshakes = []
        threading.Thread(target=self.serve, daemon=True).start()

    def read(self, size):
        buffer = ctypes.create_string_buffer(size)
        count = ctypes.c_ulong()
        ok = self.api.ReadFile(self.handle, buffer, size, ctypes.byref(count), None)
        return buffer.raw[:count.value] if ok else b""

    def serve(self):
        while True:
            self.api.ConnectNamedPipe(self.handle, None)
            header = self.read(8)
            if len(header) == 8:
                self.handshakes.append(json.loads(self.read(struct.unpack("<II", header)[1])))
                body = json.dumps({"cmd": "DISPATCH", "evt": "READY"}).encode()
                reply = struct.pack("<II", 1, len(body)) + body
                count = ctypes.c_ulong()
                self.api.WriteFile(self.handle, reply, len(reply), ctypes.byref(count), None)
                while self.read(1024):
                    pass
            time.sleep(0.5)
            self.api.DisconnectNamedPipe(self.handle)


@unittest.skipUnless(sys.platform == "win32", "needs Windows pipes")
class PhoenixPipeTests(unittest.TestCase):
    def test_original_lookup_fails(self):
        server = PhoenixPipe(7)
        with mock.patch.object(
            baseclient, "get_ipc_path", discord_ipc._original_get_ipc_path
        ):
            with self.assertRaises((pypresence.DiscordNotFound, OSError)) as caught:
                pypresence.Presence(1, pipe=7).connect()
        print("original lookup:", repr(caught.exception))
        self.assertEqual(server.handshakes, [])

    def test_fixed_lookup_connects(self):
        server = PhoenixPipe(8)
        with mock.patch.object(baseclient, "get_ipc_path", discord_ipc.get_ipc_path):
            client = pypresence.Presence(1, pipe=8)
            client.connect()
        self.assertEqual(server.handshakes, [{"v": 1, "client_id": "1"}])
        client.close()


if __name__ == "__main__":
    unittest.main()
