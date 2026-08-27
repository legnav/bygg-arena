"""
checker.py

Checks Arena builds. Ported to Python 3 / Windows.

Changes from the Python 2 / Linux original:
  - print statements -> print()
  - the old --cygwin flag (meaning "use the locally-mapped L: drive path")
    is now --local; --cygwin is still accepted as a deprecated alias.
"""

import sys
import os
import getopt
import logging

version = '1.0.0.0'

from checker_util import *
from checker_config import *


def dummy_test_correct(params):
    log.debug('Running a dummy test correctly.\n' + params['msg'])
    return True


def dummy_test_wrong(params):
    log.error('Running a dummy test with an error.\n' + params['msg'])
    return False


def dummy_test_file(params):
    file_path = params['file_path']
    ok = os.path.isfile(file_path)
    if ok:
        log.info('The file is there ' + file_path)
        return True
    else:
        log.error('The file is NOT there ' + file_path)
        return False


def define_test_suite_example():
    actions = [
            {'action': dummy_test_correct, 'msg': 'should be fine'},
            {'action': dummy_test_file, 'file_path': os.path.join(l_dir_path, 'log', 'a')}
            # {'action': dummy_test_wrong, 'msg': 'should not work'}
        ]

    return actions


def fill_hyphen(s):
    return s + '-' * (100 - len(s))  # TODO Hard-coded layout


def test_runner(actions):
    build_error = False

    for actionmap in actions:
        action = actionmap['action']
        params = actionmap
        action_str = action.__name__
        info(fill_hyphen('[ ' + action_str + ' ] [ ' + get_build() + ' ] '), 0)
        build_ok = action(params)
        if build_ok:
            info(fill_hyphen('[ Correct  ] ') + '\n', 0)
        else:
            info(fill_hyphen('[ Wrong    ] ') + '\n', 0)
            build_error = True

    return build_error


def print_usage():
    print('\n' + sys.argv[0] + ' --build=<build> [--version] [-h | --help] [--debug] [-l | --show-console-level]')
    print('')
    print('DESCRIPTION')
    print('       Checks Arena builds. ')
    print('')
    print('OPTIONS')
    print('       --version')
    print('           Print the version of this utility.')
    print('       -h, --help')
    print('           Print this help and stop.')
    print('       --debug')
    print('           Print many interesting messages.')
    print('       --local')
    print('           Use the locally-mapped build-system drive path instead of the Jenkins-agent path.')
    print('           (--cygwin is accepted as a deprecated alias.)')
    print('       --show-console-level')
    print('           Print logging level in the console.')
    print('')
    print('COMMENTS')
    print('       The log file can be found in the same directory as this running utility. ')
    print('       The utility is always logging to the file, with the same level of information used for the console.')


def setup_options():
    global debug_mode
    global show_console_level
    global running_local
    global build

    debug_mode = False
    show_console_level = False
    running_local = False
    set_build('')

    try:
        opts, args = getopt.getopt(
            sys.argv[1:], 'hl',
            ['version', 'help', 'debug', 'show-console-level', 'local', 'cygwin', 'build='])
    except getopt.GetoptError as err:
        print(str(err))  # will print something like "option -a not recognized"
        sys.exit(2)

    for o, a in opts:
        if o in ('-h', '--help'):
            print_usage()
            sys.exit(0)
        elif o == '--debug':
            debug_mode = True
        elif o == '--version':
            print('Version = ', version)
            sys.exit(0)
        elif o in ('--local', '--cygwin'):
            running_local = True
        elif o == '--build':
            set_build(a)
        elif o in ('-l', '--show-console-level'):
            show_console_level = True
        else:
            print_usage()
            print('Unhandled option: ' + o)
            print('Please check usage with:')
            print('python ' + sys.argv[0] + ' --help')
            sys.exit(1)

    if get_build() == '':
        print('ERROR No build provided')
        print('Please check usage with:')
        print('python ' + sys.argv[0] + ' --help')
        sys.exit(1)


def main():
    global l_dir_path
    global running_local

    set_build_log(None)

    setup_options()

    running_app = sys.argv[0]
    log_path = os.path.join(os.getcwd(), running_app) + '.log'
    if debug_mode:
        setup_logging(log_path, level=logging.DEBUG)
    else:
        setup_logging(log_path, level=logging.INFO)

    if running_local:
        set_ldir(LOCAL_L_DIR_PATH)
    else:
        set_ldir(JENKINS_L_DIR_PATH)
    debug('Initial ldir is: ' + str(get_ldir()))

    actions = define_test_suite()
    build_error = test_runner(actions)

    # Final report
    if build_error:
        if running_local:
            info(fill_hyphen('>>> BUILD FAILURE '), level=0)
        sys.exit(1)
    else:
        if running_local:
            info(fill_hyphen('>>> BUILD SUCCESS '), level=0)
        sys.exit(0)


if __name__ == "__main__":
    main()
