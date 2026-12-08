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


# Review hardening (independent assessment, 2026-12-08): an implementation that skipped the
# exact-match step when match_prefix=True scored 1.0, because no generated test had one choice
# that is a prefix of another. Required behaviour 3: prefix matching applies only when the value
# does not match any choice exactly.


def test_choice_exact_match_wins_over_longer_prefix_match(runner):
    @click.command()
    @click.option("--color", type=click.Choice(["redder", "red", "blue"], match_prefix=True))
    def cli(color):
        click.echo(color)

    result = runner.invoke(cli, ["--color", "red"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "red"

    result = runner.invoke(cli, ["--color", "redd"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "redder"


def test_backcompat_choice_exact_match(runner):
    @click.command()
    @click.option("--color", type=click.Choice(["red", "green", "blue"]))
    def cli(color):
        click.echo(color)

    result = runner.invoke(cli, ["--color", "green"])
    assert result.exit_code == 0
    assert result.output.strip() == "green"


def test_backcompat_choice_prefix_fails(runner):
    @click.command()
    @click.option("--color", type=click.Choice(["red", "green", "blue"]))
    def cli(color):
        click.echo(color)

    result = runner.invoke(cli, ["--color", "gr"])
    assert result.exit_code == 2
    assert "Error: Invalid value for '--color': 'gr' is not one of 'red', 'green', 'blue'." in result.output


def test_backcompat_choice_case_sensitive_default(runner):
    @click.command()
    @click.option("--color", type=click.Choice(["red", "green", "blue"]))
    def cli(color):
        click.echo(color)

    result = runner.invoke(cli, ["--color", "GREEN"])
    assert result.exit_code == 2
    assert "Error: Invalid value for '--color': 'GREEN' is not one of 'red', 'green', 'blue'." in result.output


def test_backcompat_choice_case_insensitive_exact(runner):
    @click.command()
    @click.option("--color", type=click.Choice(["red", "Green", "blue"], case_sensitive=False))
    def cli(color):
        click.echo(color)

    result = runner.invoke(cli, ["--color", "green"])
    assert result.exit_code == 0
    assert result.output.strip() == "Green"


def test_backcompat_choice_convert_direct():
    choice = click.Choice(["apple", "banana"])
    assert choice.convert("apple", None, None) == "apple"
    with pytest.raises(click.BadParameter) as exc_info:
        choice.convert("app", None, None)
    assert "'app' is not one of 'apple', 'banana'." in str(exc_info.value)
