import asyncio
import json
import struct
from types import SimpleNamespace
import unittest
from unittest import mock

import pypresence
from pypresence import baseclient

import discord_ipc


def pipe(name):
    return SimpleNamespace(name=name, path="\\\\?\\pipe\\" + name)


class DiscordIpcTests(unittest.TestCase):
    def find(self, *names, number=None):
        with mock.patch.object(discord_ipc.sys, "platform", "win32"):
            with mock.patch.object(
                discord_ipc.os, "scandir", return_value=[pipe(name) for name in names]
            ):
                return discord_ipc.get_ipc_path(number)

    def test_finds_the_pipe_without_opening_it(self):
        busy = OSError(22, "All pipe instances are busy")
        with mock.patch("builtins.open", side_effect=busy) as opened:
            with mock.patch("os.stat", side_effect=busy) as stat:
                path = self.find("other", "discord-ipc-0")
        self.assertEqual(path, "\\\\?\\pipe\\discord-ipc-0")
        opened.assert_not_called()
        stat.assert_not_called()

    def test_prefers_the_lowest_number_and_ignores_similar_names(self):
        path = self.find("discord-ipc-10", "discord-ipc-x", "discord-ipc-2")
        self.assertEqual(path, "\\\\?\\pipe\\discord-ipc-2")

    def test_requested_number_must_match_exactly(self):
        path = self.find("discord-ipc-10", "discord-ipc-1", number=1)
        self.assertEqual(path, "\\\\?\\pipe\\discord-ipc-1")
        self.assertIsNone(self.find("discord-ipc-10", number=1))

    def test_no_discord_pipe_returns_none(self):
        self.assertIsNone(self.find("other"))

    def test_other_platforms_keep_the_original_lookup(self):
        with mock.patch.object(discord_ipc.sys, "platform", "linux"):
            with mock.patch.object(
                discord_ipc, "_original_get_ipc_path", return_value="socket"
            ) as original:
                self.assertEqual(discord_ipc.get_ipc_path(3), "socket")
        original.assert_called_once_with(3)

    def test_pypresence_connects_using_the_listed_pipe(self):
        used = []

        async def connect(client, path):
            used.append(path)
            body = json.dumps({"cmd": "DISPATCH", "evt": "READY"}).encode()
            client.sock_reader = asyncio.StreamReader()
            client.sock_reader.feed_data(struct.pack("<ii", 1, len(body)) + body)
            client.sock_writer = mock.Mock()

        client = pypresence.Presence(1)
        self.addCleanup(client.loop.close)
        with mock.patch.object(baseclient, "get_ipc_path", baseclient.get_ipc_path):
            discord_ipc.install()
            with mock.patch.object(
                baseclient.BaseClient, "create_reader_writer", connect
            ):
                with mock.patch.object(discord_ipc.sys, "platform", "win32"):
                    with mock.patch.object(
                        discord_ipc.os, "scandir", return_value=[pipe("discord-ipc-0")]
                    ):
                        client.loop.run_until_complete(client.handshake())
        self.assertEqual(used, ["\\\\?\\pipe\\discord-ipc-0"])


if __name__ == "__main__":
    unittest.main()
