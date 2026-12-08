# Review hardening (independent assessment, 2026-12-08): passing ctx.parent instead of the root
# context scored 1.0, because every generated test either had the root as the direct parent or
# only read ctx.obj (which is inherited). This test needs two levels of nesting and checks identity.
import click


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
