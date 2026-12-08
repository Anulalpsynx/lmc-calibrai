# Review hardening (independent assessment, 2026-12-08): an implementation that skipped the
# exact-match step when match_prefix=True scored 1.0, because no generated test had one choice
# that is a prefix of another. Required behaviour 3: prefix matching applies only when the value
# does not match any choice exactly.
import click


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
