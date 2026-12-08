import click
import pytest


def test_choice_aliases_init_success(runner):
    choice_type = click.Choice(['json', 'yaml'], aliases={'yml': 'yaml', 'j': 'json'})
    assert choice_type.convert('yml', None, None) == 'yaml'


def test_choice_aliases_init_invalid_target(runner):
    with pytest.raises(ValueError, match="Alias target 'xml' is not one of the choices."):
        click.Choice(['yaml'], aliases={'yml': 'xml'})


def test_choice_aliases_convert_resolution(runner):
    @click.command()
    @click.option('--format', type=click.Choice(['json', 'yaml'], aliases={'yml': 'yaml', 'j': 'json'}))
    def cli(format):
        click.echo(f'Selected: {format}')

    result = runner.invoke(cli, ['--format', 'yml'])
    assert result.exit_code == 0
    assert result.output.strip() == 'Selected: yaml'


def test_choice_aliases_case_insensitive(runner):
    @click.command()
    @click.option('--mode', type=click.Choice(['development', 'production'], case_sensitive=False, aliases={'dev': 'development'}))
    def cli(mode):
        click.echo(f'Mode: {mode}')

    result = runner.invoke(cli, ['--mode', 'DEV'])
    assert result.exit_code == 0
    assert result.output.strip() == 'Mode: development'


def test_choice_aliases_case_sensitive_strict(runner):
    @click.command()
    @click.option('--mode', type=click.Choice(['development', 'production'], case_sensitive=True, aliases={'dev': 'development'}))
    def cli(mode):
        click.echo(f'Mode: {mode}')

    result = runner.invoke(cli, ['--mode', 'dev'])
    assert result.exit_code == 0
    assert result.output.strip() == 'Mode: development'

    result_upper = runner.invoke(cli, ['--mode', 'DEV'])
    assert result_upper.exit_code != 0


def test_choice_aliases_help_and_errors_omit_aliases(runner):
    @click.command()
    @click.option('--format', type=click.Choice(['json', 'yaml'], aliases={'yml': 'yaml'}))
    def cli(format):
        pass

    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert 'json' in result.output
    assert 'yaml' in result.output
    assert 'yml' not in result.output

    result_err = runner.invoke(cli, ['--format', 'invalid'])
    assert result_err.exit_code != 0
    assert 'json' in result_err.output
    assert 'yaml' in result_err.output
    assert 'yml' not in result_err.output


def test_backcompat_choice_basic(runner):
    @click.command()
    @click.option('--choice', type=click.Choice(['a', 'b']))
    def cli(choice):
        click.echo(choice)

    result = runner.invoke(cli, ['--choice', 'a'])
    assert result.exit_code == 0
    assert result.output.strip() == 'a'


def test_backcompat_choice_case_sensitive(runner):
    @click.command()
    @click.option('--choice', type=click.Choice(['Apple', 'Banana'], case_sensitive=True))
    def cli(choice):
        click.echo(choice)

    result = runner.invoke(cli, ['--choice', 'apple'])
    assert result.exit_code != 0

    result_valid = runner.invoke(cli, ['--choice', 'Apple'])
    assert result_valid.exit_code == 0
    assert result_valid.output.strip() == 'Apple'


def test_backcompat_choice_case_insensitive(runner):
    @click.command()
    @click.option('--choice', type=click.Choice(['Apple', 'Banana'], case_sensitive=False))
    def cli(choice):
        click.echo(choice)

    result = runner.invoke(cli, ['--choice', 'apple'])
    assert result.exit_code == 0
    assert result.output.strip() == 'Apple'


def test_backcompat_choice_help(runner):
    @click.command()
    @click.option('--choice', type=click.Choice(['foo', 'bar']))
    def cli(choice):
        pass

    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert 'foo' in result.output
    assert 'bar' in result.output


def test_backcompat_choice_invalid_error(runner):
    @click.command()
    @click.option('--choice', type=click.Choice(['foo', 'bar']))
    def cli(choice):
        pass

    result = runner.invoke(cli, ['--choice', 'baz'])
    assert result.exit_code != 0
    assert 'foo' in result.output
    assert 'bar' in result.output
