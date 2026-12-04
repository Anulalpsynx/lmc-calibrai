import click
import pytest


def test_interactive_option_prompting(runner):
    @click.command()
    @click.option('--name', interactive=True, help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, input='Alice\n')
    assert result.exit_code == 0
    assert 'Your name: ' in result.output
    assert 'Hello Alice!' in result.output


def test_interactive_option_skipped_when_provided(runner):
    @click.command()
    @click.option('--name', interactive=True, help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, ['--name', 'Bob'])
    assert result.exit_code == 0
    assert 'Your name:' not in result.output
    assert 'Hello Bob!' in result.output


def test_interactive_option_env_variable(runner, monkeypatch):
    monkeypatch.setenv('CLI_NAME', 'Charlie')

    @click.command()
    @click.option('--name', interactive=True, envvar='CLI_NAME', help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert 'Your name:' not in result.output
    assert 'Hello Charlie!' in result.output




def test_interactive_option_with_default(runner):
    @click.command()
    @click.option('--name', interactive=True, default='Eve', help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert 'Your name:' not in result.output
    assert 'Hello Eve!' in result.output


def test_interactive_option_custom_prompt_message(runner):
    @click.command()
    @click.option('--name', interactive=True, prompt_message='Please tell me your name', help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, input='Frank\n')
    assert result.exit_code == 0
    assert 'Please tell me your name: ' in result.output
    assert 'Hello Frank!' in result.output


def test_interactive_option_default_map(runner):
    @click.command()
    @click.option('--name', interactive=True, help='Your name')
    def cli(name):
        click.echo(f'Hello {name}!')

    result = runner.invoke(cli, [], default_map={'name': 'David'})
    assert result.exit_code == 0
    assert 'Your name:' not in result.output
    assert 'Hello David!' in result.output


def test_ac1_interactive_prompt_omitted(runner):
    @click.command()
    @click.option('--user_name', interactive=True)
    def cli(user_name):
        click.echo(f'User: {user_name}')

    result = runner.invoke(cli, input='Alice\n')
    assert result.exit_code == 0
    assert 'User name: ' in result.output
    assert 'User: Alice' in result.output




def test_ac3_interactive_skipped_env_var(runner, monkeypatch):
    monkeypatch.setenv('CLI_USER_NAME', 'Charlie')

    @click.command()
    @click.option('--user_name', interactive=True, envvar='CLI_USER_NAME')
    def cli(user_name):
        click.echo(f'User: {user_name}')

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert 'User name:' not in result.output
    assert 'User: Charlie' in result.output


def test_ac4_interactive_skipped_default_map(runner):
    @click.command()
    @click.option('--user_name', interactive=True)
    def cli(user_name):
        click.echo(f'User: {user_name}')

    result = runner.invoke(cli, [], default_map={'user_name': 'David'})
    assert result.exit_code == 0
    assert 'User name:' not in result.output
    assert 'User: David' in result.output


def test_ac5_interactive_skipped_when_default_present(runner):
    @click.command()
    @click.option('--user_name', interactive=True, default='Eve')
    def cli(user_name):
        click.echo(f'User: {user_name}')

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert 'User name:' not in result.output
    assert 'User: Eve' in result.output


def test_ac6_custom_prompt_message(runner):
    @click.command()
    @click.option('--user_name', interactive=True, prompt_message='Custom prompt')
    def cli(user_name):
        click.echo(f'User: {user_name}')

    result = runner.invoke(cli, input='Frank\n')
    assert result.exit_code == 0
    assert 'Custom prompt: ' in result.output
    assert 'User: Frank' in result.output




def test_interactive_unnamed_option_fallback(runner):
    @click.command()
    @click.option("--", "foo", interactive=True)
    def cli(foo):
        click.echo(foo)

    # When name is empty/none, fallback prompt text should be ''
    result = runner.invoke(cli, input="bar\n")
    assert result.exit_code == 0
    assert "bar" in result.output


def test_ac5_interactive_triggered_when_default_unset(runner):
    @click.command()
    @click.option("--count", interactive=True, type=int)
    def cli(count):
        click.echo(f"Count: {count}")

    result = runner.invoke(cli, input="10\n")
    assert result.exit_code == 0
    assert "Count: 10" in result.output


