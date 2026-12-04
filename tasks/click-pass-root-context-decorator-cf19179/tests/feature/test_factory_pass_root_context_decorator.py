import click
import pytest


def test_pass_root_context_injection(runner):
    @click.group()
    @click.option('--debug/--no-debug', default=False)
    @click.pass_context
    def cli(ctx, debug):
        ctx.ensure_object(dict)
        ctx.obj['debug'] = debug

    @cli.group()
    def sub():
        pass

    @sub.command()
    @click.pass_root_context
    def deep(root_ctx):
        click.echo(f"Debug is {root_ctx.obj['debug']}")

    result = runner.invoke(cli, ['--debug', 'sub', 'deep'])
    assert result.exit_code == 0
    assert result.output.strip() == "Debug is True"


def test_pass_root_context_is_find_root(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        pass

    @cli.command()
    @click.pass_context
    @click.pass_root_context
    def cmd(root_ctx, ctx):
        assert root_ctx is ctx.find_root()
        click.echo("OK")

    result = runner.invoke(cli, ['cmd'])
    assert result.exit_code == 0
    assert result.output.strip() == "OK"


def test_pass_root_context_outside_context():
    from click import pass_root_context

    @pass_root_context
    def standalone(root_ctx):
        pass

    with pytest.raises(RuntimeError):
        standalone()


def test_pass_root_context_with_options_and_arguments(runner):
    @click.group()
    @click.option('--env', default='production')
    @click.pass_context
    def cli(ctx, env):
        ctx.ensure_object(dict)
        ctx.obj['env'] = env

    @cli.command()
    @click.argument('target')
    @click.option('--name', required=True)
    @click.pass_root_context
    def deploy(root_ctx, target, name):
        click.echo(f"Deploying {name} to {root_ctx.obj['env']} at {target}")

    result = runner.invoke(cli, ['--env', 'staging', 'deploy', 'us-west', '--name', 'api'])
    assert result.exit_code == 0
    assert result.output.strip() == "Deploying api to staging at us-west"


def test_pass_root_context_arbitrary_nesting(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.ensure_object(dict)
        ctx.obj['val'] = 42

    @cli.group()
    def l1():
        pass

    @l1.group()
    def l2():
        pass

    @l2.command()
    @click.pass_root_context
    def leaf(root_ctx):
        click.echo(f"Val is {root_ctx.obj['val']}")

    result = runner.invoke(cli, ['l1', 'l2', 'leaf'])
    assert result.exit_code == 0
    assert result.output.strip() == "Val is 42"


