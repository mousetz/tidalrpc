"""Find Discord's IPC pipe on Windows without opening it.

pypresence 4.6.2 opens a pipe twice to check it before connecting. Discord
Phoenix only offers one pipe instance at a time, so those checks make it look
busy and pypresence raises DiscordNotFound. Listing the names avoids that;
asyncio already waits for a busy pipe when it makes the real connection.

Remove this once pypresence ships a fix:
https://github.com/qwertyquerty/pypresence/issues/279
"""

import os
import re
import sys

from pypresence import baseclient


_PIPE_DIRECTORY = r"\\?\pipe"
_PIPE_NAME = re.compile(r"discord-ipc-(\d+)")
_original_get_ipc_path = baseclient.get_ipc_path


def get_ipc_path(pipe=None):
    if sys.platform != "win32":
        return _original_get_ipc_path(pipe)

    pipes = []
    for entry in os.scandir(_PIPE_DIRECTORY):
        match = _PIPE_NAME.fullmatch(entry.name)
        if match and (pipe is None or int(match[1]) == pipe):
            pipes.append((int(match[1]), entry.path))
    return min(pipes)[1] if pipes else None


def install():
    baseclient.get_ipc_path = get_ipc_path
