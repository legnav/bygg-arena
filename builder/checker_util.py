'''
checker_util.py
'''
import logging 
import re, fnmatch
import os 

log = None
show_console_level = None 

l_dir_path = None
def set_ldir(path):
	global l_dir_path
	l_dir_path = path
def get_ldir(): 
	return l_dir_path

build = None 
def set_build(path):
	global build
	build = path
def get_build(): 
	return build


def setup_logging(log_path, level=logging.INFO):
	global log

	log = logging.getLogger(log_path)
	log.setLevel(level)
	console_formatter = logging.Formatter('%(message)s', datefmt='%Y-%m-%d %H:%M:%S ')
	console_formatter_with_level = logging.Formatter('%(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S ')
	file_formatter = logging.Formatter('%(levelname)s %(asctime)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S ')

	# create console handler with a higher log level
	ch = logging.StreamHandler()
	ch.setLevel(level)
	if show_console_level:
		ch.setFormatter(console_formatter_with_level)
	else:
		ch.setFormatter(console_formatter)
	log.addHandler(ch)

#	# create file handler which logs even debug messages
#	log_file_path= sys.argv[0] + '.log'
#	fh = logging.FileHandler(log_file_path)
#	fh.setLevel(level)
#	fh.setFormatter(file_formatter)
#	log.addHandler(fh)
#	print('Logging into ' + log_file_path)



def info(msg, level=1):
	indent = '    ' * level
	log.info(indent + msg)

def debug(msg, level=1):
	indent = '    ' * level
	log.debug(indent + msg)

def error(msg, level=1):
	indent = '    ' * level
	log.error(indent + msg)

def warn(msg, level=1):
	indent = '    ' * level
	log.warn(indent + msg)

def match(pattern, s):
	regex = fnmatch.translate(pattern)
	reobj = re.compile(regex)
	return reobj.match(s)

def bgrep(s, path):
	for line in open(path):
		if s in line:
			return True
	return False

build_log = None
def set_build_log(path):
	global build_log
	build_log = path
def get_build_log(): 
	return str(build_log)
def invalid_build_log():
	if not get_build_log():
		warn('No log file found for the build ' + get_build())
		return True
	else: 
		if os.path.isfile(get_build_log()):
			return False # i.e. build log seems to be valid (not invalid).
		else: 
			warn('The build ' + get_build() + ' has a wrong log file: ' + get_build_log())
			return True




