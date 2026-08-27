
from __future__ import print_function

import os
import external_resources.confluence_api
import getpass
import sys
import datetime
import getopt

version = '0.0.1.0'

def get_header(): 
	txt = '<p>&nbsp;</p><h1>Releasenotes</h1><p><br />&nbsp;</p><p>Denne siden inneholder summarisk oversikt over utf&oslash;rte leveranser av Arena-applikasjonen, og lenker til Releasenotes.</p><table><tbody><tr><th><div class="tablesorter-header-inner"><p>Basislinje</p></div></th><th><div class="tablesorter-header-inner"><p>Status</p></div></th><th><div class="tablesorter-header-inner"><p>Tidspunkt</p></div></th><th><div class="tablesorter-header-inner"><p>Beskrivelse</p></div></th><th colspan="1"><div class="tablesorter-header-inner">T&nbsp;</div></th><th colspan="1"><div class="tablesorter-header-inner">Q&nbsp;</div></th><th><div class="tablesorter-header-inner"><p>Produksjon</p></div></th><th><div class="tablesorter-header-inner"><p>Issues</p></div></th></tr>'
	return txt

def get_row(basislinje, status, tidspunkt, level, tenv, qenv, prod, issues): 
	txt = '<tr><td>'
	txt = txt + basislinje 
	txt = txt + '</td><td><span style="color: rgb(0,0,0);"><span style="color: rgb(0,0,0);"><span style="color: rgb(0,0,0);"><span style="color: rgb(0,0,0);"><span style="color: rgb(0,0,0);"><span style="color: rgb(0,0,0);">'
	txt = txt + status
	txt = txt + '</span></span></span></span></span></span></td><td><span style="color: rgb(0,0,0);">'
	txt = txt + tidspunkt
	txt = txt + '</span></td><td><span class="confluence-link" style="color: rgb(0,0,0);"><span class="confluence-link">'
	txt = txt + basislinje
	if level == 'STI':
		txt = txt + ' til integrasjonstest'
	elif level == 'STL':
		txt = txt + ' til systemtest'
	elif level == 'QA':
		txt = txt + ' til godkjenningspr&oslash;ve'
	txt = txt + '</span></td><td>&nbsp;</td><td>&nbsp;</td><td>&nbsp;</td><td><p></p>'
	txt = txt + issues
	txt = txt + '</td></tr>'
	return txt
def get_footer():
	txt = '</tbody></table>'
	return txt

def get_issue_layout(spec):
	issues = '<ul>'
	line = spec.readline()
	level = 0
	while line:
		if line[0:1] == '[':
			if level > 0:
				issues = issues + '</ul></li></ul></li>'
			issues = issues + '<li>' + line + '<ul><li>' 
			level = 0
		elif line[0:4] == 'svn#':
			if level == 0:
				issues = issues + '<ul><li>' + line + '<ul><li>'
			else: 
				issues = issues + '</ul></li><li>' + line + '<ul><li>'
			level = 1
		else:
			level = 2 
			issues = issues + '</li>'
		line = spec.readline()

	issues = issues + '</ul>'
	return issues



def get_package_specifications():
	spec_list = []
	specs = os.listdir(spec_dir_path)
	for spec_name in specs: 
		print('Processing package specification: ' + spec_name)
		spec = open(os.path.join(spec_dir_path, spec_name), mode='r') 
		package_spec = {}
		line = spec.readline()
		package_spec['package_version'] = line[line.find('=')+1:].strip()
		line = spec.readline()
		package_spec['status'] = line[line.find('=')+1:].strip()
		line = spec.readline()
		package_spec['tidspunkt'] = line[line.find('=')+1:].strip()
		line = spec.readline()
		package_spec['level'] = line[line.find('=')+1:].strip()

		#package_spec['issues'] = get_issue_layout(spec)
		issues = ''
		line = spec.readline()
		while line: 
			issues = issues + '<p>' + line + '</p>' 
			line = spec.readline()
		package_spec['issues'] = issues


		spec_list = spec_list + [package_spec]

	return spec_list


def print_usage():
	print('\n' + sys.argv[0] + ' --dir=<path-to-package-specifications> [-h | --help] [--version]')
	print('')
	print('DESCRIPTION')
	print('       Publish package information to the release page on Confluence.')
	print('')
	print('       Testing the Confluence XMLRPC API wrapper, using confluence_api.py')
	print('       Download from: https://versjonskontroll.adeo.no/svn/vrk/trunk/maven/libs/nav-envtools-lib/src/main/python/lib/confluence/confluence_api.py' )
	print('       Test page: http://confluence.adeo.no/display/fagsysarbakt/test+info+page')
	print('       Using guidelines from: http://confluence.adeo.no/display/testsenteret/Python+og+Confluence+4.x\n')
	print('')
	print('OPTIONS')
	print('       --dir=<path-to-package-specifications>')
	print('           Specify the directory with the package specifications to be ppublished.')
	print('       --version')
	print('           Print the version of this utility.')
	print('       -h, --help')
	print('           Print this help and stop.')
	print('')
	print('COMMENTS')
	print('       The log file can be found in the same directory as this running utility. ')
	print('       The utility is always logging to the file, with the same level of information used for the console.')
	print('')
	print('PREREQUISITES') 
	print('       export LC_ALL=C')
	print('       export LC_CTYPE=en_US.UTF-8')
	print('       export LANG=C.UTF-8')



def setup_options():
	global spec_dir_path

	try:
		opts, args = getopt.getopt(sys.argv[1:], '', ['dir=', 'version', 'help'])
	except getopt.GetoptError as err:
	    # print help information and exit:
	    print (str(err)) # will print something like "option -a not recognized"
	    sys.exit(2)

	spec_dir_path = None 
	for o, a in opts:
	    if o in ('-h', '--help'):
		print_usage()
		sys.exit(0)
	    elif o  in ('--dir'):
		spec_dir_path = a
	    elif o  in ('--version'):
		print ('Version = ', version)
		sys.exit(0)	    	
	    else:
		print_usage()
		print('Unhandled option: ' + o)
		print('Please check usage with:')
		print('python ' + sys.argv[0] + ' --help')
		sys.exit(1)	    	

	if not spec_dir_path:
		print('No directory specified for package specifications.')
		print('Please check usage with:')
		print('python ' + sys.argv[0] + ' --help')
		sys.exit(1)	    	


def main():

	setup_options()

	username = getpass.getuser()
	print('Provide the password for ' + username)
	password = getpass.getpass()

	spec_list = get_package_specifications()

	baseurl = 'http://confluence.adeo.no'
	server = confluence_api.ConfluenceServer(baseurl)
	server.login(username, password)
	space = 'fagsysarbakt'
	title = 'test info page' #TODO Hard-coded target page.
	print('space=' + space)
	print('title=' + title)
	print('Loading page...')
	page = server.getPage(space, title, storageformat=server.STORAGEFORMAT_NATIVE)
	print('Page loaded.')

	contents = get_header()

	for spec in spec_list: 
		row = get_row(basislinje=spec['package_version'], status=spec['status'], tidspunkt=spec['tidspunkt'], level=spec['level'], tenv='', qenv='', prod='', issues=spec['issues'])
		contents = contents + row

	contents = contents + get_footer()

	page['content'] = contents

	#STORAGEFORMAT_NATIVE = 'NATIVE'
	#STORAGEFORMAT_WIKI = 'WIKI'
	#STORAGEFORMAT_XHTML = 'XHTML'
	server.storePage(page, storageformat=server.STORAGEFORMAT_XHTML)
	server.logout()


if __name__ == "__main__":
    main()

