import click
import pytest


def test_choice_match_prefix_param_and_info():
    from click import Choice
    choice = Choice(["apple", "banana"], match_prefix=True)
    assert choice.match_prefix is True
    info = choice.to_info_dict()
    assert info["match_prefix"] is True


def test_choice_prefix_disabled_exact_only(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["apple", "apricot"], match_prefix=False))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "ap"])
    assert result.exit_code == 2
    assert "is not one of" in result.output


def test_choice_unique_prefix_match(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["apple", "banana"], match_prefix=True))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "app"])
    assert result.exit_code == 0
    assert result.output.strip() == "apple"


def test_choice_exact_match_with_prefix_enabled(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["apple", "apricot"], match_prefix=True))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "apple"])
    assert result.exit_code == 0
    assert result.output.strip() == "apple"


def test_choice_ambiguous_prefix_match(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["apple", "apricot", "banana"], match_prefix=True))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "ap"])
    assert result.exit_code == 2
    assert "Error: Invalid value for '--fruit': 'ap' is ambiguous (apple, apricot)." in result.output


def test_choice_no_match_prefix(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["apple", "banana"], match_prefix=True))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "orange"])
    assert result.exit_code == 2
    assert "is not one of" in result.output


def test_choice_prefix_case_insensitive(runner):
    @click.command()
    @click.option("--fruit", type=click.Choice(["Apple", "Banana"], case_sensitive=False, match_prefix=True))
    def cli(fruit):
        click.echo(fruit)

    result = runner.invoke(cli, ["--fruit", "app"])
    assert result.exit_code == 0
    assert result.output.strip() == "Apple"
