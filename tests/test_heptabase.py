import json
from pathlib import Path

import pytest

from kobo2hb.heptabase import HeptabaseCLI, HeptabaseError


class FakeRunner:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.content_file_paths = []
        self.content_file_texts = []

    def __call__(self, command):
        self.calls.append(command)
        if "--content-file" in command:
            path = Path(command[command.index("--content-file") + 1])
            assert path.exists()
            self.content_file_paths.append(path)
            self.content_file_texts.append(path.read_text(encoding="utf-8"))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_heptabase_cli_creates_appends_and_adds_to_whiteboard():
    runner = FakeRunner(
        [
            json.dumps(
                {
                    "whiteboards": [
                        {"id": "wb-1", "name": "Kobo Notes"},
                    ],
                    "total": 1,
                }
            ),
            json.dumps({"id": "card-1", "title": "Book"}),
            json.dumps({"id": "card-1", "title": "Book", "contentMd5": "abc"}),
            json.dumps({"ok": True}),
        ]
    )
    cli = HeptabaseCLI(runner=runner)

    assert cli.resolve_whiteboard_id("Kobo Notes") == "wb-1"
    assert cli.create_note("# Book") == "card-1"
    cli.append_note("card-1", "more")
    cli.add_card_to_whiteboard("wb-1", "card-1")

    assert runner.calls == [
        ["heptabase", "whiteboard", "list", "--name-filter", "Kobo Notes", "--limit", "100"],
        ["heptabase", "note", "create", "--content-file", str(runner.content_file_paths[0])],
        ["heptabase", "note", "append", "--content-file", str(runner.content_file_paths[1]), "card-1"],
        [
            "heptabase",
            "whiteboard",
            "add-card",
            "--whiteboard-id",
            "wb-1",
            "--card-id",
            "card-1",
        ],
    ]
    assert runner.content_file_texts == ["# Book", "more"]
    assert all(not path.exists() for path in runner.content_file_paths)


def test_resolve_whiteboard_requires_exact_single_name_match():
    runner = FakeRunner(
        [
            json.dumps(
                {
                    "whiteboards": [
                        {"id": "wb-1", "name": "Kobo Notes archive"},
                    ],
                    "total": 1,
                }
            )
        ]
    )

    with pytest.raises(HeptabaseError, match="No whiteboard named 'Kobo Notes'"):
        HeptabaseCLI(runner=runner).resolve_whiteboard_id("Kobo Notes")
