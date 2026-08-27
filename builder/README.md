# builder

Package-builder tooling for Arena delivery packages, ported to **Python 3**
and **Windows**. It previously ran only on Python 2, shelling out to Unix
tools (`awk`, `unix2dos`) via Cygwin/MobaXterm/BusyBox.

## Prerequisites

- **Python 3** (any recent 3.x).
- **svn.exe** (a Subversion command-line client) on `PATH` -- e.g.
  TortoiseSVN's "command line client tools" install option, or SlikSVN.
  There is no external dependency beyond that; everything else is Python
  standard library.

## Scripts

- `build_delivery_package.py` -- the main tool. Fetches issues from Jira
  (optional), finds the matching Subversion commits, maps the changed files
  onto the JSON delivery template (`package_configuration/package_structure.json`),
  and exports the resulting package to `export_path` (see
  `build_delivery_package_config.py`).
- `build_delivery_package_config.py` -- per-release configuration: SVN
  branch URL, Jira issue list, package version, local paths. This is edited
  for every release; only the path-configuration block at the bottom was
  touched by the Python 3 port.
- `mapping.py` -- the file/template mapping engine used by
  `build_delivery_package.py`.
- `checker.py` / `checker_config.py` / `checker_util.py` -- a separate
  nightly-build verification tool (checks a build log on a shared drive).
  Run with `--build=<name>` and either `--local` (a build system drive
  mapped locally, e.g. `L:\buildsystem`) or the default (Jenkins-agent
  path) -- see the `TODO` comment in `checker_config.py` if your Jenkins
  agent's path differs.
- `push_release_notes.py` -- publishes package specifications to a
  Confluence page, using `external_resources/confluence_api.py` (a small
  XML-RPC wrapper).
- `svn_client.py` -- **new**: a `subprocess`-based wrapper around the `svn`
  command-line client, replacing the old `os.popen('svn ...')` shell-outs.
- `text_filters.py` -- **new**: pure-Python replacements for the `xmlfilter`
  and `slett_linjeskift` `awk` scripts and the `unix2dos` call. Windows has
  none of those by default, so their exact line-by-line behaviour was
  reimplemented here instead of requiring an installed `awk`.

## What changed in the Python 3 / Windows port

- Python 2 syntax (`print` statements, `except X, e`, `iteritems()`,
  `sets.Set()`, `urllib2`, `xmlrpclib`, python2 `raise Type, msg`) replaced
  with Python 3 equivalents throughout.
- All `os.popen('svn ...')` calls replaced with `svn_client` (`subprocess`).
- Every place that built an SVN URL with `os.path.join(release_svn_url, ...)`
  now uses `svn_client.url_join()` instead -- `os.path.join()` inserts `\`
  on Windows, which would silently corrupt an `https://` URL.
- The `awk -f xmlfilter`, `awk -f slett_linjeskift` and `unix2dos` shell-outs
  are gone, replaced by `text_filters.py`. Output files are written with
  `newline='\r\n'`, so Windows line endings come for free without an
  external tool.
- `build_delivery_package.py`'s `main()` used to hard-code a MobaXterm
  export path (`/drives/C/dev/builderexport`), overriding the Windows path
  already configured in `build_delivery_package_config.py`. It now honours
  `export_path` from the config as intended.
- `package_config_dir` in `build_delivery_package_config.py` is now derived
  from the config file's own location instead of a hard-coded
  `C:\dev\builder\...` path, so it works regardless of where the repo is
  checked out.
- A couple of latent bugs fixed along the way: a missing `exported_revisions`
  argument in one recursive call in `mapping.export_package()`; a missing
  import alias in `push_release_notes.py` that made `confluence_api` an
  undefined name; `os.warn(...)` (which never existed) in
  `post_build_clean()`.
- Dead/demo-only code with hard-coded Cygwin/MobaXterm paths
  (`mapping.py`'s standalone `main()` and `virtual_export_package()`) was
  removed rather than ported, since it wasn't part of the real delivery flow.
- Stale Python 2 `.pyc` bytecode files were removed.

## No longer used

`xmlfilter`, `xmlfilter.awk`, `slett_linjeskift` and `slett_linjeskift.awk`
are kept in this folder for reference, but are no longer invoked -- their
logic now lives in `text_filters.py`.

## Encoding note

Template files (`package_configuration/*.txt`) and files run through
`text_filters.py` are read/written using the `latin-1` codec, which maps
every byte 1:1 to a Unicode code point. This preserves legacy Norwegian
content byte-for-byte regardless of its actual original 8-bit encoding
(Windows-1252, ISO-8859-1, ...) without risking a `UnicodeDecodeError`.
