import click
import pytest


def test_mutually_exclusive_failure(runner):
    @click.command()
    @click.option('--foo', mutually_exclusive_with=['bar'])
    @click.option('--bar')
    def cli(foo, bar):
        pass

    result = runner.invoke(cli, ['--foo', '1', '--bar', '2'], standalone_mode=False)
    assert result.exit_code != 0
    assert isinstance(result.exception, click.BadParameter)
    assert "mutually exclusive" in str(result.exception)


def test_mutually_exclusive_success(runner):
    @click.command()
    @click.option('--foo', mutually_exclusive_with=['bar'])
    @click.option('--bar')
    def cli(foo, bar):
        pass

    result = runner.invoke(cli, ['--foo', '1'], standalone_mode=False)
    assert result.exit_code == 0


def test_required_with_failure(runner):
    @click.command()
    @click.option('--username', required_with=['password'])
    @click.option('--password')
    def cli(username, password):
        pass

    result = runner.invoke(cli, ['--username', 'admin'], standalone_mode=False)
    assert result.exit_code != 0
    assert isinstance(result.exception, (click.MissingParameter, click.BadParameter))
    assert "requires" in str(result.exception)


def test_required_with_success(runner):
    @click.command()
    @click.option('--username', required_with=['password'])
    @click.option('--password')
    def cli(username, password):
        pass

    result = runner.invoke(cli, ['--username', 'admin', '--password', 'secret'], standalone_mode=False)
    assert result.exit_code == 0


def test_constraints_not_active_unprovided(runner):
    @click.command()
    @click.option('--foo', mutually_exclusive_with=['bar'])
    @click.option('--bar', required_with=['baz'])
    @click.option('--baz')
    def cli(foo, bar, baz):
        pass

    result = runner.invoke(cli, [], standalone_mode=False)
    assert result.exit_code == 0


def test_parameter_sources_default_fallback(runner):
    @click.command()
    @click.option('--foo', required_with=['bar'], default='default-val')
    @click.option('--bar', default='bar-default')
    def cli(foo, bar):
        pass

    result = runner.invoke(cli, [], standalone_mode=False)
    assert result.exit_code == 0


def test_backcompat_option_basic(runner):
    @click.command()
    @click.option("--foo")
    @click.option("--bar")
    def cli(foo, bar):
        click.echo(f"{foo}-{bar}")

    result = runner.invoke(cli, ["--foo", "1", "--bar", "2"], standalone_mode=False)
    assert result.exit_code == 0
    assert result.output == "1-2\n"


def test_backcompat_argument_basic(runner):
    @click.command()
    @click.argument("foo")
    @click.argument("bar")
    def cli(foo, bar):
        click.echo(f"{foo}-{bar}")

    result = runner.invoke(cli, ["a", "b"], standalone_mode=False)
    assert result.exit_code == 0
    assert result.output == "a-b\n"


def test_backcompat_parameter_source(runner):
    @click.command()
    @click.option("--foo", default="default_val")
    def cli(foo):
        ctx = click.get_current_context()
        click.echo(ctx.get_parameter_source("foo").name)

    result = runner.invoke(cli, [], standalone_mode=False)
    assert result.exit_code == 0
    assert result.output.strip() == "DEFAULT"
