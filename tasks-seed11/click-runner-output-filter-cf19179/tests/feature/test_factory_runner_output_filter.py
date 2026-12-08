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


def test_backcompat_clirunner_invoke_default_stdout(runner):
    @click.command()
    def cli():
        click.echo("default stdout")

    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.stdout == "default stdout\n"


def test_backcompat_clirunner_invoke_default_stderr(runner):
    @click.command()
    def cli():
        click.echo("default stderr", err=True)

    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.stderr == "default stderr\n"


def test_backcompat_clirunner_invoke_default_output(runner):
    @click.command()
    def cli():
        click.echo("out")
        click.echo("err", err=True)

    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert "out\n" in result.output
    assert "err\n" in result.output


def test_backcompat_clirunner_invoke_exit_code_and_exception(runner):
    @click.command()
    def cli():
        raise RuntimeError("fail")

    result = runner.invoke(cli, catch_exceptions=True)
    assert result.exit_code == 1
    assert isinstance(result.exception, RuntimeError)


def test_ac1_output_filter_none_stdout(runner):
    @click.command()
    def cli():
        click.echo("raw output")

    result = runner.invoke(cli, output_filter=None)
    assert result.stdout == "raw output\n"


def test_ac2_output_filter_custom_stdout(runner):
    @click.command()
    def cli():
        click.echo("some text")

    result = runner.invoke(cli, output_filter=lambda s: s.upper())
    assert result.stdout == "SOME TEXT\n"


def test_ac3_output_filter_custom_stderr(runner):
    @click.command()
    def cli():
        click.echo("error text", err=True)

    result = runner.invoke(cli, output_filter=lambda s: s.upper())
    assert result.stderr == "ERROR TEXT\n"


def test_ac4_output_filter_custom_output(runner):
    @click.command()
    def cli():
        click.echo("out")

    result = runner.invoke(cli, output_filter=lambda s: s.replace("out", "filtered"))
    assert result.output == "filtered\n"


def test_ac5_output_filter_does_not_alter_exit_code_and_return_value(runner):
    @click.command()
    def cli():
        click.echo("test")
        return 42

    result = runner.invoke(cli, output_filter=lambda s: s)
    assert result.exit_code == 0
    assert result.return_value is None


def test_output_filter_newline_normalization(runner):
    @click.command()
    def cli():
        click.echo("line1\r\nline2")

    result = runner.invoke(cli, output_filter=lambda s: s.replace("line", "row"))
    assert result.stdout == "row1\nrow2\n"


def test_output_filter_decode_error_replacement(runner):
    @click.command()
    def cli():
        import sys
        sys.stdout.buffer.write(b"hello\xffworld\n")

    result = runner.invoke(cli, output_filter=lambda s: s.replace("\ufffd", "?"))
    assert result.stdout == "hello?world\n"
