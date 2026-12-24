# forge/__main__.py
import sys
from forge.cli import setup_cli_parser, cli_generate, cli_batch, cli_extract
from forge.core import cli_info


def launch_gui():
    """Import and start the GUI. Kept lazy so the CLI works without tkinter."""
    try:
        from forge.gui import _launch_gui
    except ImportError as e:
        print(f"GUI is unavailable on this system ({e}).\n"
              "Install tkinter (and 'pip install lifeless-forge[gui]' for theming) "
              "or use the CLI subcommands.", file=sys.stderr)
        sys.exit(1)
    _launch_gui()


def main():
    if len(sys.argv) == 1 or "--gui" in sys.argv:
        launch_gui()
        return
    parser = setup_cli_parser()
    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
