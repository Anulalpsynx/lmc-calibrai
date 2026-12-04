import click
import pytest


def test_output_filter_none(runner):
    @click.command()
    def cli():
        click.echo("hello")

    result = runner.invoke(cli, output_filter=None)
    assert result.stdout == "hello\n"


def test_output_filter_stdout(runner):
    @click.command()
    def cli():
        click.echo("hello 2026-03-30")

    result = runner.invoke(cli, output_filter=lambda s: s.replace("2026-03-30", "DATE"))
    assert result.stdout == "hello DATE\n"


def test_output_filter_stderr(runner):
    @click.command()
    def cli():
        click.echo("error 2026-03-30", err=True)

    result = runner.invoke(cli, output_filter=lambda s: s.replace("2026-03-30", "DATE"))
    assert result.stderr == "error DATE\n"


def test_output_filter_output(runner):
    @click.command()
    def cli():
        click.echo("stdout 2026-03-30")
        click.echo("stderr 2026-03-30", err=True)

    result = runner.invoke(cli, output_filter=lambda s: s.replace("2026-03-30", "DATE"))
    assert "stdout DATE" in result.output
    assert "stderr DATE" in result.output




def test_output_filter_exception_propagation(runner):
    @click.command()
    def cli():
        click.echo("hello")

    def bad_filter(s):
        raise ValueError("filter error")

    with pytest.raises(ValueError, match="filter error"):
        runner.invoke(cli, output_filter=bad_filter, catch_exceptions=False)


def test_output_filter_none_raw(runner):
    @click.command()
    def cli():
        click.echo("hello\r\nworld")

    result = runner.invoke(cli, output_filter=None)
    assert result.stdout == "hello\nworld\n"


def test_output_filter_custom_stdout(runner):
    @click.command()
    def cli():
        click.echo("hello\r\nworld")

    result = runner.invoke(cli, output_filter=lambda s: s.upper())
    assert result.stdout == "HELLO\nWORLD\n"






def test_output_filter_preserves_exit_code_and_return_value(runner):
    @click.command()
    def cli():
        click.echo("data")
        return 42

    result = runner.invoke(cli, output_filter=lambda s: "filtered")
    assert result.exit_code == 0
    assert result.return_value is None


def test_ac1_output_filter_none(runner):
    @click.command()
    def cli():
        click.echo("raw output")

    result = runner.invoke(cli, output_filter=None)
    assert result.stdout == "raw output\n"


def test_ac2_output_filter_stdout(runner):
    @click.command()
    def cli():
        click.echo("stdout data")

    result = runner.invoke(cli, output_filter=lambda s: s.replace("data", "filtered"))
    assert result.stdout == "stdout filtered\n"


def test_ac3_output_filter_stderr(runner):
    @click.command()
    def cli():
        click.echo("stderr data", err=True)

    result = runner.invoke(cli, output_filter=lambda s: s.replace("data", "filtered"))
    assert result.stderr == "stderr filtered\n"


def test_ac4_output_filter_output(runner):
    @click.command()
    def cli():
        click.echo("out data")
        click.echo("err data", err=True)

    result = runner.invoke(cli, output_filter=lambda s: s.replace("data", "filtered"))
    assert "out filtered" in result.output
    assert "err filtered" in result.output


def test_ac5_output_filter_preserves_exit_code(runner):
    @click.command()
    def cli():
        click.echo("test")
        raise click.exceptions.Exit(3)

    result = runner.invoke(cli, output_filter=lambda s: "filtered", catch_exceptions=True)
    assert result.exit_code == 3


def test_output_filter_newline_normalization(runner):
    @click.command()
    def cli():
        click.click_log = None
        click.echo("line1\r\nline2")

    result = runner.invoke(cli, output_filter=lambda s: s)
    assert result.stdout == "line1\nline2\n"
