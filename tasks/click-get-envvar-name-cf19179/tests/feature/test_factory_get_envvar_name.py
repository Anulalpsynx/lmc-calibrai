import click
import pytest


def test_envvar_string():
    from click import get_envvar_name

    @click.command()
    @click.option("--count", envvar="MY_COUNT")
    def cli(count):
        pass

    param = cli.params[0]
    assert get_envvar_name(param) == ["MY_COUNT"]


def test_envvar_sequence():
    from click import get_envvar_name

    @click.command()
    @click.option("--mode", envvar=["MY_MODE_A", "MY_MODE_B"])
    def cli(mode):
        pass

    param = cli.params[0]
    assert get_envvar_name(param) == ["MY_MODE_A", "MY_MODE_B"]


def test_envvar_auto_prefix():
    from click import get_envvar_name

    @click.command()
    @click.option("--port")
    def cli(port):
        pass

    ctx = click.Context(cli, auto_envvar_prefix="MYAPP")
    param = cli.params[0]
    assert get_envvar_name(param, ctx) == ["MYAPP_PORT"]


def test_envvar_none():
    from click import get_envvar_name

    @click.command()
    @click.option("--debug")
    def cli(debug):
        pass

    param = cli.params[0]
    assert get_envvar_name(param) == []


def test_envvar_ctx_prefix_none():
    from click import get_envvar_name

    @click.command()
    @click.option("--debug")
    def cli(debug):
        pass

    ctx = click.Context(cli, auto_envvar_prefix=None)
    param = cli.params[0]
    assert get_envvar_name(param, ctx) == []


