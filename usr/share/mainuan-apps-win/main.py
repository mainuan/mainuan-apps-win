#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mainuan APPS WIN - install and manage Windows apps (EXE / MSI) on Linux through WINE."""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.constants import APP_ID, APP_NAME, APP_VERSION  # noqa: E402


def _run_app(name):
    """Fast path: start an installed app without opening the manager."""
    from core import runner, store
    app = store.get_app(name)
    if app is None:
        print('Unknown app: %s' % name, file=sys.stderr)
        return 1
    if runner.runtime_ready(app):
        try:
            runner.launch(app)
            return 0
        except runner.LaunchError as exc:
            print(exc, file=sys.stderr)
            return 1
    from ui import run_dialog
    return run_dialog.run_standalone(app)


def _cli_install(paths):
    """Headless install (used for testing and scripting)."""
    from core import installer

    def progress(frac, text):
        print('[%3d%%] %s' % (int(frac * 100), text), flush=True)
    from core import options
    try:
        opts, paths = options.parse_argv(paths)
    except ValueError as exc:
        print('mainuan-apps-win: %s' % exc, file=sys.stderr)
        return 2
    for p in paths:
        job = installer.InstallJob(p, progress, plan=options.to_plan(opts), on_log=lambda l: print('   | ' + l, flush=True) if os.environ.get('MAINUAN_VERBOSE') else None)
        app = job.run()
        print('INSTALLED:', app.name, '->', app.dirname, '|', app.exe_win, '|', app.categories)
    return 0


def main(argv):
    args = argv[1:]
    if args[:1] == ['--version']:
        print('%s %s' % (APP_NAME, APP_VERSION))
        return 0
    if args[:1] == ['--run'] and len(args) >= 2:
        return _run_app(args[1])
    if args[:1] == ['--reap'] and len(args) >= 2:
        from core import reaper
        # one watcher per prefix: skip if another one is already running
        import fcntl, hashlib, tempfile
        lock = os.path.join(tempfile.gettempdir(), 'mainuan-reap-%d-%s.lock' % (
            os.getuid(), hashlib.md5(args[1].encode()).hexdigest()[:10]))
        fh = open(lock, 'w')
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0
        reaper.watch(args[1])
        return 0
    if args[:1] == ['--cli-install']:
        return _cli_install(args[1:])

    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gdk, Gio, GLib, Gtk

    GLib.set_prgname(APP_ID)
    GLib.set_application_name(APP_NAME)
    Gtk.Window.set_default_icon_name(APP_ID)
    if hasattr(Gdk, 'set_program_class'):
        Gdk.set_program_class(APP_ID)

    from core import store
    from i18n import _  # noqa: F401  (language detection happens on import)
    from ui import theme as mn_theme
    from ui.main_window import MainWindow

    class Application(Gtk.Application):
        def __init__(self):
            super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
            self.window = None
            self.add_main_option('version', 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE, 'version', None)
            for name, desc, arg in (('type', 'installer kind (inno, nsis, wix, msi, installshield, squirrel, portable) '
                                             'or profile (app, game)', 'KIND'),
                                    ('equivalent', 'Linux app to suggest (Flatpak id or name; "none" = no suggestion)',
                                     'APP'),
                                    ('winetricks', 'extra winetricks verbs, comma separated', 'VERBS'),
                                    ('title', 'name shown for the installed app', 'TITLE')):
                self.add_main_option(name, 0, GLib.OptionFlags.NONE, GLib.OptionArg.STRING, desc, arg)

        def do_startup(self):
            Gtk.Application.do_startup(self)
            mn_theme.start()                       # follows the system light/dark theme
            about = Gio.SimpleAction.new('about', None)
            about.connect('activate', lambda *_a: self.window.show_about() if self.window else None)
            self.add_action(about)

        def _ensure_window(self):
            if self.window is None:
                self.window = MainWindow(self, PROJECT_ROOT / 'assets')
                self.window.show_all()
                self._register_mime_defaults()
            return self.window

        def do_activate(self):
            self._ensure_window().present()

        def do_command_line(self, cmdline):
            files = []
            for arg in cmdline.get_arguments()[1:]:
                if arg.startswith('-'):
                    continue
                path = cmdline.create_file_for_arg(arg).get_path()
                if path:
                    files.append(Path(path))
            try:
                given = cmdline.get_options_dict().end().unpack()
                from core import options
                opts = options.build(given.get('type'), given.get('equivalent'), given.get('winetricks'),
                                     given.get('title'))
            except ValueError as exc:
                cmdline.printerr_literal('mainuan-apps-win: %s\n' % exc)
                return 2
            win = self._ensure_window()
            win.present()
            for f in files:
                win.queue_install(f, opts=opts or None)
            return 0

        def _register_mime_defaults(self):
            """Keep this app as the default for EXE/MSI files, unless the user switched that off in About."""
            from core import mime
            try:
                if not mime.OPTOUT.exists() and not mime.is_default():
                    mime.set_default(True)
            except Exception:
                pass

    store.sync_user_entries()
    app = Application()
    return app.run(sys.argv)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
