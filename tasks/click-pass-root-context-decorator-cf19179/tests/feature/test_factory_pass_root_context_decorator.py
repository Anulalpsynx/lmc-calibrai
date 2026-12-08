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


# Review hardening (independent assessment, 2026-12-08): passing ctx.parent instead of the root
# context scored 1.0, because every generated test either had the root as the direct parent or
# only read ctx.obj (which is inherited). This test needs two levels of nesting and checks identity.


def test_pass_root_context_is_root_not_parent(runner):
    seen = {}

    @click.group()
    def cli():
        pass

    @cli.group()
    def mid():
        pass

    @mid.command()
    @click.pass_context
    @click.pass_root_context
    def leaf(root_ctx, ctx):
        seen["root"] = root_ctx is ctx.find_root()
        seen["not_parent"] = root_ctx is not ctx.parent
        seen["no_parent"] = root_ctx.parent is None
        click.echo(root_ctx.info_name)

    result = runner.invoke(cli, ["mid", "leaf"], prog_name="tool")
    assert result.exit_code == 0, result.output
    assert seen == {"root": True, "not_parent": True, "no_parent": True}
    assert result.output.strip() == "tool"


def test_backcompat_pass_context_standalone_raises():
    @click.pass_context
    def standalone(ctx):
        pass

    with pytest.raises(RuntimeError) as exc_info:
        standalone()

    with pytest.raises(RuntimeError) as exc_info_direct:
        click.get_current_context()

    assert str(exc_info.value) == str(exc_info_direct.value)


def test_backcompat_context_find_root_behavior(runner):
    root_seen = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.ensure_object(dict)
        ctx.obj["root_key"] = "root_val"

    @cli.group()
    def g1():
        pass

    @g1.command()
    @click.pass_context
    def cmd(ctx):
        root = ctx.find_root()
        root_seen.append(root)
        click.echo(root.obj["root_key"])

    result = runner.invoke(cli, ["g1", "cmd"])
    assert result.exit_code == 0
    assert result.output.strip() == "root_val"
    assert root_seen[0].parent is None


def test_backcompat_pass_context_and_obj_with_options_args(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = {"setting": "enabled"}

    @cli.command()
    @click.argument("name")
    @click.option("--count", default=1, type=int)
    @click.pass_context
    @click.pass_obj
    def run(obj, ctx, name, count):
        click.echo(f"{name}:{count}:{obj['setting']}:{ctx.command.name}")

    result = runner.invoke(cli, ["run", "test", "--count", "3"])
    assert result.exit_code == 0
    assert result.output.strip() == "test:3:enabled:run"


def test_backcompat_make_pass_decorator(runner):
    class Config:
        def __init__(self, val):
            self.val = val

    pass_config = click.make_pass_decorator(Config)

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = Config("hello")

    @cli.command()
    @pass_config
    def show(config):
        click.echo(config.val)

    result = runner.invoke(cli, ["show"])
    assert result.exit_code == 0
    assert result.output.strip() == "hello"


def test_backcompat_get_current_context(runner):
    @click.command()
    def cli():
        ctx = click.get_current_context()
        click.echo(ctx.command.name)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output.strip() == "cli"
