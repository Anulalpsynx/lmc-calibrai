import os
import click
import pytest


def test_context_and_command_accept_strict_envvar_prefix(runner):
    from click import Context, Command
    
    ctx = Context(Command("test"), strict_envvar_prefix=True)
    assert ctx.strict_envvar_prefix is True

    cmd = Command("test", strict_envvar_prefix=True)
    assert cmd.strict_envvar_prefix is True

    ctx_default = Context(Command("test"))
    assert ctx_default.strict_envvar_prefix is False

    cmd_default = Command(
        "test"
    )
    assert cmd_default.strict_envvar_prefix is False


def test_default_behavior_without_strict_prefix(runner, monkeypatch):
    monkeypatch.setenv("OTHER_VAR", "val")

    @click.command()
    @click.option("--other-var", envvar="OTHER_VAR")
    def cli(other_var):
        click.echo(other_var)

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "val"


def test_strict_prefix_ignores_unrelated_envvars(runner, monkeypatch):
    monkeypatch.setenv("OTHER_VAR", "val")
    monkeypatch.setenv("MYCLI_OTHER_VAR", "prefixed_val")

    @click.command(strict_envvar_prefix=True)
    @click.option("--other-var")
    def cli(other_var):
        click.echo(str(other_var))

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "prefixed_val"


def test_strict_prefix_ignores_non_matching_auto_envvars(runner, monkeypatch):
    monkeypatch.setenv("OTHER_VAR", "val")

    @click.command(strict_envvar_prefix=True)
    @click.option("--other-var")
    def cli(other_var):
        click.echo(str(other_var))

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "None"


def test_parameter_source_tracking_with_strict_prefix(runner, monkeypatch):
    monkeypatch.setenv("MYCLI_MY_OPT", "correct_val")
    monkeypatch.setenv("MY_OPT", "wrong_val")

    source_captured = None

    @click.command(strict_envvar_prefix=True)
    @click.option("--my-opt")
    def cli(my_opt):
        nonlocal source_captured
        ctx = click.get_current_context()
        source_captured = ctx.get_parameter_source("my_opt")
        click.echo(my_opt)

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "correct_val"

    from click import ParameterSource
    assert source_captured == ParameterSource.ENVIRONMENT


def test_ac1_context_and_command_accept_strict_envvar_prefix():
    from click import Context, Command

    cmd = Command(name="test", strict_envvar_prefix=True)
    assert cmd.strict_envvar_prefix is True

    cmd_default = Command(name="test")
    assert cmd_default.strict_envvar_prefix is False

    ctx = Context(cmd, strict_envvar_prefix=True)
    assert ctx.strict_envvar_prefix is True

    ctx_default = Context(cmd)
    assert ctx_default.strict_envvar_prefix is False


def test_ac2_default_behavior_without_strict_prefix(runner):
    os.environ['OTHER_VAR'] = 'val'
    @click.command()
    @click.option('--other-var', envvar='OTHER_VAR')
    def cli(other_var):
        click.echo(other_var)

    result = runner.invoke(cli, auto_envvar_prefix='MYCLI')
    assert result.exit_code == 0
    assert result.output.strip() == 'val'
    if 'OTHER_VAR' in os.environ:
        del os.environ['OTHER_VAR']


def test_ac3_strict_prefix_ignores_unrelated_envvars(runner):
    os.environ['OTHER_VAR'] = 'val'
    @click.command(strict_envvar_prefix=True)
    @click.option('--other-var', envvar='OTHER_VAR')
    def cli(other_var):
        click.echo(str(other_var))

    result = runner.invoke(cli, auto_envvar_prefix='MYCLI')
    assert result.exit_code == 0
    assert result.output.strip() == 'None'
    if 'OTHER_VAR' in os.environ:
        del os.environ['OTHER_VAR']


def test_ac4_parameter_source_tracking_with_strict_prefix(runner):
    os.environ['MYCLI_OTHER_VAR'] = 'strict_val'
    source_recorded = []

    @click.command(strict_envvar_prefix=True)
    @click.option('--other-var')
    def cli(other_var):
        ctx = click.get_current_context()
        source_recorded.append(ctx.get_parameter_source('other_var'))
        click.echo(other_var)

    result = runner.invoke(cli, auto_envvar_prefix='MYCLI')
    assert result.exit_code == 0
    assert result.output.strip() == 'strict_val'
    from click import ParameterSource
    assert source_recorded[0] == ParameterSource.ENVIRONMENT
    if 'MYCLI_OTHER_VAR' in os.environ:
        del os.environ['MYCLI_OTHER_VAR']


def test_backcompat_auto_envvar_prefix_basic(runner, monkeypatch):
    monkeypatch.setenv("MYCLI_COUNT", "5")

    @click.command()
    @click.option("--count", type=int)
    def cli(count):
        click.echo(f"count: {count}")

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "count: 5"


def test_backcompat_auto_envvar_prefix_nested_group(runner, monkeypatch):
    monkeypatch.setenv("MYGROUP_SUB_VALUE", "nested")

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--value")
    def sub(value):
        click.echo(f"value: {value}")

    result = runner.invoke(cli, ["sub"], auto_envvar_prefix="MYGROUP")
    assert result.exit_code == 0
    assert result.output.strip() == "value: nested"


def test_backcompat_explicit_envvar_precedence(runner, monkeypatch):
    monkeypatch.setenv("EXPLICIT_VAR", "explicit_val")
    monkeypatch.setenv("MYCLI_OTHER", "auto_val")

    @click.command()
    @click.option("--other", envvar="EXPLICIT_VAR")
    def cli(other):
        click.echo(other)

    result = runner.invoke(cli, auto_envvar_prefix="MYCLI")
    assert result.exit_code == 0
    assert result.output.strip() == "explicit_val"


def test_backcompat_context_default_init(runner):
    ctx = click.Context(click.Command("test"), auto_envvar_prefix="MYCLI")
    assert ctx.auto_envvar_prefix == "MYCLI"
