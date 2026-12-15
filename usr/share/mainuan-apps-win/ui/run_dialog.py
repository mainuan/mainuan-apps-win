"""Launching an installed app: shows a small progress window on the first run (working copy)."""
import threading

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from core import runner  # noqa: E402
from i18n import _  # noqa: E402
from ui import theme as mn_theme  # noqa: E402


def _error(parent, app, detail=''):
    dlg = Gtk.MessageDialog(transient_for=parent, flags=0, message_type=Gtk.MessageType.ERROR,
                            buttons=Gtk.ButtonsType.NONE, text=_('Could not start {name}.').format(name=app.name))
    if detail:
        dlg.format_secondary_text(detail)
    dlg.add_button(_('OK'), Gtk.ResponseType.OK)
    dlg.run()
    dlg.destroy()


def _prepare_window(parent, app):
    win = Gtk.Window(title=app.name)
    if parent is not None:
        win.set_transient_for(parent)
        win.set_modal(True)
    win.set_default_size(420, 150)
    win.set_resizable(False)
    win.set_position(Gtk.WindowPosition.CENTER)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for side in ('start', 'end', 'top', 'bottom'):
        getattr(box, 'set_margin_' + side)(24)
    spinner = Gtk.Spinner()
    spinner.set_size_request(32, 32)
    spinner.start()
    box.pack_start(spinner, False, False, 0)
    lbl = Gtk.Label(label=_('Preparing {name} for first use…').format(name=app.name))
    lbl.set_line_wrap(True)
    lbl.set_justify(Gtk.Justification.CENTER)
    box.pack_start(lbl, False, False, 0)
    win.add(box)
    return win


def launch_with_feedback(parent, app, on_done=None):
    """Start `app`; when its working copy does not exist yet, create it with a progress window."""
    if runner.runtime_ready(app):
        try:
            runner.launch(app)
        except runner.LaunchError as exc:
            _error(parent, app, str(exc))
        if on_done:
            on_done(True)
        return
    win = _prepare_window(parent, app)
    win.show_all()

    def work():
        err = None
        try:
            runner.ensure_runtime(app)
            runner.launch(app)
        except Exception as exc:
            err = str(exc) or type(exc).__name__

        def finish():
            win.destroy()
            if err:
                _error(parent, app, err)
            if on_done:
                on_done(err is None)
            return False
        GLib.idle_add(finish)
    threading.Thread(target=work, daemon=True).start()


def run_standalone(app):
    """`mainuan-apps-win --run NAME` when the working copy has to be prepared first."""
    gapp = Gtk.Application(application_id='org.mainuan.appswin.run', flags=Gio.ApplicationFlags.NON_UNIQUE)

    def activate(a):
        mn_theme.start()
        holder = Gtk.Window()          # invisible anchor so the application stays alive
        a.add_window(holder)

        def done(_ok):
            a.quit()
        launch_with_feedback(None, app, done)
    gapp.connect('activate', activate)
    return gapp.run([])
