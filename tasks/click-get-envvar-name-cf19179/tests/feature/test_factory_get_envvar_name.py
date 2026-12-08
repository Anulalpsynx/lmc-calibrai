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


def test_backcompat_option_envvar_single(runner):
    @click.command()
    @click.option("--count", envvar="MY_COUNT", type=int)
    def cli(count):
        click.echo(f"count={count}")

    result = runner.invoke(cli, [], env={"MY_COUNT": "5"})
    assert result.exit_code == 0
    assert result.output == "count=5\n"


def test_backcompat_option_envvar_list(runner):
    @click.command()
    @click.option("--mode", envvar=["MY_MODE_A", "MY_MODE_B"])
    def cli(mode):
        click.echo(f"mode={mode}")

    result = runner.invoke(cli, [], env={"MY_MODE_B": "fast"})
    assert result.exit_code == 0
    assert result.output == "mode=fast\n"


def test_backcompat_auto_envvar_prefix(runner):
    @click.command(context_settings={"auto_envvar_prefix": "MYAPP"})
    @click.option("--port", type=int)
    def cli(port):
        click.echo(f"port={port}")

    result = runner.invoke(cli, [], env={"MYAPP_PORT": "8080"})
    assert result.exit_code == 0
    assert result.output == "port=8080\n"


def test_backcompat_context_auto_envvar_prefix_attr():
    @click.command()
    @click.option("--debug/--no-debug")
    def cli(debug):
        pass

    ctx = click.Context(cli, auto_envvar_prefix="TEST")
    assert ctx.auto_envvar_prefix == "TEST"
    param = cli.params[0]
    assert param.name == "debug"
    assert param.envvar is None
