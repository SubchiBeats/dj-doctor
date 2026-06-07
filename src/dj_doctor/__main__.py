"""Entry point so `python -m dj_doctor` works the same as the `dj-doctor` command."""

from dj_doctor.cli import cli

if __name__ == "__main__":
    cli()
