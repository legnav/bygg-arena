"""
Builds delivery package: 
	Get issues from Jira 
	Find relevant commit 
	Map files to a delivery template (with possibly hard-coded filenames), based on the file's context and extension
	Export the delivery structure to a directory
"""

from __future__ import print_function


import sys
import json
import urllib2
import os
from xml.dom import minidom
import getpass 
import getopt 
import logging 
import shutil
import datetime 

import mapping

version = '1.4.8.0'

from build_delivery_package_config import *

demo_mode_none = 'demo_mode_none'
demo_mode_small = 'demo_mode_small'
demo_mode_medium = 'demo_mode_medium'
no_issue = 'NO JIRA ISSUE'
#=======================================================================================================================
# Configuration
#=======================================================================================================================

"""
Action mapping
"""

def action_push_file(origin_relative_path, params):
	filename = os.path.basename(origin_relative_path)
	log.debug('Pushing file: ' + origin_relative_path)
	origin_path_svnurl = os.path.join(release_svn_url, origin_relative_path) 
	#target_dir_relative_path = params['target']
	context = params['context']
	log.debug('action_push_file(' + filename + ', ' + origin_path_svnurl + ', ' + context + ')')
	mapping.top_push_file(filename, origin_path_svnurl, context, is_include=False,  revision = params['revision'])

export_tmp = 'export_tmp'

def action_push_with_filter(filter, origin_relative_path, params):
	global export_tmp
	global exported_revisions

	filename = os.path.basename(origin_relative_path)
	log.debug('Pushing xml: ' + origin_relative_path) # example: process/processbase/rettigheter/saksopplysninger_dagpenger.xml
	tmp_dir = os.path.join(export_tmp, os.path.dirname(origin_relative_path)) 
	try: 
		os.makedirs(tmp_dir)
	except: 
		pass
	origin_path_svnurl = os.path.join(release_svn_url, origin_relative_path) 
	full_export_path = os.path.join(tmp_dir, filename)
	tmp_export_path = os.path.join(tmp_dir, 'tmp_xml_file')
	log.debug('    tmp_export_path:'+tmp_export_path)


	#svn_export_string = "svn export %s %s " % (origin_path_svnurl, full_export_path)
	#svn_export_string = "svn export %s %s " % (origin_path_svnurl, tmp_export_path)
	svn_export_string = "svn export -r %s %s %s " % (params['revision'], origin_path_svnurl, tmp_export_path)
	log.debug('    svn_export_string: ' + svn_export_string)
	os.popen(svn_export_string + ' 2>&1')
	exported_revisions.add(params['revision'])

	#s_awk='gawk -f xmlfilter.awk ' + tmp_export_path + ' > ' + full_export_path + ' 2>/dev/null'
	if filter == 'xml':
	    s_awk='awk -f xmlfilter ' + tmp_export_path + ' > ' + full_export_path + ' 2>/dev/null' # Running on MobaXterm/BusyBox
	elif filter == 'rtf': 
	    s_awk='awk -f slett_linjeskift ' + tmp_export_path + ' > ' + full_export_path + ' 2>/dev/null' # Running on MobaXterm/BusyBox
	else:
	    log.critical('action_push_with_filter() does not support the filter type ' + filter)
	    sys.exit(1)

	log.debug('    s_awk:'+s_awk)
	r=os.system(s_awk)	
	r=os.system('unix2dos ' + full_export_path + ' >/dev/null 2>&1')
	os.remove(tmp_export_path)

	#target_dir_relative_path = params['target']
	context = params['context']
	log.debug('action_push_with_filter(' + filter + ', ' + filename + ', ' + full_export_path + ', ' + context + ')')
	mapping.top_push_file(filename, tmp_dir, context, is_include=False,  revision = params['revision'])

def action_push_xml(origin_relative_path, params):
	action_push_with_filter('xml', origin_relative_path, params)
def action_push_rtf(origin_relative_path, params):
	action_push_with_filter('rtf', origin_relative_path, params)

def action_aggregate_copy(origin_relative_path, params):
	global exported_revisions

	origin_path_svnurl = os.path.join(release_svn_url, origin_relative_path) 
	target_path = params['target']
	full_export_path = os.path.join(export_path, target_path, os.path.basename(origin_relative_path))
	try:
		os.makedirs(os.path.dirname(full_export_path))
	except:
		pass
	try: 
		revision = params['revision']
	except: 
		revision = -1 
	if revision != -1: 
		svn_export_string = "svn export -r %s %s %s " % (revision, origin_path_svnurl, full_export_path)
	else: 
		svn_export_string = "svn export %s %s " % (origin_path_svnurl, full_export_path)

	os.popen(svn_export_string + ' 2>&1')
	exported_revisions.add(params['revision'])

not_in_use = 'not_in_use' # Previously for example 'database/arena_modell'. 

actions = {
		'database/siamo/main/modellendringer' : {'action' : action_push_file, 'context': 'siamo_modell', 'target' : not_in_use}, 
		'database/siamo/main/mviews' : {'action' : action_push_file, 'context': 'siamo_modell', 'target' : not_in_use}, 
		'database/siamo/main/kodeverk' : {'action' : action_push_file, 'context': 'siamo_kode', 'target' : not_in_use}, 
		'database/siamo/main/script' : {'action' : action_push_file, 'context': 'script_siamo', 'target' : not_in_use}, 
		'database/siamo/main' : {'action' : action_push_file, 'context': 'siamo', 'target' : not_in_use}, 
		'database/grensesnitt/main/modellendringer' : {'action' : action_push_file, 'context': 'grensesnitt_modell', 'target' : not_in_use}, 
		'database/grensesnitt/main/mviews' : {'action' : action_push_file, 'context': 'grensesnitt_modell', 'target' : not_in_use}, 
		'database/grensesnitt/main/kodeverk' : {'action' : action_push_file, 'context': 'grensesnitt_kode', 'target' : not_in_use}, 
		'database/grensesnitt/main/script' : {'action' : action_push_file, 'context': 'script_grensesnitt', 'target' : not_in_use}, 
		'database/grensesnitt/main' : {'action' : action_push_file, 'context': 'grensesnitt', 'target' : not_in_use}, 
		'database/beans/main/modellendringer' : {'action' : action_push_file, 'context': 'beans_modell', 'target' : not_in_use}, 
		'database/beans/main/mviews' : {'action' : action_push_file, 'context': 'beans_modell', 'target' : not_in_use}, 
		'database/beans/main/kodeverk' : {'action' : action_push_file, 'context': 'beans_kode', 'target' : not_in_use}, 
		'database/beans/main/script' : {'action' : action_push_file, 'context': 'script_beans', 'target' : not_in_use}, 
		'database/beans/main' : {'action' : action_push_file, 'context': 'beans', 'target' : not_in_use}, 
		'database/aol/main/modellendringer' : {'action' : action_push_file, 'context': 'aol_modell', 'target' : not_in_use}, 
		'database/aol/main/mviews' : {'action' : action_push_file, 'context': 'aol_modell', 'target' : not_in_use}, 
		'database/aol/main/kodeverk' : {'action' : action_push_file, 'context': 'aol_kode', 'target' : not_in_use}, 
		'database/aol/main/script' : {'action' : action_push_file, 'context': 'script_aol', 'target' : not_in_use}, 
		'database/aol/main' : {'action' : action_push_file, 'context': 'aol', 'target' : not_in_use}, 

		'database/konv/main/modellendringer' : {'action' : action_push_file, 'context': 'konv_modell', 'target' : not_in_use}, 
		'database/konv/main/mviews' : {'action' : action_push_file, 'context': 'konv_modell', 'target' : not_in_use}, 
		'database/konv/main/kodeverk' : {'action' : action_push_file, 'context': 'konv_kode', 'target' : not_in_use}, 
		'database/konv/main/script' : {'action' : action_push_file, 'context': 'script_konv', 'target' : not_in_use}, 
		'database/konv/main' : {'action' : action_push_file, 'context': 'konv', 'target' : not_in_use}, 
		'database/arena_dokbestilling/main/modellendringer' : {'action' : action_push_file, 'context': 'arena_dokbestilling_modell', 'target' : not_in_use}, 
		'database/arena_dokbestilling/main/kodeverk' : {'action' : action_push_file, 'context': 'arena_dokbestilling_kode', 'target' : not_in_use}, 
		'database/arena_dokbestilling/main/script' : {'action' : action_push_file, 'context': 'script_v', 'target' : not_in_use}, 
		'database/arena_dokbestilling/main' : {'action' : action_push_file, 'context': 'arena_dokbestilling', 'target' : not_in_use}, 
		'database/arena_admin/main/modellendringer' : {'action' : action_push_file, 'context': 'arena_admin_modell', 'target' : not_in_use}, 
		'database/arena_admin/main/kodeverk' : {'action' : action_push_file, 'context': 'arena_admin_kode', 'target' : not_in_use}, 
		'database/arena_admin/main/script' : {'action' : action_push_file, 'context': 'script_arena_admin', 'target' : not_in_use}, 
		'database/arena_admin/main' : {'action' : action_push_file, 'context': 'arena_admin', 'target' : not_in_use}, 

		'maler/nynorsk' : {'action' : action_push_rtf, 'context': 'mal_nynorsk', 'target' : not_in_use}, 
		'maler' : {'action' : action_push_rtf, 'context': 'mal_bokmal', 'target' : not_in_use}, 
		'process/processbase' : {'action' : action_push_xml, 'context': 'processbase', 'target' : not_in_use}, 
		'process/rulebase' : {'action' : action_push_xml, 'context': 'rulebase', 'target' : not_in_use},

		'skjermbilder/moduler' : {'action' : action_push_file, 'context': 'skjermbilder', 'target' : not_in_use}
		}


def push_includes():
	#mapping.top_push_file('siamo_header.txt', '/cygdrive/c/karol/builder', 'siamo', is_include=True)
	#mapping.top_push_file('siamo_footer.txt', '/cygdrive/c/karol/builder', 'siamo', is_include=True)
	#mapping.top_push_file('deploy_mal_bokmal_file.txt', '/drives/c/dev/builder/package_configuration', 'mal_bokmal', is_include=True)
	pass

templates = [
		{'container':'*/siamo.sql','body':'siamo_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/grense.sql','body':'grensesnitt_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/beans.sql','body':'beans_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/aol.sql','body':'aol_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/konv.sql','body':'konv_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/arena_dokbestilling.sql','body':'arena_dokbestilling_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/arena_admin.sql','body':'arena_admin_body.txt', 'files':[['*/load_*.sql','call_loader.txt']]},
		{'container':'*/load_database.txt','body':'load_database_body.txt', 
			'files':[['*/script.sql','call_loader_scripts.txt'], ['*','call_loader.txt']]}, 
		{'container':'*/script_siamo.sql','body':'script_siamo.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_grensesnitt.sql','body':'script_grensesnitt.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_beans.sql','body':'script_beans.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_aol.sql','body':'script_aol.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_konv.sql','body':'script_konv.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_arena_dokbestilling.sql','body':'script_arena_dokbestilling.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/script_arena_admin.sql','body':'script_arena_admin.txt', 'files':[['*','call_loader.txt']]}, 
		
		{'container':'*/load_*.sql','body':'load_body.txt', 'files':[['*','load_file.txt']]}, 
		{'container':'*/script.sql','body':'script_main.txt', 'files':[['*','call_loader.txt']]}, 
		{'container':'*/deploy_mal_nynorsk_file.txt','body':'deploy_mal_body.txt', 'files':[['*','deploy_mal_nynorsk_file.txt']]}, 
		{'container':'*/deploy_mal_bokmal_file.txt','body':'deploy_mal_body.txt', 'files':[['*','deploy_mal_bokmal_file.txt']]}, 
		{'container':'*/deploy_mal.sql','body':'deploy_mal.sql', 'files':[['*','file.txt']]}, 
		{'container':'*/loadprocessbase.sql','body':'process_body.txt', 'files':[['*','process_file.txt']]}, 
		{'container':'*/processbase.txt','body':'processbase.txt', 'files':[['*','file.txt']]}, 
		{'container':'*/loadrulebase.sql','body':'rulebase_body.txt', 'files':[['*','rulebase_file.txt']]}, 
		{'container':'*/rulebase.txt','body':'rulebase.txt', 'files':[['*','file.txt']]},
		
		{'container':'*/skjermbilder.txt','body':'skjermbilder.txt', 'files':[['*','file.txt']]},
		{'container':'*/skj.txt','body':'skj.txt', 'files':[['*','file.txt']]}
	    ]

template_values = {'package_version':package_version}

#=======================================================================================================================
import collections 
 
def show_issue_info(issuekeys):
	if issuekeys == []: return 

	issuekeys_string = str(sorted(issuekeys)).replace("[","").replace("]","").replace("'","")
	url_get_issue_begin = 'http://jira.adeo.no/rest/api/2/search?jql=issuekey%20in%20%28'
	url_get_issue_end = '%29'
	url_get_issue = url_get_issue_begin + issuekeys_string.replace(" ","%20").replace(",","%2C").replace("-","%2D") + url_get_issue_end
	log.debug('url_get_issue: ' + url_get_issue)

	try:
		jsonresponse = json.load(urllib2.urlopen(url_get_issue)) #TODO: Jira unavailable og wrong url. 
	except Exception as e:
		logtxt = "Trying to show issues list info: Error occured getting issues from Jira\n" + str(e)
		log.error(logtxt)
		log.warn('Stopping the application.')
		sys.exit(1)
	log.debug('jsonresponse: ' + str(jsonresponse))
	issues = jsonresponse['issues']
	info = {}
	for issue in issues:
		info[str(issue['key'])] =  issue['fields']['summary']

	log.info(eye_catcher + 'Package info:')
	info_sorted = collections.OrderedDict(sorted(info.items()))
	issue_index=0
	for k, v in info_sorted.iteritems(): 
		issue_index = issue_index + 1 
		log.info('[' + str(issue_index) + ']' + ' ' + k + ' ' + v)
	log.info(eye_catcher_end)

def list2sorted_str(the_list):
	the_str = str(sorted(the_list))
	the_str = the_str.replace("[", "")
	the_str = the_str.replace("]", "")
	the_str = the_str.replace("'", "")
	return the_str

def get_issues_to_be_packed_from_jira():
	if demo_mode == demo_mode_small:
		issuekeys = ['PKGIRAFF-155']
		log.warn('Using a mockup issue list (not fetched from Jira):' + str(issuekeys))
	elif demo_mode == demo_mode_medium:
		issuekeys = ['PKGIRAFF-71', 'PKGIRAFF-155', 'PKGIRAFF-163']
		log.warn('Using a mockup issue list, from AREHL4-13SE (not fetched from Jira):' +  str(issuekeys))
	elif get_from_jira:
		log.info('Getting issues from Jira...')
		log.debug('url_lage_patch = ' + url_lage_patch)
		try:
			jsonresponse = json.load(urllib2.urlopen(url_lage_patch)) #TODO: Jira unavailable og wrong url. 
		except Exception as e:
			logtxt = "Error occured getting issues from Jira\n" + str(e)
			log.error(logtxt)
			log.warn('Stopping the application.')
			sys.exit(1)

		issues = jsonresponse['issues']
		issuekeys = []
		for issue in issues:
			issuekeys.append(str(issue['key'])) 
		
	else:
		issuekeys = []

	return issuekeys

def getNodeText(nodelist):
	"""
	Returns the DOM node's text if it is a text node.
	"""
	rc = []
	for node in nodelist:
		if node.nodeType == node.TEXT_NODE:
			rc.append(node.data)
	return ''.join(rc)

def add_revision_for_issuekey(package_revisions, issuekey, revision):
	issuekey_revisions=package_revisions.get(issuekey)
	if issuekey_revisions:
		issuekey_revisions.append(revision)
	else:
		package_revisions[issuekey]=[revision]

import sets
def get_issuekeys_revisions_from_svn(issuekeys):
	"""
	Returns a dictionary with issues keys and their revisions
	Removing the found occurences from custom_revisions
	Appending the custom revisions too. 
	Returning the set of relevant issues (i.e. removing issues that are not found in the commits)
	"""
	global custom_revisions

	found_issues = sets.Set()

#	if username is None or password is None:
#		log.debug("Using svn log without credentials.")
#		get_release_log_query = 'svn log --stop-on-copy --xml %s'% (username, password, release_svn_url)
#	else:
#		logtxt = "Using svn log with username=%s." % (username)
#		log.debug(logtxt)
#		get_release_log_query = 'svn log --username %s --password %s --stop-on-copy --xml %s' % (username, password, release_svn_url)
	if stop_on_copy_or_rename:
	    get_release_log_query = 'svn log --stop-on-copy --xml %s'% (release_svn_url)
	else:
	    get_release_log_query = 'svn log --xml %s'% (release_svn_url)
	f=os.popen(get_release_log_query)
	release_log=f.read()
	dom = minidom.parseString(release_log)
	logentries = dom.getElementsByTagName("logentry")
	package_revisions={}
	for logentry in logentries:
		revision = logentry.getAttribute("revision").encode('utf-8')
		
		if approved_revision_range(int(revision)):
			messagelist = logentry.getElementsByTagName("msg")
			for messagenode in messagelist:
				messagetext=getNodeText(messagenode.childNodes)
				#log.debug('Checking if revision: ' + revision + ' is in ' + str(custom_revisions))
				try:
					index = custom_revisions.index(int(revision))
					custom_revisions.pop(index)
					pos = messagetext.find('Jira#: ')
					if pos > 0:
						issuekey = messagetext[pos + len('Jira#: '):]
					else: 
						issuekey = no_issue
					add_revision_for_issuekey(package_revisions, issuekey, revision)
				except:
					for issuekey in issuekeys:
						if messagetext.find('Jira#: '+issuekey)>0:
							add_revision_for_issuekey(package_revisions, issuekey, revision)
							found_issues.add(issuekey)

	log.debug('Delivering the revisions:' + str(package_revisions))

	issues_found = []
	issues_not_found = []

	for issuekey in issuekeys:
		if issuekey in found_issues:
			issues_found.append(issuekey)
		else:
			issues_not_found.append(issuekey)

	return package_revisions, issues_found, issues_not_found


def add_path(revision, action, path, paths): 
	if paths == None: paths = {}

	relativepath = path[len(release_svn_url)+1:]

	try: 
		if paths[relativepath]:
			#paths.get(relativepath).append(revision)
			paths.get(relativepath).append([revision,action])
	except KeyError:
		#paths[relativepath]=[revision]
		paths[relativepath]=[[revision,action]]
	return paths 

def get_paths_from_svn(package_revisions): 
	paths = None
	package_summary_filename = package_version + '.txt'
	package_summary = open(os.path.join(package_specifications, package_summary_filename), mode='wb+')
	package_summary.write('package_version=' + package_version + '\n')
	package_summary.write('status=lukket\n') #TODO Hard-coded status/message
	package_summary.write('tidspunkt=' + datetime.date.today().strftime('%d.%m.%Y') + '\n')
	package_summary.write('level=' + 'STI' + '\n') #TODO Hard-coded level STI/STL/QA
	
	for issue_key in package_revisions:
		package_summary.write('[' + issue_key + ']'+ '\n')
		revisions = package_revisions[issue_key]
		for revision in revisions: 
			package_summary.write('    svn#' + revision + '\n')
			previous_revision = str(int(revision)-1)
			get_revision_paths_query = 'svn diff -r %s:%s --summarize --xml %s' % (previous_revision, revision, release_svn_url)
			f=os.popen(get_revision_paths_query)
			revision_paths=f.read()
			dom = minidom.parseString(revision_paths) 
			path_nodes = dom.getElementsByTagName("path")
			for path_node in path_nodes:
				file_path = getNodeText(path_node.childNodes)
				package_summary.write('        ' + file_path[len(release_svn_url)+1:] + '\n')
				action = path_node.attributes['item'].value
				paths = add_path(revision, action, file_path, paths)

	package_summary.close()

	listed_revisions = set() 
	count = 1
	if paths:
		log.info('Mapping the following files: ')
		for path in paths:
			revision_infos = paths[path]
			log.info(str(count) + " - " + str(revision_infos) +  " : " +  path)
			count = count + 1
			for revision_info in revision_infos: 
				listed_revisions.add(revision_info[0])
		log.info(' ')
	else: 
		log.warn('There is no path found for this package. Stopping the application.')
		sys.exit(1)
	
	log.info(eye_catcher + 'Delivered Revisions (total list to be published):\n' + list2sorted_str(list(listed_revisions)) + eye_catcher_end)

	return paths 

def process_paths_to_issues(paths_to_issues): 
	"""
	Process the revisions in order to find the most relevant conclusion about each path. 
	
	For example: check whether a file has been deleted after having been added. 

	paths_to_issues -- For each path, a list of pairs with revision and operation type. 

	Return paths_to_issues processed for each path as a list with the most relevant pair with revision and operation type.
	"""
	processed_paths_to_issues = {}
	for path in paths_to_issues: 
		sorted_revisions = sorted(paths_to_issues[path], key=lambda revision_pair: revision_pair[0])
		last_revision_pair = sorted_revisions[-1]
		operation_type = last_revision_pair[1] # 'added', 'modified', 'deleted'
		if operation_type != 'deleted':
			processed_paths_to_issues[path] = [last_revision_pair]

	return processed_paths_to_issues

def map_actions(paths):
	if paths: 
		log.info(eye_catcher + 'Comments about the package:')
		for path in paths:
			dir = os.path.dirname(path)
			mapped = False
			while dir:
				try:
					actionmap = actions[dir]
					action = actionmap['action']
					params = actionmap
					params['revision'] = paths[path][0][0] # At that point, there is only one revision remaining for each path. 
					action(path, params)
					mapped = True 
					dir = None
				except KeyError: 
					dir = os.path.dirname(dir)

			if not mapped:
				#log.critical('The path ' +  path +  ' is not managed by the current builder configuration: you may have to add an action to the builder to manage this file type.')
				log.info('The path ' +  path +  ' must be managed manually.')
		log.info(eye_catcher_end)

def setup_logging(level=logging.INFO):
	global log 
	log = logging.getLogger('build_package_logging')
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

	# create file handler which logs even debug messages
	log_file_path= sys.argv[0] + '.log'
	fh = logging.FileHandler(log_file_path)
	fh.setLevel(level)
	fh.setFormatter(file_formatter)
	log.addHandler(fh)


def print_usage():
	print('\n' + sys.argv[0] + ' [--version] [-h | --help] [--demo | demotype=<s | small | m | medium>] [-v | --verbose | --debug] [-l | --show-console-level]')
	print('')
	print('DESCRIPTION')
	print('       Builds delivery package: ')
	print('            - Gets issues from Jira ')
	print('            - Finds relevant commit ')
	print('            - Maps files to a delivery template (with possibly hard-coded filenames), based on the file\'s context and extension')
	print('            - Exports the delivery structure to a directory')
	print('')
	print('OPTIONS')
	print('       --version')
	print('           Print the version of this utility.')
	print('       -h, --help')
	print('           Print this help and stop.')
	print('       --demo | demotype=<size>')
	print('           Run a demo.')
	print('           For demotype size = s | small | m | medium.')
	print('       -v, --verbose --debug')
	print('           Print many interesting messages.')
	print('       --show-console-level')
	print('           Print logging level in the console.')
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
	global debug_mode
	global demo_mode
	global show_console_level

	debug_mode = False
	demo_mode = demo_mode_none 
	show_console_level = False 

	try:
		opts, args = getopt.getopt(sys.argv[1:], 'hlv', ['version', 'help', 'debug', 'verbose', 'demo', 'demotype=', 'show-console-level'])
	except getopt.GetoptError as err:
	    # print help information and exit:
	    print (str(err)) # will print something like "option -a not recognized"
	    sys.exit(2)

	for o, a in opts:
	    if o in ('-h', '--help'):
		print_usage()
		sys.exit(0)
	    elif o  in ('--demotype'):
		if a in ('s','small'):
			demo_mode = demo_mode_small
		elif a in ('m','medium'):
			demo_mode = demo_mode_medium
		else: 
			print('Unhandled demo option: ' + a)
			print('Please check usage with:')
			print('python ' + sys.argv[0] + ' --help')
			sys.exit(1)	    	
	    elif o  in ('--demo'):
		demo_mode = demo_mode_medium
	    elif o  in ('-v', '--verbose', '--debug'):
		debug_mode = True
	    elif o  in ('--version'):
		print ('Version = ', version)
		sys.exit(0)	    	
	    elif o  in ('-l', '--show-console-level'):
		show_console_level = True
	    else:
		print_usage()
		print('Unhandled option: ' + o)
		print('Please check usage with:')
		print('python ' + sys.argv[0] + ' --help')
		sys.exit(1)	    	

def mkdirs(dir_path):
	try: 
		os.mkdirs(dir_path)
	except: 
		pass

def post_build_clean(export_dir):
	log.info('Cleaning the export directory for delivery ' + export_dir)

	# Cleaning processbase
	loadprocessbase_src = os.path.join(export_dir, 'database/unix/u1/oracle/beansdata/processbase/loadprocessbase.sql')
	if os.path.isfile(loadprocessbase_src): 
		log.info('    Cleaning database/unix/u1/oracle/beansdata/processbase')
		loadprocessbase_dst = os.path.join(export_dir, 'database/script/loadprocessbase.sql')
		mkdirs(os.path.join(export_dir,'database/script'))
		log.info('    Moving ' + loadprocessbase_src)
		log.info('    to ' + loadprocessbase_dst)
		os.rename(loadprocessbase_src,loadprocessbase_dst)
		try:
			os.remove(os.path.join(export_dir, 'database/unix/u1/oracle/beansdata/processbase', 'process.txt'))
		except: 
			pass
		os.warn('    Please add the file ProcessLibrary.xml with its loadprocesslib.sql.')

	# Cleaning top directory
	try: 
		load_database = os.path.join(export_dir, 'database/load_database.txt')
		os.remove(load_database)
		log.info('    Removed ' + load_database)
	except: 
		pass



def main():

	global release_svn_url
	global export_path
	global export_tmp
	global exported_revisions

	export_tmp = os.path.join(export_path, 'export_tmp') 

	setup_options()

	if debug_mode: 
		setup_logging(level=logging.DEBUG)
	else: 
		setup_logging(level=logging.INFO)




# Removed this code, since we are now creating a sub-directory for each package build.  
#	try:
#		log.info('Removing the directory: ' + export_path) 
#		shutil.rmtree(export_path)
#	except: 
#		pass


	#=======================================================================================================================
	# Parameters
	#=======================================================================================================================


	"""
	TODO
	if len(sys.argv)>3: 
		username=sys.argv[2]
		password=sys.argv[3]
	else:
		#username=None
		username=getpass.getuser()
		if DEV:
			print("Username:"+username)
		#password=None
		password=getpass.getpass()
	"""



	#=======================================================================================================================
	# Main
	#=======================================================================================================================
	log.info('======================================================================================================================')
	log.info('Running Package Builder version %s to build the delivery %s' % (version, package_version))
	log.info('Subversion URL: %s' % (release_svn_url))

	log.info('Starting delivery...')

	"""
	Issues from Jira
	"""
	if get_from_jira:
		issuekeys = get_issues_to_be_packed_from_jira()
	else:
		issuekeys = []

	issuekeys = issuekeys + custom_jira_issues

	if custom_jira_issues != []: 
		#log.info(eye_catcher + 'Delivering the issues: ' + list2sorted_str(custom_jira_issues) + eye_catcher_end)
		log.info('\nCustom issues (subset of the delivered issues):\n' + list2sorted_str(custom_jira_issues)+'\n')

	if custom_revisions != []: 
		#log.info(eye_catcher+'Delivering the custom revisions (subset of the delivered revisions): '+list2sorted_str(custom_revisions)+eye_catcher_end)
		log.info('\nCustom revisions (subset of the delivered revisions):\n' + list2sorted_str(custom_revisions)+'\n')

	"""
	Fetch commits from Subversion 
	"""
	package_revisions, issues_found, issues_not_found = get_issuekeys_revisions_from_svn(issuekeys) # Appending the custom revisions too. 
	log.debug(package_revisions)
	if len(package_revisions) == 0:
		error_found = False
		log.info('No revision to be packaged.')
		if len(custom_revisions) > 0:
			log.error('The following revisions can not be found ' + msg_wrong_context + ': ' + str(custom_revisions))
			error_found = True
		if len(custom_jira_issues) > 0:
			log.warn('The following issues cannot be found ' + msg_wrong_context + ': ' + str(custom_jira_issues)) 
			error_found = True
		elif get_from_jira: 
			log.info('No issues found in Jira ' + msg_wrong_context + '.') 

		log.info('Stopping the application.')
		if error_found:
			sys.exit(1)
		else:
			sys.exit(0)
	else:
		if issues_not_found == []:
			log.info(eye_catcher + 'Delivering the issues: ' + list2sorted_str(issuekeys) + eye_catcher_end)
		else:
			log.info(eye_catcher + 'Delivering the issues (found in this context): ' + list2sorted_str(issues_found))
			log.info('Delivering the issues (including issues not found in this context):\n' + list2sorted_str(issuekeys) + eye_catcher_end)
		show_issue_info(issues_found)

	#else: 
	#	#log.info('Issue keys in this package: ' + str(issuekeys))
	#	if len(custom_revisions) > 0:
	#		log.error('The following revisions can not be found: ' + str(custom_revisions))
	#		sys.exit(1)
	#	log.debug('package_revisions = ' + str(package_revisions))

	paths_to_issues = get_paths_from_svn(package_revisions) 
	log.debug('paths_to_issues = ' + str(paths_to_issues))

	processed_paths_to_issues = process_paths_to_issues(paths_to_issues) 	
	log.debug('processed_paths_to_issues = ' + str(processed_paths_to_issues))

	"""
	Mapping to directory structure
	"""
	mapping.configure_mapping(os.path.join(package_config_dir, file_structure_template), log)

	mapping.prepare_main_mapping()
	log.debug('Package definition:' + str(mapping.mapping))
        
	exported_revisions = set()
	#map_actions(paths_to_issues)
	map_actions(processed_paths_to_issues)


	push_includes()

	log.debug('Package to be exported:' + str(mapping.mapping))

	"""
	Perform the export to package directory
	""" 
	#export_dir = '/cygdrive/c/dev/builderexport'
	export_dir = '/drives/C/dev/builderexport' # Running on MobaXterm

	current_time = datetime.datetime.now()
	time_stamp = current_time.strftime('%Y%m%d%H%M%S')
	top_export_dir = os.path.join(export_dir,time_stamp)
	log.debug('Exporting to top dir:' + top_export_dir)

	mapping.main_export_package(top_export_dir, templates, template_values, top_export_dir, exported_revisions)
	log.info('List of revisions actually exported to package (subset of Delivered Revisions):\n' + list2sorted_str(list(exported_revisions))+'\n')

	#post_build_clean(top_export_dir)

	if issues_not_found != []:
		log.info(eye_catcher + 'The following issues has not been found \n' + msg_wrong_context + ':\n' + list2sorted_str(issues_not_found)+eye_catcher_end)
	if custom_revisions != []:
		log.info(eye_catcher + 'The following custom revisions has not been found \n' + msg_wrong_context + ':\n' + list2sorted_str(custom_revisions)+eye_catcher_end)

	if mapping.check_package_validity(): 
	    log.debug('The package definition has been checked and seems to be correct. ')
	else:
	    log.debug('The package definition has errors. ')

	log.info('The current export directory is:' + top_export_dir)

	try: 
		shutil.rmtree(export_tmp)
		#log.info('Removed the temporary contents: ' + export_tmp)
	except: 
		pass


	log.info("All export done.")

if __name__ == "__main__":
    main()

