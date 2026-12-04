import click
import pytest




def test_confirm_strip_color_true_removes_ansi(runner):
    @click.command()
    def cli():
        styled = click.style('Continue?', fg='red')
        res = click.confirm(styled, default=True, strip_color=True)
        click.echo(str(res))

    result = runner.invoke(cli, input='y\n')
    assert result.exit_code == 0
    assert '\x1b[31m' not in result.output
    assert 'Continue? [Y/n]:' in result.output


def test_confirm_strip_color_true_parses_valid_inputs(runner):
    @click.command()
    def cli():
        styled = click.style('Proceed?', fg='green')
        res1 = click.confirm(styled, default=False, strip_color=True)
        res2 = click.confirm(styled, default=True, strip_color=True)
        click.echo(f"{res1},{res2}")

    result = runner.invoke(cli, input='yes\nn\n')
    assert result.exit_code == 0
    assert 'True,False' in result.output
    assert '\x1b' not in result.output


def test_confirm_strip_color_true_honors_default(runner):
    @click.command()
    def cli():
        styled = click.style('Proceed?', fg='blue')
        res = click.confirm(styled, default=True, strip_color=True)
        click.echo(str(res))

    result = runner.invoke(cli, input='\n')
    assert result.exit_code == 0
    assert 'True' in result.output
    assert '\x1b' not in result.output


def test_confirm_strip_color_true_abort(runner):
    @click.command()
    def cli():
        styled = click.style('Danger!', fg='yellow')
        click.confirm(styled, abort=True, strip_color=True)

    result = runner.invoke(cli, input='n\n')
    assert result.exit_code != 0
    assert '\x1b' not in result.output


def test_confirm_error_invalid_input_with_strip_color(runner):
    @click.command()
    def cli():
        styled = click.style('Continue?', fg='red')
        click.confirm(styled, default=True, strip_color=True)

    result = runner.invoke(cli, input='maybe\ny\n')
    assert result.exit_code == 0
    assert 'Error: invalid input' in result.output
    assert '\x1b' not in result.output




def test_confirm_strip_color_true_removes_ansi_ac2(runner):
    @click.command()
    def cli():
        styled = click.style('Continue?', fg='red')
        res = click.confirm(styled, default=True, strip_color=True)
        click.echo(str(res))

    result = runner.invoke(cli, input='y\n')
    assert result.exit_code == 0
    assert '\x1b[31m' not in result.output
    assert 'Continue? [Y/n]:' in result.output


def test_confirm_strip_color_true_parses_valid_inputs_ac3(runner):
    @click.command()
    def cli():
        styled = click.style('Proceed?', fg='green')
        res1 = click.confirm(styled, default=False, strip_color=True)
        res2 = click.confirm(styled, default=True, strip_color=True)
        click.echo(f"{res1},{res2}")

    result = runner.invoke(cli, input='yes\nn\n')
    assert result.exit_code == 0
    assert 'True,False' in result.output
    assert '\x1b' not in result.output


def test_confirm_strip_color_true_honors_default_ac4(runner):
    @click.command()
    def cli():
        styled = click.style('Proceed?', fg='blue')
        res = click.confirm(styled, default=True, strip_color=True)
        click.echo(str(res))

    result = runner.invoke(cli, input='\n')
    assert result.exit_code == 0
    assert 'True' in result.output
    assert '\x1b' not in result.output


def test_confirm_strip_color_true_abort_ac5(runner):
    @click.command()
    def cli():
        styled = click.style('Danger!', fg='yellow')
        click.confirm(styled, abort=True, strip_color=True)

    result = runner.invoke(cli, input='n\n')
    assert result.exit_code != 0
    assert '\x1b' not in result.output
