"""The address of a page plugin's files with their version in it: /ext/<name>~<tag>/<file>.

On a page with an open EventSource Safari runs a module named by <link rel="modulepreload"> (ext.js, loadExtensions) from
its cache after a reload and does not ask the hub for it, so a plugin updated in place (a new commit, a local edit) kept
running its old code there. The tag is taken from the files of the plugin folder
(their names, sizes and change times): any change gives a new address, the browser fetches it anew, and the plugin's own
relative imports (./x.js) resolve under the same tag. It is part of the folder's name, not a folder of its own: the
address stays as deep as before, and "../../static/…" imported by a plugin still leads to the page's files. The server
takes the tag off (strip) and serves the file as before;
the plain /ext/<name>/<file> keeps working for clients that build it themselves."""

import hashlib
import os
import re
import time

SKIP = {"__pycache__", "node_modules"}    # and what starts with a dot
MAX_FILES = 3000    # a folder with more files is tagged by the first ones: enough for the code a page loads
TTL = 2.0           # the snapshot is built often: a folder is walked at most once in this many seconds
TAG = re.compile(r"~[0-9a-f]{12}$")
IN_TEXT = re.compile(r"(/ext/[a-z0-9:-]+)~[0-9a-f]{12}(?=/)")

_seen = {}          # folder -> (when, tag)


def tag(path):
    """The tag of a plugin folder: 12 hex characters, the same while its files do not change."""
    now = time.monotonic()
    hit = _seen.get(path)
    if hit and now - hit[0] < TTL:
        return hit[1]
    h, n = hashlib.sha256(), 0
    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith("."))
        for f in sorted(x for x in files if not x.startswith(".")):
            try:
                st = os.stat(os.path.join(root, f))
            except OSError:
                continue
            h.update(f"{os.path.relpath(os.path.join(root, f), path)}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
            n += 1
            if n >= MAX_FILES:
                break
        if n >= MAX_FILES:
            break
    out = h.hexdigest()[:12]
    _seen[path] = (now, out)
    return out


def base(name, path):
    """The folder address the page loads a plugin from."""
    return f"/ext/{name}~{tag(path)}/"


def plain(text):
    """A text with the plugins' addresses in it as they are without tags: a site made of plain files has no server to
    take them off (tools/sitedemo)."""
    return IN_TEXT.sub(r"\1", text)


def strip(folder):
    """The plugin's name from the folder part of an address: without the tag, if there is one."""
    return TAG.sub("", folder)
