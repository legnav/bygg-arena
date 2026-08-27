"""
text_filters.py

Pure-Python replacements for the two `awk` filters (xmlfilter,
slett_linjeskift) and the `unix2dos` call the builder scripts used to shell
out to. None of those exist on Windows by default, so their exact behaviour
is reimplemented here in Python.

All text is read/written using the 'latin-1' codec, which maps every byte
1:1 to a Unicode code point. That makes these functions byte-preserving
regardless of whatever legacy 8-bit encoding (Windows-1252, ISO-8859-1, ...)
the original Arena database export files actually use -- there is no risk
of a UnicodeDecodeError -- while still letting us use plain str operations
and Python's automatic newline translation on write (newline='\\r\\n' is
exactly what `unix2dos` used to do, so there's no separate step for it).
"""

import re

TEXT_ENCODING = 'latin-1'


def _read_text(path):
    with open(path, 'r', encoding=TEXT_ENCODING, newline=None) as f:
        return f.read()


def _write_text_crlf(path, text):
    with open(path, 'w', encoding=TEXT_ENCODING, newline='\r\n') as f:
        f.write(text)


def filter_xml(source_path, destination_path):
    """
    Re-implementation of xmlfilter / xmlfilter.awk.

    Strips, including all lines in between when a tag spans multiple lines:
      - <?xml:stylesheet ... ?>
      - <!DOCTYPE ...>
      - <author>...</author>
      - <processelementannotation ...>...</processelementannotation>
      - <description>...</description>
    and normalises `="` to ` = "` on every remaining line.

    Writes the result with Windows (CRLF) line endings, like the original
    `awk -f xmlfilter ... | unix2dos` pipeline did.
    """
    lines = _read_text(source_path).split('\n')
    if lines and lines[-1] == '':
        lines.pop()  # split() artefact from a trailing newline

    printflag = True
    pattern1 = pattern2 = pattern3 = pattern4 = pattern5 = False
    output_lines = []

    for line in lines:
        skip = False

        if '<?xml:stylesheet ' in line:
            if '?>' in line:
                skip = True
            else:
                pattern1 = True
                printflag = False
        if not skip and pattern1 and '?>' in line:
            pattern1 = False
            printflag = True
            skip = True

        if not skip and '<!DOCTYPE ' in line:
            if '>' in line:
                skip = True
            else:
                pattern2 = True
                printflag = False
        if not skip and pattern2 and '>' in line:
            pattern2 = False
            printflag = True
            skip = True

        if not skip and '<author>' in line:
            if '</author>' in line:
                skip = True
            else:
                pattern3 = True
                printflag = False
        if not skip and pattern3 and '</author>' in line:
            pattern3 = False
            printflag = True
            skip = True

        if not skip and '<processelementannotation ' in line:
            if '</processelementannotation>' in line:
                skip = True
            else:
                pattern4 = True
                printflag = False
        if not skip and pattern4 and '</processelementannotation>' in line:
            pattern4 = False
            printflag = True
            skip = True

        if not skip and '<description>' in line:
            if '</description>' in line:
                skip = True
            else:
                pattern5 = True
                printflag = False
        if not skip and pattern5 and '</description>' in line:
            pattern5 = False
            printflag = True
            skip = True

        if not skip and printflag:
            output_lines.append(line.replace('="', ' = "'))

    text = '\n'.join(output_lines)
    if output_lines:
        text += '\n'
    _write_text_crlf(destination_path, text)


def filter_remove_linebreaks(source_path, destination_path):
    """
    Re-implementation of slett_linjeskift / slett_linjeskift.awk.

    Splits the file into paragraphs (one or more blank lines act as the
    separator, like awk's `RS=""` "paragraph mode"), then removes every
    line break inside each paragraph so it becomes a single output line.

    Writes the result with Windows (CRLF) line endings, like the original
    `awk -f slett_linjeskift ... | unix2dos` pipeline did.
    """
    text = _read_text(source_path)
    normalized = text.replace('\r\n', '\n').replace('\r', '\n').strip('\n')

    paragraphs = re.split(r'\n{2,}', normalized) if normalized else []
    output_lines = [p.replace('\n', '') for p in paragraphs]

    text = '\n'.join(output_lines)
    if output_lines:
        text += '\n'
    _write_text_crlf(destination_path, text)
