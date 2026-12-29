from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / "scripts" / "beads-backup-all.sh"
CHECK = ROOT / "scripts" / "beads-backup-check.sh"
DISCOVER = ROOT / "scripts" / "beads-discover.sh"

TWO_TASKS = '{"id":"a-1","title":"one"}\n{"id":"a-2","title":"two"}\n'
THREE_TASKS = TWO_TASKS + '{"id":"a-3","title":"three"}\n'
ONLY_NOTES = '{"_type":"memory","key":"id","value":"the \\"id\\" of a task"}\n'

# Stands in for the bd binary: copies the repo's `answer` file, says it is done
# without writing anything, or fails after half a file as a dying export does.
# `kill-backup` ends the whole backup in the middle of an export.
FAKE_BD = """#!/usr/bin/env bash
out="${@: -1}"
if [ -f kill-backup ]; then printf '{"id":' > "$out"; kill -9 "$BACKUP_PID"
elif [ -f answer ]; then cp answer "$out"
elif [ -f says-nothing ]; then exit 0
else printf '{"id":' > "$out"; exit 1; fi
"""


class Sandbox:
    def __init__(self, tmp: Path) -> None:
        self.roots = tmp / "roots"
        self.clone = tmp / "clone"
        home = tmp / "home"
        home.mkdir()
        bd = tmp / "bd"
        bd.write_text(FAKE_BD)
        bd.chmod(0o755)
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(home),
            "BEADS_BACKUP_ROOTS": str(self.roots),
            "BEADS_BACKUP_CLONE": str(self.clone),
            "BEADS_DISCOVER": str(DISCOVER),
            "BD_BIN": str(bd),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.test",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.test",
        }
        remote = tmp / "remote.git"
        self.git("init", "-q", "--bare", "-b", "main", str(remote))
        self.git("clone", "-q", str(remote), str(self.clone))
        self.git("-C", str(self.clone), "checkout", "-q", "-B", "main")
        self.git("-C", str(self.clone), "commit", "-q", "--allow-empty", "-m", "start")
        self.git("-C", str(self.clone), "push", "-q", "-u", "origin", "main")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], env=self.env, check=True, capture_output=True, text=True
        ).stdout

    def repo(self, name: str, *, dolt: bool = True) -> Path:
        path = self.roots / name
        (path / ".beads").mkdir(parents=True)
        if dolt:
            (path / ".beads" / "dolt").mkdir()
        self.git("init", "-q", str(path))
        return path

    def killed_backup(self) -> None:
        script = 'export BACKUP_PID=$$; exec bash "$0"'
        run = subprocess.run(
            ["bash", "-c", script, str(BACKUP)], env=self.env, capture_output=True
        )
        assert run.returncode == -9

    def backup(self) -> str:
        run = subprocess.run(
            ["bash", str(BACKUP)], env=self.env, capture_output=True, text=True
        )
        assert run.returncode == 0, run.stderr
        return run.stderr

    def pushed(self, name: str) -> str:
        """The list as it stands off-machine, on the remote."""
        return self.git(
            "-C", str(self.clone), "show", f"origin/main:repos/{name}/issues.jsonl"
        )

    def manifest(self, name: str) -> list[str]:
        rows = self.git(
            "-C", str(self.clone), "show", "origin/main:MANIFEST.tsv"
        ).splitlines()
        return next(row.split("\t") for row in rows if row.startswith(name + "\t"))

    def check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(CHECK)], env=self.env, capture_output=True, text=True
        )


def unreadable(repo: Path) -> None:
    (repo / "answer").unlink()


def exports_nothing(repo: Path) -> None:
    (repo / "answer").unlink()
    (repo / "says-nothing").touch()


def emptied(repo: Path) -> None:
    (repo / "answer").write_text("")


def only_notes_left(repo: Path) -> None:
    (repo / "answer").write_text(ONLY_NOTES)


@pytest.mark.parametrize(
    "break_it", [unreadable, exports_nothing, emptied, only_notes_left]
)
def test_broken_list_keeps_the_last_good_copy_and_others_are_saved(
    tmp_path: Path, break_it
) -> None:
    box = Sandbox(tmp_path)
    good, broken = box.repo("good"), box.repo("broken")
    for path in (good, broken):
        (path / "answer").write_text(TWO_TASKS)
    box.backup()

    saved_at = int(time.time()) - 30 * 3600 - 60
    kept = box.clone / "repos" / "broken" / "issues.jsonl"
    os.utime(kept, (saved_at, saved_at))
    break_it(broken)
    (good / "answer").write_text(THREE_TASKS)
    log = box.backup()

    assert box.pushed("good") == THREE_TASKS
    assert box.manifest("good")[2::3] == ["3", "export-fresh"]
    assert box.pushed("broken") == TWO_TASKS
    assert box.manifest("broken")[2::3] == ["2", "FAILED"]
    line = next(row for row in log.splitlines() if "snapshot broken:" in row)
    when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(saved_at))
    assert line.endswith(
        f"FAILED (2 issues, {len(TWO_TASKS)} bytes), kept the last good file, saved {when}, 30 h ago"
    )
    assert "discovered=2 failed=1" in log


def test_list_kept_only_as_a_file_that_is_emptied(tmp_path: Path) -> None:
    box = Sandbox(tmp_path)
    source = box.repo("a", dolt=False) / ".beads" / "issues.jsonl"
    source.write_text(TWO_TASKS)
    box.backup()
    assert box.manifest("a")[2::3] == ["2", "ondisk-copy"]

    source.write_text("")
    assert "discovered=1 failed=1" in box.backup()
    assert box.pushed("a") == TWO_TASKS
    assert box.manifest("a")[2::3] == ["2", "FAILED"]


def test_half_a_list_from_a_killed_backup_is_never_saved(tmp_path: Path) -> None:
    box = Sandbox(tmp_path)
    repo = box.repo("a")
    (repo / "answer").write_text(TWO_TASKS)
    box.backup()

    (repo / "kill-backup").touch()
    box.killed_backup()
    shutil.rmtree(repo)
    box.repo("b")
    box.backup()

    assert box.pushed("a") == TWO_TASKS
    files = box.git(
        "-C", str(box.clone), "ls-tree", "-r", "--name-only", "origin/main"
    ).split()
    assert files == ["MANIFEST.tsv", "repos/a/issues.jsonl", "repos/b/issues.jsonl"]


def test_notes_without_tasks_are_not_replaced_by_nothing(tmp_path: Path) -> None:
    box = Sandbox(tmp_path)
    repo = box.repo("a")
    (repo / "answer").write_text(ONLY_NOTES)
    box.backup()
    assert box.manifest("a")[2::3] == ["0", "export-fresh"]

    exports_nothing(repo)
    box.backup()
    assert box.pushed("a") == ONLY_NOTES
    assert box.manifest("a")[2::3] == ["0", "FAILED"]


def test_kept_copy_grows_older_until_the_list_is_readable_again(tmp_path: Path) -> None:
    box = Sandbox(tmp_path)
    repo = box.repo("a")
    (repo / "answer").write_text(TWO_TASKS)
    box.backup()
    kept = box.clone / "repos" / "a" / "issues.jsonl"
    os.utime(kept, (1_798_761_600, 1_798_761_600))

    (repo / "answer").unlink()
    box.backup()
    assert "saved 2027-01-01T00:00:00Z" in box.backup()
    assert "1 repo(s) marked FAILED" in box.check().stdout

    (repo / "answer").write_text(THREE_TASKS)
    assert "failed=0" in box.backup()
    assert box.pushed("a") == THREE_TASKS
    assert box.check().returncode == 0, box.check().stdout


def test_a_list_that_never_had_a_task(tmp_path: Path) -> None:
    box = Sandbox(tmp_path)
    (box.repo("new") / "answer").write_text("")
    (box.repo("new-file", dolt=False) / ".beads" / "issues.jsonl").write_text("")
    box.repo("never-readable")
    log = box.backup()

    assert box.manifest("new")[2::3] == ["0", "export-fresh"]
    assert box.manifest("new-file")[2::3] == ["0", "EMPTY-OK"]
    assert box.manifest("never-readable")[2::3] == ["0", "FAILED"]
    assert box.pushed("never-readable") == ""
    assert "kept" not in log
    assert "1 repo(s) marked FAILED" in box.check().stdout
