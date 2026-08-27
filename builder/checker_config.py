"""
checker_config.py

Ported to Python 3 / Windows.

The original file offered two l_dir locations: one for running under
Cygwin (`/cygdrive/l/buildsystem`, i.e. Windows drive L:) and one for
running directly on the Jenkins build agent when that agent was Linux
(`/buildsystem`). Since this tool now targets Windows only, both are
expressed as Windows paths below.

TODO: LOCAL_L_DIR_PATH assumes the same L: drive mapping the Cygwin path
used to point at. JENKINS_L_DIR_PATH is a placeholder for the path as seen
from the Windows Jenkins agent -- adjust it to match your actual build
server share (e.g. a UNC path like r'\\\\buildserver\\buildsystem') if it
differs from LOCAL_L_DIR_PATH.
"""
import sys
import os
from checker_util import *
from datetime import date, timedelta, datetime, time

build_start_hour = 18
build_start_minute = 0

LOCAL_L_DIR_PATH = r'L:\buildsystem'
JENKINS_L_DIR_PATH = r'L:\buildsystem'  # TODO: adjust if the Windows Jenkins agent uses a different path

# Kept for backward compatibility with the old option/variable names.
cygwin_l_dir_path = LOCAL_L_DIR_PATH
jenkins_l_dir_path = JENKINS_L_DIR_PATH


def ldir_error_exit():
    error('l_dir not found for the path: ' + str(get_ldir()))
    error('If you are running against the locally-mapped drive, try the option --local (formerly --cygwin)')
    sys.exit(1)


def get_release_top_dirs():
    build_dirs = []
    l_dir = get_ldir()
    try:
        dirs = os.listdir(l_dir)
    except OSError:
        debug('get_release_top_dirs, l_dir = ' + str(l_dir))
        ldir_error_exit()
    match_str = '*' + get_build() + '*'
    for dir in dirs:
        if match(match_str, str(dir)):
            build_dirs = build_dirs + [dir]
    return build_dirs


def check_for_build_log(params):
    release_top_dirs = get_release_top_dirs()
    debug('release_top_dirs = ' + str(release_top_dirs))
    if len(release_top_dirs) == 0:
        error('No build directory for the build ' + get_build())
        return False

    yesterday = date.today() - timedelta(1)
    nightbuild_start_time = datetime.combine(yesterday, time(hour=build_start_hour, minute=build_start_minute))

    for release_top_dir in release_top_dirs:
        release_top_dir_path = os.path.join(get_ldir(), release_top_dir)
        build_dirs = os.listdir(release_top_dir_path)
        found = False
        for build_dir in build_dirs:
            debug('Checking the directory: ' + str(build_dir), level=2)
            build_dir_path = os.path.join(release_top_dir_path, build_dir)
            ctime = os.path.getctime(build_dir_path)
            build_dir_time = datetime.fromtimestamp(ctime)
            debug('Comparing File: ' + str(build_dir_time) + ' and Build start: ' + str(nightbuild_start_time), level=3)
            if build_dir_time > nightbuild_start_time:
                found = True
                break
        if not found:
            error('No night-build directory found for ' + get_build())
            return False

        set_build_log(os.path.join(build_dir_path, 'BuildSystem.lst'))
        if os.path.isfile(get_build_log()):
            info('Found BuildSystem.lst in ' + build_dir_path)
            return True
        else:
            error('No build file in ' + build_dir_path)
            return False

    return True


def check_log_size(params):
    if invalid_build_log():
        return False

    min_size = params['min_size']
    log_size = os.stat(get_build_log()).st_size
    if min_size > log_size:
        warn('The size of log file ' + get_build_log() + ' is only ' + str(log_size) + '.')
        warn('This size should be at least ' + str(min_size) + '.')
    else:
        info('The size of log file ' + get_build_log() + ' is ' + str(log_size) + '.')
    return True


def check_xsd_load(params):
    if invalid_build_log():
        return False

    if bgrep(params['s'], get_build_log()):
        info('XSD loaded for the build ' + get_build())
        return True
    else:
        error('XSD not loaded for the build ' + get_build())
        return False


def grep_check(params):
    debug('grep_check: ' + str(params))

    reason = params['reason']
    debug('Reason: ' + reason)
    info('Checking: ' + reason)

    path = params['path']
    if path == '<buildlog>':
        if invalid_build_log():
            return False
        path = get_build_log()
    debug('Checking: ' + str(path))
    if not os.path.isfile(path):
        info('No file found at: ' + path)
        return False

    try:
        match_pattern = params['match']
        positive_match = True
    except KeyError:
        match_pattern = params['nomatch']
        positive_match = False
    debug('Match: ' + match_pattern)

    if positive_match:
        if bgrep(match_pattern, path):
            info('Correct: ' + reason + ' in ' + path)
            return True
        else:
            error('Wrong: ' + reason + ' in ' + path)
            return False
    else:
        if bgrep(match_pattern, path):
            error('Wrong: ' + reason + ' in ' + path)
            return False
        else:
            info('Correct: ' + reason + ' in ' + path)
            return True


def define_test_suite():
    debug('define_test_suite using global build log:' + str(get_build_log()))

    actions = [
            {'action': check_for_build_log},
            {'action': check_log_size, 'min_size': 8000000},  # TODO Hard-coded
            {'action': grep_check, 'reason': 'XSD loaded into database', 'match': '230 AOL logged in', 'path': '<buildlog>'},
            {'action': grep_check, 'reason': 'Java loaded into database', 'nomatch': 'FATAL ERROR', 'path': '<buildlog>'},
        ]

    return actions
