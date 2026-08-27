"""
svn_client.py

Thin wrapper around the 'svn' command-line client.

Replaces the Python 2 `os.popen('svn ...')` shell-outs the builder scripts
used to rely on, with `subprocess` calls that work the same way on Windows
and don't depend on a Unix shell being present.

Requires a Subversion command-line client (svn.exe) to be installed and on
PATH -- e.g. TortoiseSVN's "command line client tools" option, or SlikSVN.
This module does not attempt to talk to Subversion directly (there is no
maintained pure-Python SVN client worth depending on for this); it only
changes *how* the existing `svn` executable is invoked.
"""

import shutil
import subprocess


class SvnError(RuntimeError):
    """Raised when an `svn` command-line invocation fails."""


def _svn_path():
    path = shutil.which('svn')
    if path is None:
        raise SvnError(
            "svn.exe was not found on PATH. Install a Subversion command-line "
            "client (e.g. TortoiseSVN's 'command line client tools' option, or "
            "SlikSVN) and make sure svn.exe is on PATH."
        )
    return path


def url_join(base_url, *parts):
    """
    Joins a base SVN URL with one or more relative path segments, always
    using '/' as the separator.

    NOTE: os.path.join() must never be used for this on Windows -- it joins
    with '\\', which corrupts an https:// URL.
    """
    segments = [base_url.rstrip('/')]
    for part in parts:
        segments.append(str(part).replace('\\', '/').strip('/'))
    return '/'.join(segments)


def _run(args, check=True):
    """
    Runs `svn <args>` and returns (returncode, stdout_bytes, stderr_bytes).

    Output is captured as raw bytes (not decoded) so XML output can be
    handed straight to xml.dom.minidom, which honours the encoding declared
    in the XML prolog itself instead of us having to guess it.
    """
    completed = subprocess.run(
        [_svn_path()] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and completed.returncode != 0:
        raise SvnError(
            "svn %s failed (exit code %d):\n%s"
            % (' '.join(args), completed.returncode,
               completed.stderr.decode('latin-1', errors='replace'))
        )
    return completed.returncode, completed.stdout, completed.stderr


def log_xml(url, stop_on_copy=False):
    """Returns the raw bytes of `svn log --xml [--stop-on-copy] <url>`."""
    args = ['log', '--xml']
    if stop_on_copy:
        args.append('--stop-on-copy')
    args.append(url)
    _, stdout, _ = _run(args)
    return stdout


def diff_summarize_xml(revision_from, revision_to, url):
    """Returns the raw bytes of `svn diff -r F:T --summarize --xml <url>`."""
    args = ['diff', '-r', '%s:%s' % (revision_from, revision_to), '--summarize', '--xml', url]
    _, stdout, _ = _run(args)
    return stdout


def export(url_or_path, destination, revision=None):
    """
    Exports a file or directory from Subversion to `destination`.

    Returns (returncode, stdout_bytes, stderr_bytes) and does NOT raise on
    failure -- the original tool tolerated failed exports (it just checked
    os.path.isfile() afterwards and logged an error), so callers keep that
    same behaviour and decide for themselves what to do with a failure.
    """
    args = ['export', '--force']
    if revision is not None and revision != -1:
        args += ['-r', str(revision)]
    args += [url_or_path, destination]
    return _run(args, check=False)
