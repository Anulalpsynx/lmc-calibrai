import click
import pytest
from click.testing import CliRunner


def test_case_sensitive_attribute():
    """AC1: Verify that case_sensitive attribute is correctly set and defaults to True."""
    from click import Group, group
    
    # Test Group constructor default
    g1 = Group()
    assert g1.case_sensitive is True
    
    # Test Group constructor explicit
    g2 = Group(case_sensitive=False)
    assert g2.case_sensitive is False
    
    # Test @click.group decorator explicit
    @group(case_sensitive=False)
    def cli():
        pass
    assert cli.case_sensitive is False


def test_case_sensitive_default_behavior(runner):
    """AC2: Verify that by default, subcommand resolution is case-sensitive."""
    import click
    
    @click.group()
    def cli():
        pass

    @cli.command(name='status')
    def status():
        click.echo('ok')

    # 'STATUS' should not match 'status' when case_sensitive=True
    result = runner.invoke(cli, ['STATUS'])
    assert result.exit_code != 0
    assert "No such command 'STATUS'" in result.output


def test_case_insensitive_resolution(runner):
    """AC3: Verify that case_sensitive=False allows case-insensitive matching."""
    import click
    
    @click.group(case_sensitive=False)
    def cli():
        pass

    @cli.command(name='status')
    def status():
        click.echo('ok')

    # 'STATUS' should match 'status' when case_sensitive=False
    result = runner.invoke(cli, ['STATUS'])
    assert result.exit_code == 0
    assert "ok" in result.output


def test_exact_match_priority(runner):
    """AC4: Verify that exact matches take priority over case-insensitive matches."""
    import click
    
    @click.group(case_sensitive=False)
    def cli():
        pass

    @cli.command(name='status')
    def s_low():
        click.echo('lower')

    @cli.command(name='STATUS')
    def s_up():
        click.echo('upper')

    # Exact match 'status' should call s_low
    res1 = runner.invoke(cli, ['status'])
    assert "lower" in res1.output

    # Exact match 'STATUS' should call s_up
    res2 = runner.invoke(cli, ['STATUS'])
    assert "upper" in res2.output


def test_ambiguous_match_error(runner):
    """AC5: Verify that ambiguous matches raise UsageError with the correct message and sorting."""
    import click
    
    @click.group(case_sensitive=False)
    def cli():
        pass

    @cli.command(name='status')
    def s1():
        pass

    @cli.command(name='STATUS')
    def s2():
        pass

    # 'Status' matches both 'status' and 'STATUS'. 
    # Sorted alphabetically: 'STATUS' (S=83), 'status' (s=115)
    result = runner.invoke(cli, ['Status'])
    assert result.exit_code == 2
    assert "Error: Subcommand 'Status' is ambiguous. Possible matches: STATUS, status" in result.output


def test_list_commands_preserves_casing():
    """AC6: Verify that list_commands preserves original casing regardless of case_sensitive setting."""
    import click
    
    @click.group(case_sensitive=False)
    def cli():
        pass

    @cli.command(name='status')
    def s1():
        pass

    @cli.command(name='BUILD')
    def s2():
        pass

    ctx = click.Context(cli)
    cmds = cli.list_commands(ctx)
    assert 'status' in cmds
    assert 'BUILD' in cmds
    assert len(cmds) == 2


def test_chained_commands_case_insensitive(runner):
    """AC7: Verify that chained commands are resolved case-insensitively when case_sensitive=False."""
    import click
    
    @click.group(chain=True, case_sensitive=False)
    def cli():
        pass

    @cli.command(name='one')
    def one():
        click.echo('1')

    @cli.command(name='two')
    def two():
        click.echo('2')

    # Mixed case invocation of chained commands
    result = runner.invoke(cli, ['ONE', 'Two'])
    assert result.exit_code == 0
    assert "1\n2" in result.output


def test_nested_group_independence(runner):
    """AC8: Verify that case_sensitive settings are independent in nested hierarchies."""
    import click
    
    @click.group(case_sensitive=False)
    def parent():
        pass

    @parent.group(case_sensitive=True)
    def child():
        pass

    @child.command(name='test')
    def test():
        click.echo('ok')

    # Parent matches 'CHILD' case-insensitively
    # Child matches 'test' case-sensitively
    res1 = runner.invoke(parent, ['CHILD', 'test'])
    assert res1.exit_code == 0
    assert "ok" in res1.output

    # Child should reject 'TEST' because case_sensitive=True
    res2 = runner.invoke(parent, ['CHILD', 'TEST'])
    assert res2.exit_code != 0
    assert "No such command 'TEST'" in res2.output


def test_backcompat_default_group_resolution(runner):
    @click.group()
    def cli():
        pass

    @cli.command()
    def status():
        click.echo("ok")

    res_exact = runner.invoke(cli, ["status"])
    assert res_exact.exit_code == 0
    assert res_exact.output == "ok\n"

    res_upper = runner.invoke(cli, ["STATUS"])
    assert res_upper.exit_code == 2
    assert "Error: No such command 'STATUS'." in res_upper.output

    res_mixed = runner.invoke(cli, ["Status"])
    assert res_mixed.exit_code == 2
    assert "Error: No such command 'Status'." in res_mixed.output


def test_backcompat_get_command_and_list_commands():
    cli = click.Group()

    @cli.command("lower_cmd")
    def cmd1():
        pass

    @cli.command("UPPER_CMD")
    def cmd2():
        pass

    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["UPPER_CMD", "lower_cmd"]

    assert cli.get_command(ctx, "lower_cmd") is cmd1
    assert cli.get_command(ctx, "UPPER_CMD") is cmd2

    assert cli.get_command(ctx, "LOWER_CMD") is None
    assert cli.get_command(ctx, "upper_cmd") is None


def test_backcompat_chained_commands_casing(runner):
    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    def first():
        click.echo("1")

    @cli.command()
    def second():
        click.echo("2")

    res_exact = runner.invoke(cli, ["first", "second"])
    assert res_exact.exit_code == 0
    assert res_exact.output == "1\n2\n"

    res_wrong = runner.invoke(cli, ["FIRST", "second"])
    assert res_wrong.exit_code == 2
    assert "Error: No such command 'FIRST'." in res_wrong.output


def test_backcompat_nested_groups_casing(runner):
    @click.group()
    def parent():
        pass

    @parent.group()
    def child():
        pass

    @child.command()
    def run():
        click.echo("running")

    res_parent = runner.invoke(parent, ["CHILD", "run"])
    assert res_parent.exit_code == 2
    assert "Error: No such command 'CHILD'." in res_parent.output

    res_child = runner.invoke(parent, ["child", "RUN"])
    assert res_child.exit_code == 2
    assert "Error: No such command 'RUN'." in res_child.output

    res_ok = runner.invoke(parent, ["child", "run"])
    assert res_ok.exit_code == 0
    assert res_ok.output == "running\n"
