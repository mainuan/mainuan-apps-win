"""Main window of Mainuan APPS WIN (same look and layout as Mainuan AppImage Manager)."""
import threading
import traceback
from collections import deque
from datetime import datetime
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

from config.constants import APP_NAME, APP_VERSION, APPS_ROOT  # noqa: E402
from core import categories, installer, mime, options, priv, runner, store, suggest, wine  # noqa: E402
from core.wine import Cancelled  # noqa: E402
from i18n import _  # noqa: E402
from ui.glyphs import GlyphButton  # noqa: E402


def _human_size(n):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return ('%d %s' % (n, unit)) if unit == 'B' else ('%.1f %s' % (n, unit))
        n /= 1024.0


def _pixbuf(path, size):
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True)
    except Exception:
        return None


AUTHOR = 'David Caixinha'
LICENSE_NAME = 'GPL-3.0-or-later'


def _err_text(exc):
    if isinstance(exc, installer.InstallError):
        text = _(exc.key)
        return text + ('\n' + exc.detail if exc.detail else '')
    return '%s: %s' % (type(exc).__name__, exc)


class AppRow(Gtk.ListBoxRow):
    def __init__(self, app, on_run, on_uninstall):
        super().__init__()
        self.app = app
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for side in ('start', 'end', 'top', 'bottom'):
            getattr(box, 'set_margin_' + side)(10)

        image = Gtk.Image()
        pix = _pixbuf(app.icon_master, 48) if app.icon_master.exists() else None
        if pix is not None:
            image.set_from_pixbuf(pix)
        else:
            image.set_from_icon_name('application-x-executable', Gtk.IconSize.DIALOG)
        box.pack_start(image, False, False, 0)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        name = Gtk.Label(label=GLib.markup_escape_text(app.name))
        name.set_use_markup(True)
        name.set_markup('<b>%s</b>' % GLib.markup_escape_text(app.name))
        name.set_halign(Gtk.Align.START)
        name.set_ellipsize(3)
        name.get_style_context().add_class('mn-title')
        vbox.pack_start(name, False, False, 0)

        path = Gtk.Label(label=app.exe_win or str(app.master))
        path.set_halign(Gtk.Align.START)
        path.set_ellipsize(3)
        path.get_style_context().add_class('dim-label')
        path.get_style_context().add_class('mn-sub')
        vbox.pack_start(path, False, False, 0)

        parts = [_(categories.LABELS[categories.main_category(app.categories)])]
        if app.version:
            parts.append('v%s' % app.version)
        parts.append(_human_size(app.size) if app.size else 'WINE')
        try:
            parts.append(_('Installed {date}').format(
                date=datetime.fromisoformat(app.installed_at).strftime('%x')))
        except ValueError:
            pass
        info = Gtk.Label(label='  ·  '.join(parts))
        info.set_halign(Gtk.Align.START)
        info.set_ellipsize(3)
        info.get_style_context().add_class('dim-label')
        info.get_style_context().add_class('mn-sub')
        vbox.pack_start(info, False, False, 0)
        box.pack_start(vbox, True, True, 0)

        btn_run = GlyphButton('play')
        btn_run.set_tooltip_text(_('Run'))
        btn_run.set_valign(Gtk.Align.CENTER)
        btn_run.get_style_context().add_class('mn-icon')
        btn_run.connect('clicked', lambda _w: on_run(self.app))
        box.pack_start(btn_run, False, False, 0)

        btn_del = GlyphButton('trash')
        btn_del.set_tooltip_text(_('Uninstall'))
        btn_del.set_valign(Gtk.Align.CENTER)
        btn_del.get_style_context().add_class('destructive-action')
        btn_del.get_style_context().add_class('mn-icon')
        btn_del.connect('clicked', lambda _w: on_uninstall(self.app))
        box.pack_start(btn_del, False, False, 10)
        self.add(box)


class ProgressView(Gtk.Box):
    """Install / uninstall progress page."""

    def __init__(self, logo, on_cancel, on_close):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.set_halign(Gtk.Align.CENTER)
        self.set_valign(Gtk.Align.CENTER)
        self.set_size_request(460, -1)
        self.set_margin_start(24)
        self.set_margin_end(24)
        self._on_cancel = on_cancel
        self._on_close = on_close

        self.icon = Gtk.Image()
        if logo is not None:
            self.icon.set_from_pixbuf(logo)
        self.pack_start(self.icon, False, False, 0)

        self.title = Gtk.Label(label='')
        self.title.set_line_wrap(True)
        self.title.set_justify(Gtk.Justification.CENTER)
        self.title.get_style_context().add_class('mn-big')
        self.pack_start(self.title, False, False, 0)

        self.status = Gtk.Label(label='')
        self.status.set_line_wrap(True)
        self.status.set_justify(Gtk.Justification.CENTER)
        self.status.set_selectable(True)
        self.status.get_style_context().add_class('mn-status-line')
        self.pack_start(self.status, False, False, 0)

        self.bar = Gtk.ProgressBar()
        self.bar.set_show_text(True)
        self.bar.get_style_context().add_class('mn-install')
        self.pack_start(self.bar, False, False, 4)

        self.eta = Gtk.Label(label='')
        self.eta.set_line_wrap(True)
        self.eta.set_justify(Gtk.Justification.CENTER)
        self.eta.get_style_context().add_class('dim-label')
        self.eta.get_style_context().add_class('mn-sub')
        self.pack_start(self.eta, False, False, 0)
        self.job_getter = lambda: None
        self._t0 = None
        self._timer = None

        self.queue = Gtk.Label(label='')
        self.queue.get_style_context().add_class('dim-label')
        self.queue.get_style_context().add_class('mn-sub')
        self.pack_start(self.queue, False, False, 0)

        self.expander = Gtk.Expander(label=_('Show details'))
        sw = Gtk.ScrolledWindow()
        sw.set_size_request(-1, 150)
        sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        sw.get_style_context().add_class('mn-logbox')
        self.log = Gtk.TextView()
        self.log.set_editable(False)
        self.log.set_cursor_visible(False)
        self.log.set_wrap_mode(Gtk.WrapMode.CHAR)
        self.log.get_style_context().add_class('mn-log')
        sw.add(self.log)
        self.expander.add(sw)
        self.pack_start(self.expander, False, False, 0)

        self.buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.buttons.set_halign(Gtk.Align.CENTER)
        self.btn_cancel = Gtk.Button(label=_('Cancel'))
        self.btn_cancel.connect('clicked', lambda _w: self._on_cancel())
        self.btn_close = Gtk.Button(label=_('Close'))
        self.btn_close.get_style_context().add_class('suggested-action')
        self.btn_close.connect('clicked', lambda _w: self._on_close())
        self.btn_cancel.set_no_show_all(True)
        self.btn_close.set_no_show_all(True)
        self.buttons.pack_start(self.btn_cancel, False, False, 0)
        self.buttons.pack_start(self.btn_close, False, False, 0)
        self.pack_start(self.buttons, False, False, 6)

    def begin(self, title, queued):
        self.title.set_text(title)
        self.title.get_style_context().remove_class('mn-err')
        self.title.get_style_context().remove_class('mn-ok')
        self.status.set_text('')
        self.bar.set_fraction(0.0)
        self.bar.set_text('0%')
        self.bar.show()
        self.log.get_buffer().set_text('')
        self.set_queue(queued)
        self.btn_cancel.show()
        self.btn_close.hide()
        self._t0 = GLib.get_monotonic_time() / 1e6
        self.eta.set_text('')
        if self._timer is None:
            self._timer = GLib.timeout_add_seconds(1, self._tick)

    @staticmethod
    def _fmt(sec):
        sec = int(max(0, sec))
        if sec < 60:
            return _('{n} s').format(n=max(5, (sec + 4) // 5 * 5))
        return _('{n} min').format(n=(sec + 30) // 60)

    def _tick(self):
        if self._t0 is None:
            self._timer = None
            return False
        job = self.job_getter()
        frac = self.bar.get_fraction()
        if job is None or frac >= 1.0:
            self.eta.set_text('')
            return True
        if job.waiting_user:
            self.eta.set_text(_('Waiting for you in the installer window. The time depends on you.'))
            return True
        elapsed = GLib.get_monotonic_time() / 1e6 - self._t0
        total = max(job.expected, elapsed + 10)
        if frac > 0.08:
            w = min(1.0, frac / 0.6)
            total = w * (elapsed / frac) + (1 - w) * total
        remaining = max(5.0, total - elapsed)
        self.eta.set_text(_('Estimated time: {total}  ·  Remaining: ~{left}').format(
            total=self._fmt(total), left=self._fmt(remaining)) + '\n' +
            _('Some programs take a few minutes: the installation is running, please wait.'))
        return True

    def set_queue(self, n):
        self.queue.set_text(_('{n} more waiting in the queue').format(n=n) if n else '')

    def progress(self, frac, text):
        self.bar.set_fraction(frac)
        self.bar.set_text('%d%%' % int(round(frac * 100)))
        self.status.set_text(text)

    def append_log(self, line):
        buf = self.log.get_buffer()
        buf.insert(buf.get_end_iter(), line + '\n')
        if buf.get_line_count() > 600:
            buf.delete(buf.get_start_iter(), buf.get_iter_at_line(100))
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.log.scroll_mark_onscreen(mark)
        buf.delete_mark(mark)

    def finish(self, ok, title, message):
        self._t0 = None
        self.eta.set_text('')
        self.title.set_text(title)
        ctx = self.title.get_style_context()
        ctx.add_class('mn-ok' if ok else 'mn-err')
        self.status.set_text(message)
        if ok:
            self.bar.set_fraction(1.0)
            self.bar.set_text('100%')
        self.btn_cancel.hide()
        self.btn_close.show()
        if not ok:
            self.expander.set_expanded(True)


class MainWindow(Gtk.ApplicationWindow):
    def __init__(self, app, assets_dir):
        super().__init__(application=app, title=APP_NAME)
        self.assets_dir = Path(assets_dir)
        self.set_default_size(780, 580)
        self.set_size_request(560, 420)
        self.set_position(Gtk.WindowPosition.CENTER)

        self._queue = deque()
        self._opts = {}                     # per-file command-line options (--type, --title, …)
        self._job = None
        self._busy = False
        self._result_visible = False
        self._reload_id = None

        self._setup_headerbar()
        self._setup_ui()
        self.connect('delete-event', self._on_delete)
        self.connect('key-press-event', self._on_key_press)
        GLib.idle_add(self.load_apps)
        self._setup_monitor()
        threading.Thread(target=self._self_heal, daemon=True).start()

    def _self_heal(self):
        """Fix a half-installed wine32 left by an older failed install (it breaks apt/dpkg)."""
        try:
            if wine.wine32_broken():
                priv.run_helper(['repair'])
        except Exception:
            pass

    # ── assets ───────────────────────────────────────────────────────────────
    def _logo(self, size):
        for name in ('org.mainuan.appswin-128.png', 'org.mainuan.appswin.png'):
            p = self.assets_dir / 'icons' / name
            if p.exists():
                pix = _pixbuf(p, size)
                if pix is not None:
                    return pix
        return None

    # ── header bar (window buttons on the right) ─────────────────────────────
    def _setup_headerbar(self):
        self.header = Gtk.HeaderBar()
        self.header.set_show_close_button(False)
        self.header.set_decoration_layout(':minimize,maximize,close')
        self.set_title(APP_NAME)

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        logo = self._logo(28)
        if logo is not None:
            title_box.pack_start(Gtk.Image.new_from_pixbuf(logo), False, False, 0)
        lbl = Gtk.Label(label=APP_NAME)
        lbl.get_style_context().add_class('mn-hdr-title')
        title_box.pack_start(lbl, False, False, 0)
        self.header.set_custom_title(title_box)
        self.set_titlebar(self.header)

        self.btn_add = GlyphButton('plus')
        self.btn_add.set_tooltip_text(_('Add Windows app'))
        self.btn_add.connect('clicked', self._on_add_clicked)
        self.header.pack_start(self.btn_add)
        self.btn_about = GlyphButton('info')
        self.btn_about.set_tooltip_text(_('About'))
        self.btn_about.connect('clicked', lambda _w: self.show_about())
        self.header.pack_start(self.btn_about)

        self._wbtns = {}
        for glyph, handler in (('close', lambda *_a: self.close()),
                               ('maximize', self._toggle_maximize),
                               ('minimize', lambda *_a: self.iconify())):
            btn = GlyphButton(glyph, 16)
            ctx = btn.get_style_context()
            ctx.add_class('mn-wbtn')
            if glyph == 'close':
                ctx.add_class('mn-close')
            btn.set_can_focus(False)
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect('clicked', handler)
            self.header.pack_end(btn)
            self._wbtns[glyph] = btn
        self.connect('window-state-event', self._on_window_state)

    def _toggle_maximize(self, *_a):
        if self.is_maximized():
            self.unmaximize()
        else:
            self.maximize()

    def _on_window_state(self, _w, event):
        self._wbtns['maximize'].set_maximized(bool(event.new_window_state & Gdk.WindowState.MAXIMIZED))
        return False

    # ── body ─────────────────────────────────────────────────────────────────
    def _setup_ui(self):
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(vbox)

        self.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new('text/uri-list', 0, 0)], Gdk.DragAction.COPY)
        self.connect('drag-data-received', self._on_drag_data)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        vbox.pack_start(self.stack, True, True, 0)

        empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        empty.set_valign(Gtk.Align.CENTER)
        empty.set_halign(Gtk.Align.CENTER)
        logo = self._logo(112)
        if logo is not None:
            empty.pack_start(Gtk.Image.new_from_pixbuf(logo), False, False, 0)
        label = Gtk.Label(label=_("No Windows apps installed.\nClick '+' or drop an .exe / .msi file here."))
        label.set_justify(Gtk.Justification.CENTER)
        label.get_style_context().add_class('mn-empty')
        empty.pack_start(label, False, False, 0)
        self.stack.add_named(empty, 'empty')

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.listbox = Gtk.ListBox()
        self.listbox.get_style_context().add_class('mn-cards')
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        scrolled.add(self.listbox)
        self.stack.add_named(scrolled, 'list')

        self.progress_view = ProgressView(self._logo(96), self._on_cancel_clicked, self._on_progress_close)
        self.progress_view.job_getter = lambda: self._job
        self.stack.add_named(self.progress_view, 'progress')

        self._create_status_bar(vbox)

    def _create_status_bar(self, vbox):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for side, v in (('start', 15), ('end', 15), ('top', 8), ('bottom', 8)):
            getattr(box, 'set_margin_' + side)(v)
        ver = wine.wine_version()
        left = Gtk.Label(label='%s  ·  %s' % (('WINE %s' % ver) if ver else 'WINE', str(APPS_ROOT)))
        left.set_halign(Gtk.Align.START)
        left.set_ellipsize(3)
        left.set_tooltip_text(_('Protected folder'))
        left.get_style_context().add_class('dim-label')
        box.pack_start(left, True, True, 0)
        right = Gtk.Label(label='v%s' % APP_VERSION)
        right.set_halign(Gtk.Align.END)
        right.get_style_context().add_class('dim-label')
        box.pack_end(right, False, False, 0)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        bar.get_style_context().add_class('mn-status')
        bar.pack_start(box, True, True, 0)
        vbox.pack_end(bar, False, False, 0)

    # ── list ─────────────────────────────────────────────────────────────────
    def load_apps(self):
        for child in self.listbox.get_children():
            self.listbox.remove(child)
        apps = store.list_apps()
        for a in apps:
            self.listbox.add(AppRow(a, self._run_app, self._confirm_uninstall))
        self.listbox.show_all()
        self.stack.show_all()
        if self._busy or self._result_visible:
            self.stack.set_visible_child_name('progress')
        else:
            self.stack.set_visible_child_name('list' if apps else 'empty')
        return False

    def _setup_monitor(self):
        self._monitors = []
        if APPS_ROOT.is_dir():
            mon = Gio.File.new_for_path(str(APPS_ROOT)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
            mon.connect('changed', self._on_dir_changed)
            self._monitors.append(mon)

    def _on_dir_changed(self, *_a):
        if self._reload_id is not None:
            GLib.source_remove(self._reload_id)
        self._reload_id = GLib.timeout_add(700, self._deferred_reload)

    def _deferred_reload(self):
        self._reload_id = None
        if not self._busy:
            self.load_apps()
        return GLib.SOURCE_REMOVE

    # ── add / drag & drop ────────────────────────────────────────────────────
    def _on_add_clicked(self, _w):
        dialog = Gtk.FileChooserDialog(title=_('Select a Windows installer'), transient_for=self,
                                       action=Gtk.FileChooserAction.OPEN)
        dialog.add_button(_('Cancel'), Gtk.ResponseType.CANCEL)
        ok = dialog.add_button(_('Add Windows app'), Gtk.ResponseType.OK)
        ok.get_style_context().add_class('suggested-action')
        f1 = Gtk.FileFilter()
        f1.set_name(_('Windows installers (EXE, MSI)'))
        for pat in ('*.exe', '*.EXE', '*.msi', '*.MSI', '*.Exe', '*.Msi'):
            f1.add_pattern(pat)
        f2 = Gtk.FileFilter()
        f2.set_name(_('All files'))
        f2.add_pattern('*')
        dialog.add_filter(f1)
        dialog.add_filter(f2)
        if dialog.run() == Gtk.ResponseType.OK:
            path = dialog.get_filename()
            dialog.destroy()
            if path:
                self.queue_install(Path(path))
        else:
            dialog.destroy()

    def _on_drag_data(self, _w, _ctx, _x, _y, data, _info, _time):
        for uri in data.get_uris():
            p = Gio.File.new_for_uri(uri).get_path()
            if p:
                self.queue_install(Path(p))

    # ── install queue ────────────────────────────────────────────────────────
    def queue_install(self, path, skip_guide=False, opts=None):
        path = Path(path)
        if opts:
            self._opts[str(path)] = opts
        if path.suffix.lower() not in ('.exe', '.msi') or not path.is_file():
            self._show_error(_('Error'), _('Only .exe and .msi files are supported.'))
            return
        self.present()
        if skip_guide:
            self._enqueue(path)
            return
        eq = (opts or {}).get('equivalent')
        if eq and eq.lower() == 'none':
            self._enqueue(path)
            return
        self._set_wait_cursor(True)
        shown = (opts or {}).get('title') or path.stem

        def work():
            try:
                info = (suggest.forced(eq, shown) if eq else None) or suggest.analyze(path)
            except Exception:
                info = None
            self._ui(self._guide_result, path, info)
        threading.Thread(target=work, daemon=True).start()

    def _enqueue(self, path):
        try:
            from core import deps, pe
            kind = deps.bootstrap_kind(pe.parse(path))
        except Exception:
            kind = None
        if kind:
            dlg = Gtk.MessageDialog(transient_for=self, flags=0, message_type=Gtk.MessageType.WARNING,
                                    buttons=Gtk.ButtonsType.NONE, text=Path(path).name)
            dlg.format_secondary_text(_('This program is known to work poorly under WINE '
                                        '(its window may stay black or empty). Install anyway?'))
            dlg.add_button(_('Cancel'), Gtk.ResponseType.CANCEL)
            dlg.add_button(_('Install'), Gtk.ResponseType.OK)
            resp = dlg.run()
            dlg.destroy()
            if resp != Gtk.ResponseType.OK:
                return
        self._queue.append(('install', path))
        self._pump()

    def _set_wait_cursor(self, on):
        win = self.get_window()
        if win is not None:
            win.set_cursor(Gdk.Cursor.new_from_name(Gdk.Display.get_default(), 'wait') if on else None)

    def _guide_result(self, path, info):
        """Smart install guide: only asks when the store has a Linux app for this program."""
        self._set_wait_cursor(False)
        if not info:
            self._enqueue(path)
            return
        item = info['items'][0]
        choice = self._ask_native(info['windows'], item)
        if choice == 'continue':
            self._enqueue(path)
        elif choice == 'store':
            if not suggest.open_in_store(item):
                self._show_error(_('Error'), _('Could not open the system store.'))

    def _ask_native(self, windows_name, item):
        dlg = Gtk.Dialog(transient_for=self, modal=True)
        dlg.set_title(APP_NAME)
        dlg.set_resizable(False)
        box = dlg.get_content_area()
        box.set_spacing(12)
        for side in ('start', 'end', 'top', 'bottom'):
            getattr(box, 'set_margin_' + side)(20)
        logo = self._logo(72)
        if logo is not None:
            img = Gtk.Image.new_from_pixbuf(logo)
            box.pack_start(img, False, False, 0)
        native = item.kind == 'native'
        title = Gtk.Label(label=_('A native Linux version is available') if native
                          else _('A good free Linux alternative is available'))
        title.get_style_context().add_class('mn-big')
        title.set_line_wrap(True)
        title.set_justify(Gtk.Justification.CENTER)
        box.pack_start(title, False, False, 0)
        key = ('{windows} has a native Linux version: {name}.\nIt is usually faster and more stable than running the Windows version with WINE.'
               if native else
               '{windows} can be replaced by {name}, a good free app for Linux.\nIt is usually faster and more stable than running the Windows version with WINE.')
        body = Gtk.Label(label=_(key).format(windows=windows_name, name=item.name))
        body.set_line_wrap(True)
        body.set_max_width_chars(52)
        body.set_justify(Gtk.Justification.CENTER)
        body.get_style_context().add_class('mn-status-line')
        box.pack_start(body, False, False, 0)
        btn_continue = dlg.add_button(_('Continue installing the Windows app'), 1)
        btn_store = dlg.add_button(_('Get {name} in the store').format(name=item.name), 2)
        btn_store.get_style_context().add_class('suggested-action')
        dlg.set_default_response(2)
        dlg.show_all()
        resp = dlg.run()
        dlg.destroy()
        return {1: 'continue', 2: 'store'}.get(resp)

    def _pump(self):
        if self._busy:
            self.progress_view.set_queue(len(self._queue))
            return
        if not self._queue:
            return
        kind, payload = self._queue.popleft()
        self._busy = True
        self._result_visible = False
        self.btn_add.set_sensitive(True)
        self.stack.set_visible_child_name('progress')
        if kind == 'install':
            self._start_install(payload)
        else:
            self._start_uninstall(payload)

    def _ui(self, fn, *args):
        GLib.idle_add(lambda: (fn(*args), False)[1])

    def _start_install(self, path):
        cb = (lambda f, t: self._ui(self.progress_view.progress, f, t),
              lambda l: self._ui(self.progress_view.append_log, l))
        job = installer.InstallJob(path, *cb, plan=options.to_plan(self._opts.pop(str(path), None)))
        self._job = job
        self.progress_view.begin(_('Installing {name}').format(name=job.title), len(self._queue))
        self.progress_view.progress(0.0, _('Analyzing the installer…'))

        def work():
            try:
                app = job.run()
                self._ui(self._install_done, True, app, '')
            except Cancelled:
                self._ui(self._install_done, False, None, _('Installation cancelled.'))
            except Exception as exc:                       # keep the UI alive on unexpected errors
                if not isinstance(exc, installer.InstallError):
                    job._log(traceback.format_exc())
                self._ui(self._install_done, False, None, _err_text(exc))
        threading.Thread(target=work, daemon=True).start()

    def _install_done(self, ok, app, error):
        self._job = None
        if ok:
            self.progress_view.finish(True, _('Installation complete'),
                                      _('{name} was installed and added to the system menu.').format(name=app.name))
        else:
            self.progress_view.finish(False, _('Installation failed'), error)
        self._finish_step(ok)

    # ── uninstall ────────────────────────────────────────────────────────────
    def _confirm_uninstall(self, app):
        dlg = Gtk.MessageDialog(transient_for=self, flags=0, message_type=Gtk.MessageType.QUESTION,
                                buttons=Gtk.ButtonsType.NONE,
                                text=_('Uninstall {name}?').format(name=app.name))
        dlg.format_secondary_text(_('The app and all of its data will be removed. This cannot be undone.'))
        dlg.add_button(_('Cancel'), Gtk.ResponseType.CANCEL)
        btn = dlg.add_button(_('Uninstall'), Gtk.ResponseType.OK)
        btn.get_style_context().add_class('destructive-action')
        resp = dlg.run()
        dlg.destroy()
        if resp == Gtk.ResponseType.OK:
            self._queue.append(('uninstall', app))
            self._pump()

    def _start_uninstall(self, app):
        self.progress_view.begin(_('Uninstalling {name}').format(name=app.name), len(self._queue))
        self.progress_view.btn_cancel.hide()

        def work():
            try:
                installer.uninstall(app, lambda f, t: self._ui(self.progress_view.progress, f, t),
                                    on_log=lambda l: self._ui(self.progress_view.append_log, l))
                self._ui(self._uninstall_done, True, '')
            except Exception as exc:
                self._ui(self.progress_view.append_log, traceback.format_exc())
                self._ui(self._uninstall_done, False, _err_text(exc))
        threading.Thread(target=work, daemon=True).start()

    def _uninstall_done(self, ok, error):
        if ok:
            self._finish_step(True, silent=True)
        else:
            self.progress_view.finish(False, _('Error'), error)
            self._finish_step(False)

    # ── common ───────────────────────────────────────────────────────────────
    def _finish_step(self, ok, silent=False):
        self._busy = False
        store.sync_user_entries()
        if silent:
            self._result_visible = False
            self.load_apps()
            self._pump()
            if not self._busy:
                self.stack.set_visible_child_name('list' if self.listbox.get_children() else 'empty')
            return
        if self._queue and ok:
            # keep going with the next item after a short pause so the result is visible
            GLib.timeout_add(1500, lambda: (self._pump(), False)[1])
        else:
            self.progress_view.set_queue(len(self._queue))
        self._result_visible = True
        self.load_apps()

    def _on_progress_close(self):
        if self._busy:
            return
        self._result_visible = False
        self.load_apps()
        self._pump()

    def _on_cancel_clicked(self):
        if self._job is not None:
            self._job.cancel()

    def _run_app(self, app):
        from ui.run_dialog import launch_with_feedback
        launch_with_feedback(self, app)

    def _show_error(self, title, message):
        dlg = Gtk.MessageDialog(transient_for=self, flags=0, message_type=Gtk.MessageType.ERROR,
                                buttons=Gtk.ButtonsType.NONE, text=title)
        dlg.format_secondary_text(message)
        dlg.add_button(_('OK'), Gtk.ResponseType.OK)
        dlg.run()
        dlg.destroy()

    def _on_key_press(self, _w, event):
        if event.keyval == Gdk.KEY_Escape and not self._busy and self._result_visible:
            self._on_progress_close()
            return True
        return False

    def _on_delete(self, _w, _ev):
        if self._busy and self._job is not None:
            dlg = Gtk.MessageDialog(transient_for=self, flags=0, message_type=Gtk.MessageType.QUESTION,
                                    buttons=Gtk.ButtonsType.NONE,
                                    text=_('An installation is in progress. Quit and cancel it?'))
            dlg.add_button(_('Cancel'), Gtk.ResponseType.CANCEL)
            b = dlg.add_button(_('Quit'), Gtk.ResponseType.OK)
            b.get_style_context().add_class('destructive-action')
            resp = dlg.run()
            dlg.destroy()
            if resp != Gtk.ResponseType.OK:
                return True
            self._job.cancel()
        return False

    def show_about(self):
        dlg = Gtk.Dialog(transient_for=self, modal=True)
        dlg.set_title(_('About'))
        dlg.set_resizable(False)
        box = dlg.get_content_area()
        box.set_spacing(8)
        for side, v in (('start', 36), ('end', 36), ('top', 24), ('bottom', 12)):
            getattr(box, 'set_margin_' + side)(v)
        logo = self._logo(112)
        if logo is not None:
            box.pack_start(Gtk.Image.new_from_pixbuf(logo), False, False, 0)
        name = Gtk.Label(label=APP_NAME)
        name.get_style_context().add_class('mn-big')
        box.pack_start(name, False, False, 4)
        desc = Gtk.Label(label=_('Install and manage Windows apps (EXE / MSI) on Linux using WINE.'))
        desc.set_line_wrap(True)
        desc.set_max_width_chars(44)
        desc.set_justify(Gtk.Justification.CENTER)
        desc.get_style_context().add_class('mn-status-line')
        box.pack_start(desc, False, False, 6)
        grid = Gtk.Grid(column_spacing=14, row_spacing=6)
        grid.set_halign(Gtk.Align.CENTER)
        rows = ((_('Created by'), AUTHOR), (_('Version'), APP_VERSION), (_('License'), LICENSE_NAME))
        for i, (k, v) in enumerate(rows):
            kl = Gtk.Label(label=k)
            kl.set_halign(Gtk.Align.END)
            kl.get_style_context().add_class('dim-label')
            vl = Gtk.Label(label=v)
            vl.set_halign(Gtk.Align.START)
            vl.set_selectable(True)
            grid.attach(kl, 0, i, 1, 1)
            grid.attach(vl, 1, i, 1, 1)
        box.pack_start(grid, False, False, 6)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.set_halign(Gtk.Align.CENTER)
        lbl = Gtk.Label(label=_('Open .exe / .msi files with this app (double click)'))
        sw = Gtk.Switch()
        sw.set_valign(Gtk.Align.CENTER)
        try:
            sw.set_active(mime.is_default())
        except Exception:
            pass

        def on_switch(_w, state):
            try:
                mime.set_default(state)
            except Exception:
                pass
            return False
        sw.connect('state-set', on_switch)
        row.pack_start(lbl, False, False, 0)
        row.pack_start(sw, False, False, 0)
        box.pack_start(row, False, False, 6)
        import shutil
        from core import games
        if shutil.which('mangohud'):
            row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row2.set_halign(Gtk.Align.CENTER)
            row2.pack_start(Gtk.Label(label=_('Show the FPS counter in games (MangoHud)')), False, False, 0)
            sw2 = Gtk.Switch()
            sw2.set_valign(Gtk.Align.CENTER)
            sw2.set_active(bool(games.get_setting('mangohud')))
            sw2.connect('state-set', lambda _w, st: (games.set_setting('mangohud', st), False)[1])
            row2.pack_start(sw2, False, False, 0)
            box.pack_start(row2, False, False, 6)
        btn = dlg.add_button(_('Close'), Gtk.ResponseType.CLOSE)
        btn.get_style_context().add_class('suggested-action')
        dlg.show_all()
        dlg.run()
        dlg.destroy()
