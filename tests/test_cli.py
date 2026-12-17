import json

from req_review.cli import main


def test_markdown_output(tmp_path, capsys):
    f = tmp_path / "n.txt"
    f.write_text("- The system should be fast.\n- Users can log in within 3 seconds.\n", encoding="utf-8")
    assert main([str(f)]) == 0
    assert "# Requirements review" in capsys.readouterr().out


def test_json_output_and_fail_on_open(tmp_path, capsys):
    f = tmp_path / "n.txt"
    f.write_text("- The system should be fast.\n", encoding="utf-8")
    assert main([str(f), "--format", "json", "--fail-on-open"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["questions"]


def test_missing_empty_and_huge_input_are_clear_errors(tmp_path, capsys):
    assert main([str(tmp_path / "nope.txt")]) == 2
    empty = tmp_path / "e.txt"
    empty.write_text("  \n", encoding="utf-8")
    assert main([str(empty)]) == 2
    big = tmp_path / "b.txt"
    big.write_text("x" * 300_000, encoding="utf-8")
    assert main([str(big)]) == 2
    assert "error:" in capsys.readouterr().err


def test_reads_standard_input(monkeypatch, capsys):
    import io
    import sys
    import types

    monkeypatch.setattr(sys, "stdin", types.SimpleNamespace(buffer=io.BytesIO(b"- Admins can export a report.\n")))
    assert main(["-"]) == 0
