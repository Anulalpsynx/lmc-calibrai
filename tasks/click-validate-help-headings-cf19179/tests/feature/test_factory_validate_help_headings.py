import click
import pytest


def test_write_heading_empty_or_whitespace():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading("")
    assert str(exc_info.value) == "Help section heading cannot be empty or whitespace-only."

    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading("   ")
    assert str(exc_info.value) == "Help section heading cannot be empty or whitespace-only."


def test_write_heading_newlines():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading("Line1\nLine2")
    assert str(exc_info.value) == "Help section heading cannot contain newline characters."

    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading("Line1\rLine2")
    assert str(exc_info.value) == "Help section heading cannot contain newline characters."


def test_write_heading_leading_trailing_whitespace():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading(" Options")
    assert str(exc_info.value) == "Help section heading cannot have leading or trailing whitespace."

    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading("Options ")
    assert str(exc_info.value) == "Help section heading cannot have leading or trailing whitespace."

    with pytest.raises(ValueError) as exc_info:
        formatter.write_heading(" Options ")
    assert str(exc_info.value) == "Help section heading cannot have leading or trailing whitespace."


def test_section_empty_or_whitespace():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        with formatter.section(""):
            pass
    assert str(exc_info.value) == "Help section heading cannot be empty or whitespace-only."

    with pytest.raises(ValueError) as exc_info:
        with formatter.section("\t"):
            pass
    assert str(exc_info.value) == "Help section heading cannot be empty or whitespace-only."


def test_section_newline():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        with formatter.section("Options\n"):
            pass
    assert str(exc_info.value) == "Help section heading cannot contain newline characters."


def test_section_leading_trailing_whitespace():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    
    with pytest.raises(ValueError) as exc_info:
        with formatter.section(" Options"):
            pass
    assert str(exc_info.value) == "Help section heading cannot have leading or trailing whitespace."


def test_valid_headings_and_sections():
    from click.formatting import HelpFormatter
    formatter = HelpFormatter()
    formatter.write_heading("Options")
    assert "Options" in formatter.getvalue()

    with formatter.section("Commands"):
        formatter.write_text("test")
    assert "Commands" in formatter.getvalue()






def test_backcompat_command_help_formatting(runner):
    @click.command()
    @click.option("--name", help="The user name.")
    def cli(name):
        pass

    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Options:\n" in result.output
    assert "--name" in result.output


