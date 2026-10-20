import sys


def main():
    from .control import COMMANDS
    if len(sys.argv) == 2 and sys.argv[1] in ["--" + cmd for cmd in COMMANDS]:
        from .control import main as control_main
        return control_main(sys.argv[1][2:])
    from .app import main as app_main
    return app_main()
