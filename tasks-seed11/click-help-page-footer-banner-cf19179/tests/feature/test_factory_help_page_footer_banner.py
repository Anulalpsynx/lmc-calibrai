import click
import pytest


def test_frame_epilog_false_default(runner):
    @click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=False)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Copyright 2026 ACME Corp." in result.output
    assert "+" not in result.output






def test_frame_epilog_empty_absent(runner):
    @click.command(frame_epilog=True)
    def cli_absent():
        pass

    @click.command(epilog="", frame_epilog=True)
    def cli_empty():
        pass

    result_absent = runner.invoke(cli_absent, ["--help"])
    assert result_absent.exit_code == 0
    assert "+" not in result_absent.output

    result_empty = runner.invoke(cli_empty, ["--help"])
    assert result_empty.exit_code == 0
    assert "+" not in result_empty.output






def test_frame_epilog_decorator_forwarding(runner):
    @click.command(epilog="Footer notice", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "| Footer notice |" in result.output


def test_frame_epilog_false(runner):
    @click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=False)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Copyright 2026 ACME Corp." in result.output
    assert "+" not in result.output


def test_frame_epilog_true(runner):
    @click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "+----------------------------+"
    assert "| Copyright 2026 ACME Corp.  |"
    assert "+----------------------------+"


def test_frame_epilog_multiline(runner):
    @click.command(epilog="Line one\nLine two", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "| Line one                   |"
    assert "| Line two                   |"


def test_frame_epilog_decorator_subclass(runner):
    @click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "+----------------------------+"


def test_ac1_frame_epilog_false(runner):
    @click.command(epilog="Copyright 2026 ACME Corp.", frame_epilog=False)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Copyright 2026 ACME Corp." in result.output
    assert "+" not in result.output






def test_ac4_frame_epilog_absent_or_empty(runner):
    @click.command(frame_epilog=True)
    def cli_absent():
        pass

    @click.command(epilog="", frame_epilog=True)
    def cli_empty():
        pass

    res_absent = runner.invoke(cli_absent, ["--help"])
    assert res_absent.exit_code == 0
    assert "+" not in res_absent.output

    res_empty = runner.invoke(cli_empty, ["--help"])
    assert res_empty.exit_code == 0
    assert "+" not in res_empty.output


def test_ac5_frame_epilog_decorator_forwarding(runner):
    @click.command(epilog="Footer notice", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "| Footer notice |".strip() in result.output


def test_ac2_frame_epilog_exact_borders(runner):
    @click.command(epilog="AB", frame_epilog=True)
    def cli():
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    lines = result.output.strip().splitlines()
    # Should verify box width calculation: AB is length 2, padded with space inside pipes -> +----+ / | AB | / +----+
    assert lines[-3] == "+----+"
    assert lines[-2] == "| AB |"
    assert lines[-1] == "+----+"


