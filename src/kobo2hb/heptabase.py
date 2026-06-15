from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
from subprocess import CompletedProcess, run
import tempfile
from typing import Callable


class HeptabaseError(RuntimeError):
    pass


CommandRunner = Callable[[list[str]], str]


class HeptabaseCLI:
    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner or _default_runner

    def resolve_whiteboard_id(self, name: str) -> str:
        output = self._runner(
            ["heptabase", "whiteboard", "list", "--name-filter", name, "--limit", "100"]
        )
        data = _loads(output)
        matches = [
            whiteboard
            for whiteboard in data.get("whiteboards", [])
            if whiteboard.get("name") == name
        ]
        if not matches:
            raise HeptabaseError(f"No whiteboard named '{name}' was found.")
        if len(matches) > 1:
            raise HeptabaseError(f"Multiple whiteboards named '{name}' were found.")
        return str(matches[0]["id"])

    def create_note(self, content: str) -> str:
        with _content_file(content) as content_path:
            output = self._runner(
                ["heptabase", "note", "create", "--content-file", str(content_path)]
            )
        data = _loads(output)
        try:
            return str(data["id"])
        except KeyError as exc:
            raise HeptabaseError("heptabase note create did not return an id.") from exc

    def append_note(self, card_id: str, content: str) -> None:
        with _content_file(content) as content_path:
            self._runner(
                ["heptabase", "note", "append", "--content-file", str(content_path), card_id]
            )

    def add_card_to_whiteboard(self, whiteboard_id: str, card_id: str) -> None:
        self._runner(
            [
                "heptabase",
                "whiteboard",
                "add-card",
                "--whiteboard-id",
                whiteboard_id,
                "--card-id",
                card_id,
            ]
        )


def _default_runner(command: list[str]) -> str:
    completed: CompletedProcess[str] = run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "unknown error"
        raise HeptabaseError(f"{' '.join(command[:3])} failed: {detail}")
    return completed.stdout


def _loads(output: str) -> dict:
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise HeptabaseError(f"Heptabase CLI returned invalid JSON: {output!r}") from exc


@contextmanager
def _content_file(content: str):
    handle = tempfile.NamedTemporaryFile(
        prefix="kobo2hb-content-",
        suffix=".md",
        mode="w",
        encoding="utf-8",
        delete=False,
    )
    path = Path(handle.name)
    try:
        with handle:
            handle.write(content)
        yield path
    finally:
        path.unlink(missing_ok=True)
