#!/usr/bin/env python3
"""Start the Mainuan Store with an app already searched AND its details open - without changing the store.

The store's own main() runs unchanged. This launcher only watches the store's window:
  1. it types the app name in the search box (exactly as if the user had typed it);
  2. when the results arrive it opens the details of the suggested app (Flatpak version when that is
     what was suggested), so the user only has to press "Install".

usage: store_launch.py "App name" [--source flatpak|native] [--id flatpak.id] [--pkg apt-package]
"""
import argparse
import os
import re
import sys

STORE_DIR = '/usr/share/mainuan-store'


def _fallback():
    exe = '/usr/bin/mainuan-store'
    os.execv(exe, [exe])


def _norm(text):
    return re.sub(r'[^a-z0-9]+', '', str(text or '').lower())


def pick_item(items, term, source, fid, pkg):
    """Find the suggested app in the store's results -> popup item (only the wanted variant) or None."""
    want_flat = source == 'flatpak'
    best = None
    for it in items:
        variants = [v for v in (it.get('variants') or []) if isinstance(v, dict)]
        flat = next((v for v in variants if v.get('source') == 'flatpak'
                     and fid and str(v.get('pkg', '')).lower() == fid.lower()), None)
        apt = next((v for v in variants if v.get('source') == 'apt'
                    and pkg and str(v.get('pkg', '')).lower() == pkg.lower()), None)
        same_name = _norm(it.get('name')) == _norm(term)
        if not (flat or apt or same_name):
            continue
        if want_flat:
            variant = flat or next((v for v in variants if v.get('source') == 'flatpak'), None)
        else:
            variant = apt or next((v for v in variants if v.get('source') == 'apt'), None)
        if variant is None:
            if best is None and variants:
                best = (it, variants[0])          # something with the same name: better than nothing
            continue
        best = (it, variant)
        break
    if best is None:
        return None
    item, variant = dict(best[0]), dict(best[1])
    item['variants'] = [variant]                   # the popup selects the first (only) variant
    return item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('term')
    ap.add_argument('--source', default='native')
    ap.add_argument('--id', default='')
    ap.add_argument('--pkg', default='')
    args = ap.parse_args()
    term = args.term.strip()
    try:
        sys.path.insert(0, STORE_DIR)
        import main as store_main                     # the store's own main.py
        from PySide6.QtCore import Q_ARG, QMetaObject, QObject, Qt, QTimer
        from PySide6.QtQml import QQmlApplicationEngine
    except Exception:
        return _fallback()

    def find_field(root):
        want = ''
        try:
            strings = root.property('str')
            if hasattr(strings, 'toVariant'):
                strings = strings.toVariant()
            want = (strings or {}).get('search_ph', '') if isinstance(strings, dict) else ''
        except Exception:
            pass
        fields = []
        for obj in root.findChildren(QObject):
            try:
                if 'TextField' in obj.metaObject().className() and obj.property('placeholderText') is not None:
                    fields.append(obj)
            except Exception:
                continue
        for f in fields:
            if want and f.property('placeholderText') == want:
                return f
        for f in fields:
            if f.property('visible'):
                return f
        return None

    state = {'typed': False, 'opened': False}

    def inject(engine, tries=0):
        roots = engine.rootObjects()
        field = find_field(roots[0]) if roots else None
        if field is None:
            if tries < 60:
                QTimer.singleShot(250, lambda: inject(engine, tries + 1))
            return
        field.setProperty('text', term)               # same effect as typing: the store searches by itself
        state['typed'] = True
        QTimer.singleShot(2500, lambda: open_details(roots[0]))

    def open_details(root, tries=0):
        """Wait for the results, then open the suggested app's details window."""
        if state['opened']:
            return
        try:
            if root.property('page') != 2:           # the user went somewhere else: leave things alone
                return
            items = root.property('searchList') or []
            searching = bool(root.property('searching'))
        except Exception:
            return
        if searching or not items:
            if tries < 180:                           # up to ~90 s (Flatpak searches can be slow)
                QTimer.singleShot(500, lambda: open_details(root, tries + 1))
            return
        item = pick_item(items, term, args.source, args.id, args.pkg)
        state['opened'] = True
        if item is not None:
            QMetaObject.invokeMethod(root, 'openApp', Qt.ConnectionType.DirectConnection, Q_ARG('QVariant', item))

    class SearchEngine(QQmlApplicationEngine):
        def load(self, *a, **kw):
            result = super().load(*a, **kw)
            if term:
                QTimer.singleShot(1200, lambda: inject(self))
            return result

    store_main.QQmlApplicationEngine = SearchEngine
    sys.argv = ['mainuan-store']
    store_main.main()


if __name__ == '__main__':
    main()
