import click
import pytest


def test_contextual_default_callable_invocation(runner):
    @click.command()
    @click.option("--val", default=lambda ctx: "computed-default")
    @click.pass_context
    def cli(ctx, val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "Val: computed-default\n"


def test_contextual_default_accesses_context_features(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = {"scope_val": "obj-value"}
        ctx.meta["meta_val"] = "meta-value"

    @cli.command()
    @click.option(
        "--val",
        default=lambda ctx: f"{ctx.obj['scope_val']}-{ctx.meta['meta_val']}",
    )
    def sub(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, ["sub"])
    assert result.exit_code == 0
    assert result.output == "Val: obj-value-meta-value\n"


def test_cli_argument_overrides_contextual_default(runner):
    called = []

    def default_provider(ctx):
        called.append(True)
        return "default"

    @click.command()
    @click.option("--val", default=default_provider)
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, ["--val", "explicit"])
    assert result.exit_code == 0
    assert result.output == "Val: explicit\n"
    assert not called


def test_envvar_overrides_contextual_default(runner, monkeypatch):
    monkeypatch.setenv("TEST_VAL", "env-value")
    called = []

    def default_provider(ctx):
        called.append(True)
        return "default"

    @click.command()
    @click.option("--val", envvar="TEST_VAL", default=default_provider)
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "Val: env-value\n"
    assert not called


def test_default_map_precedence_over_contextual_default(runner):
    called = []

    def default_provider(ctx):
        called.append(True)
        return "default"

    @click.command()
    @click.option("--val", default=default_provider)
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [], default_map={"val": "map-value"})
    assert result.exit_code == 0
    assert result.output == "Val: map-value\n"
    assert not called


def test_default_provider_exception_handling(runner):
    @click.command()
    @click.option("--val", default=lambda ctx: 1 / 0)
    def cli(val):
        click.echo(f"Value: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 2
    assert "Error:" in result.output


def test_contextual_default_provider_basic(runner):
    @click.command()
    @click.option('--user', default=lambda ctx: ctx.obj.get('default_user', 'guest'))
    @click.pass_context
    def cli(ctx, user):
        click.echo(f'User: {user}')

    result = runner.invoke(cli, obj={'default_user': 'admin'})
    assert result.exit_code == 0
    assert result.output.strip() == 'User: admin'


def test_default_provider_exception_raises_bad_parameter(runner):
    @click.command()
    @click.option('--num', default=lambda ctx: int('not-an-int'))
    def cli(num):
        click.echo(f'Num: {num}')

    result = runner.invoke(cli, [])
    assert result.exit_code == 2
    assert 'Error' in result.output


def test_ac1_callable_default_receives_context(runner):
    @click.command()
    @click.option("--name", default=lambda ctx: ctx.info_name)
    def cli(name):
        click.echo(f"Name: {name}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "Name: cli\n"


def test_ac2_cli_argument_prevents_default_provider_call(runner):
    called = []

    @click.command()
    @click.option("--val", default=lambda ctx: called.append(True) or "default")
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, ["--val", "override"])
    assert result.exit_code == 0
    assert result.output == "Val: override\n"
    assert not called


def test_ac3_envvar_prevents_default_provider_call(runner, monkeypatch):
    monkeypatch.setenv("MY_VAL", "env-override")
    called = []

    @click.command()
    @click.option("--val", envvar="MY_VAL", default=lambda ctx: called.append(True) or "default")
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "Val: env-override\n"
    assert not called


def test_ac4_default_map_takes_precedence(runner):
    called = []

    @click.command()
    @click.option("--val", default=lambda ctx: called.append(True) or "default")
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [], default_map={"val": "map-override"})
    assert result.exit_code == 0
    assert result.output == "Val: map-override\n"
    assert not called


def test_ac5_exception_propagates_as_bad_parameter(runner):
    @click.command()
    @click.option("--val", default=lambda ctx: float("not-a-float"))
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 2
    assert "Error:" in result.output


def test_zero_arg_callable_default(runner):
    @click.command()
    @click.option("--val", default=lambda: "zero-arg")
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "Val: zero-arg\n"


def test_zero_arg_callable_default_with_explicit_arg(runner):
    called = []

    @click.command()
    @click.option("--val", default=lambda: called.append(True) or "zero-arg")
    def cli(val):
        click.echo(f"Val: {val}")

    result = runner.invoke(cli, ["--val", "explicit"])
    assert result.exit_code == 0
    assert result.output == "Val: explicit\n"
    assert not called
