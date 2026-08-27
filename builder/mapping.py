from __future__ import print_function

import sys
import os
import json
import shutil
import codecs
import logging 
import fnmatch 
import re 

from build_delivery_package_config import *
package_config_dir

mapping = []
template_values = {'package_version':'HLz-13xy'}

def ext(filename):
    return filename[filename.find('.'):].lower()
   
def is_abstract_name(name):
	return name[0] == '<' and name[-1] == '>'

def get_filtered_filename(filename): 
	if is_abstract_name(filename): 
		res = filename[1:-1]
	else:
		res = filename
	if res == None:
		log.critical('Abstract name ' + filename + ' is filtered to None.')
		sys.exit(1)
	return res 

def push_file(filename, origin_path_svnurl, context, mapping, is_include, revision=-1, relative_path = '.'):
    """
    Returning True if done.
    """
    log.debug('Pushing: ' + filename + ' in context ' + context)
    mapped = False
    nodes = mapping[2]
    parent_relative_path = mapping[1]
    if parent_relative_path == '.':
         local_relative_path = relative_path
    else:
         local_relative_path = os.path.join(relative_path, parent_relative_path)
    #mapping[1] = local_relative_path
    log.debug('    local_relative_path:' + local_relative_path)

    #Browse/Check children nodes
    for childnode in nodes:
	log.debug('    childnode: ' + str(childnode))
        childnode_name = childnode[0]
	childnode_relative_path = childnode[1] 
	if childnode_relative_path == '.': 
		local_path = local_relative_path
	else:
		local_path = os.path.join(local_relative_path, childnode_relative_path)

	log.debug('        local_path:' + local_path)
	log.debug('        Pushing ' + str(origin_path_svnurl) + ' to childnode:' + str(childnode_name))

        #Check for filename match
	# CAUTION: this functionality is disabled to allow the json structure to map RTF files that may have similar names in different context. 
	if childnode_name.lower() == filename.lower() and childnode_relative_path[0] == '/': # ATTENTION! Only designed for linux, not for DOS
            childnode[2] = origin_path_svnurl
	    if is_include:
	            log.debug('        is_include'  )
	            childnode[3] = 3 #This is a template file that will be included in the container
	    else:
	            log.debug('        not(is_include)'  )
	            childnode[3] = 2
            mapped = True
            break
            
        #Check for wildcard match
        if childnode_name.find('<') > -1:
            childnode_context = childnode_name[1:childnode_name.find('>')]

	    # Check if found match
            if context == childnode_context and ext(filename) == ext(childnode_name):
                    index = nodes.index(childnode)
		    #nodes.insert(index, [filename, '.', origin_path_svnurl, 2, revision])
		    log.debug('         Inserting node: [%s, %s, %s, %d, %s]' % (filename, local_path, origin_path_svnurl, 2, revision))
		    nodes.insert(index, [filename, local_path, origin_path_svnurl, 2, revision])
                    mapped = True    
                    break           

    #Recurse     
    log.debug('        Recurse on nodes: ' + str(nodes))
    if not mapped and (type(nodes) == list): 
        for childnode in nodes:
	    #mapped = push_file(filename, origin_path_svnurl, context, childnode, is_include, revision)
	    if type(childnode[2]) == list:
                mapped = push_file(filename, origin_path_svnurl, context, childnode, is_include, revision, local_relative_path)
            if mapped: break
    
    #Tag this node in use
    if mapped:
        mapping[3] = 1
       
    return mapped
    

def main_export_package(export_dir, templates, template_values, top_dir, exported_revisions):
	log.debug('main_export_package(), with the following mapping:' + str(mapping))
	export_package(mapping, export_dir, templates, template_values, top_dir, exported_revisions)
    
def virtual_export_package(node, export_dir):
    node_name = node[0]
    relative_path = node[1]
    node_type = node[3]
    
    if node_type == 2:#Leaf
	debug_text = "Exporting:" + node_name
        log.debug(debug_text)
    #elif node_type == -1:#Customized but not pushed in this package
    #    error_text = "ERROR:" + node_name + ' is not committed for this package'
    #    log.error(error_text)
    elif node_type == 1:#Container 
        nodes = node[2]

	
        if relative_path == '.': 
		debug_text = "Creating:" + node_name + '.sql in ' + export_dir
		log.debug(debug_text)        
        else: 
		debug_text = "Creating:" + node_name + '.sql in ' + os.path.join(export_dir, relative_path)
        	log.debug(debug_text)        
        #Browse/Check children nodes
        for childnode in nodes:
            childnode_name = childnode[0]
            childnode_type = childnode[3]
            
            if childnode_type == 1: 
		debug_text = "> @" + childnode_name + '.sql'
                log.debug(debug_text)
            elif childnode_type == 2: 
		debug_text = "> @" + childnode_name
                log.debug(debug_text)
        
        #Recurse containers 
        for childnode in nodes:
            childnode_type = childnode[3]
            if childnode_type == 1:
                if relative_path == '.': 
                    virtual_export_package(childnode, export_dir)
                else: 
                    virtual_export_package(childnode, os.path.join(export_dir, relative_path))
            

def get_container_templates(path, templates, level): 
	log.debug('Get container templates for ' + path)
	'''
	level = container | files
	'''
	if level != 'container' and level != 'files':
		log.critical('get_container_templates() was call with a wrong level: ' + str(level) + '. Stopping the application.')
		sys.exit(1)
	index = 0
	count = len(templates)
	container_templates = None 
	while index < count:
		item = templates[index]
		if level == 'container': 
			log.debug('    checking container template:' + item['container'])
			regex = fnmatch.translate(item['container'])
		elif level == 'files':
			log.debug('    item: ' + str(item))
			match_str = item[0]
			log.debug('    regex: ' + str(match_str))
			regex = fnmatch.translate(match_str)

		reobj = re.compile(regex)
		if reobj.match(path):
			if level == 'container':
				container_templates = item
			elif level == 'files':
				container_templates = item
			index = count
			log.debug('    Found:' + str(item))
		else:
			index = index +1 

	if container_templates == None: 
		log.critical('    No templates found for the container path: ' + str(path))
		log.debug('   path:' + path)
		log.debug('   templates:' + str(templates))
		log.debug('   level:' + level)
		sys.exit(1)

	return container_templates

def apply_template_values(line, template_path, original_template_values, filename = ''):
	'''
	Example of template_values = {'package_version': 'HL4-13XW'}
	''' 
	log.debug('apply_template_values(): ')
	log.debug('    line: ' + line)
	log.debug('    template_path: ' + template_path)
	log.debug('    original_template_values: ' + str(original_template_values))
	log.debug('    filename: ' + filename)

	if filename != '': 
		template_values = original_template_values.copy()
		template_values['file'] = filename
		pos_ext = filename.find('.')
		if pos_ext > 0: # the filename should contain at least one character before the extension.
			template_values['file-without-extension'] = filename[0:pos_ext]
		log.debug('    local template_values: ' + str(template_values))
	else:
		template_values = original_template_values.copy()


	# Put the correct line end for Linux
	#container_file.write(line.replace("\r","").replace("\n",""))
	original_line = line

	# Manage line-endings: using linux since running on linux. 
	line = line.replace('\r','')
	#line = line.replace('\f','\r\f') this conversion does not work running on linux platform

	openchar = line.find('<')
	closechar = line.find('>')

	#log.debug('<' + str(openchar) + ' >' + str(closechar))
	if openchar > -1 and closechar > openchar:
		#log.debug('   Found replace')
		value_str = line[openchar+1:closechar]
		#log.debug('   Value:' + value_str)
		if value_str == 'files':
			line = '<files>'
		else:
			try:
				value = template_values[value_str]
				line = line[:openchar] + value + line[closechar+1:]
			except:
				line = original_line
				log.debug('Template values:' + str(template_values))
				if value_str == 'file':
					log.critical('No value for <file> has been provided to apply_template_values() \nfor the path: ' + template_path 
							+ '\nStopping the application.')
					sys.exit(1)
				else:
					log.error('There is no value provided for ' + value_str + ' in the template ' + template_path)
	
	return line
	
def export_package(node, export_dir, templates, template_values, top_dir, exported_revisions):
    node_name = node[0]
    log.debug('Node name: ' + node_name)
    relative_path = node[1]
    node_type = node[3]
    
    #if node_type == 2:#Leaf
    #    debug_text = "Exporting:" + node_name
    #    log.debug(debug_text)

    #elif node_type == -1:#Customized but not pushed in this package
    #    error_text = "ERROR:" + node_name + ' is not committed for this package'
    #    log.error(error_text)

    #elif

    log.debug('Exporting ' + node_name + ' with relative path [' + relative_path +  '] ')

    if node_type == 1:#Container 
        nodes = node[2]

        if relative_path == '.': 
	    #filename = node_name + '.sql' 
	    filename = get_filtered_filename(node_name)
	    log.debug('filename=' + filename)
	    #debug_text = "Creating:" + node_name + '.sql in ' + export_dir + ' (relative_path=.)'
	    debug_text = "Creating:" + filename + ' in ' + export_dir + ' (relative_path=.)'
            log.debug(debug_text)
	    try:
		os.makedirs(export_dir)
	    except:
		pass
	    #container_file_path = os.path.join(export_dir, filename) 
	    container_dir = export_dir
        else: 
	    #filename = node_name + '.sql' 
	    filename = get_filtered_filename(node_name) 
	    log.debug('filename=' + filename)	   
	    #debug_text = "Creating:" + node_name + '.sql in ' + os.path.join(export_dir, relative_path) 
	    debug_text = "Creating:" + filename + ' in ' + os.path.join(export_dir, relative_path) 
            log.debug(debug_text)        
	    try:
		os.makedirs(os.path.join(export_dir, relative_path))
	    except:
		pass
	    #container_file_path = os.path.join(export_dir, relative_path, filename) 
	    container_dir = os.path.join(export_dir, relative_path)
	
	container_file_path = os.path.join(container_dir, filename)
	log.debug('   container_file_path = [' + container_file_path +  '] ')

	#container_file = open (container_file_path,'w+') 
	container_file = open (container_file_path, mode='wb+') 
	log.debug('container_file_path:'+container_file_path)	
	container_templates = get_container_templates(container_file_path, templates, 'container')
	log.debug('container_templates:'+str(container_templates))
	body_template_path = os.path.join(package_config_dir, container_templates['body'])
	body_template = open(body_template_path, mode='rb+')
	bodyline = True
	while bodyline: 
		bodyline = body_template.readline()
		bodyline = apply_template_values(bodyline, body_template_path, template_values, filename)
		if bodyline != '<files>':
			container_file.write(bodyline)
		else:	
			# Browse/Check children nodes
			for childnode in nodes:
			    #childnode_name = childnode[0] + '.sql'
			    childnode_type = childnode[3]
			    
			    if childnode_type == 1 or childnode_type == 2:
				#childnode_name = childnode[0] + '.sql'
				childnode_name = get_filtered_filename(childnode[0])
				#log.debug("> @" + childnode_name + '.sql')
				log.debug("> @" + childnode_name )

				log.debug('      childnode = ' + childnode_name + ' type [' + str(childnode_type) + ']  ')

				#get the correct children container template
				children_file_path = os.path.join(container_dir, childnode_name)
				log.debug('    children_file_path=' + children_file_path)
				children_templates = get_container_templates(children_file_path, container_templates['files'], 'files')
				log.debug('    children_templates=' + str(children_templates))
				children_template_path = os.path.join(package_config_dir, children_templates[1]) 
				log.debug('    children_template_path=' + children_template_path)
				children_template = open(children_template_path, mode='rb+')

				line = True
				while line: 
					line = children_template.readline()
					line = apply_template_values(line, children_template_path, template_values, childnode_name)
					container_file.write(line)

				children_template.close()

			        if childnode_type == 2: # Fetch a file 
				    childnode_name = childnode[0] 
				    childnode_relative_path = childnode[1] 
				    debug_text = "   Exporting: " + childnode_name
				    log.debug(debug_text)
				    origin = childnode[2]
				    if origin[0:6] == 'https:': 
					svn_url = origin
					#full_export_path = os.path.join(export_dir, childnode_name)
					full_export_path = os.path.join(top_dir, childnode_relative_path, childnode_name)
					try:
						os.makedirs(os.path.dirname(full_export_path))
					except:
						pass
					revision = childnode[4]
					if revision == -1:
						svn_export_string = "svn export %s %s " % (svn_url, full_export_path)
					else:
						svn_export_string = "svn export -r %s %s %s " % (revision, svn_url, full_export_path)
					os.popen(svn_export_string + ' 2>&1')
					exported_revisions.add(revision)
					if not(os.path.isfile(full_export_path)):
						log.error('Revision ' + revision + ' of ' + svn_url + ' could not be exported to ' + full_export_path)
				    else:
					full_export_path = os.path.join(export_dir, relative_path,  childnode_name)
					debug_text = "Copy file " + childnode_name + ' (dir:' + export_dir + ') full_path:' + full_export_path
					log.debug(debug_text)
					try:
						os.makedirs(os.path.dirname(full_export_path))
					except:
						pass
					shutil.copyfile(os.path.join(origin, childnode_name), full_export_path)
					log.debug('         copyfile to ' + full_export_path + ' from [' + origin + '][' + childnode_name + ']  ')

			    elif childnode_type == 3: # Fetch contents to be included in the container 
				childnode_name = childnode[0] 
				debug_text = "> @" + childnode_name
				log.debug(debug_text)
				origin = childnode[2]
				
				full_export_path = os.path.join(export_dir, childnode_name)
				log.debug("Copy contents " + childnode_name + ' dir:' + export_dir + ' full:' + full_export_path)
			
				template_path = os.path.join(origin,childnode_name)
				log.debug('Using include file:' + template_path)
				#template_file = codecs.open(os.path.join(origin,childnode_name), encoding='utf-8')
				template_file = open(template_path, mode='rb+')
				#container_file.write(template_file.read())
				line = True
				while line: 
					line = template_file.readline()
					line = apply_template_values(line, template_path, template_values)
					container_file.write(line)

				template_file.close()

	container_file.close()
	os.popen('unix2dos ' + str(container_file_path) + '>/dev/null 2>&1') # Use the Windows line-endings as the historical format

        # Recurse containers 
        for childnode in nodes:
            childnode_type = childnode[3]
            if childnode_type == 1:
                if relative_path == '.': 
                    export_package(childnode, export_dir, templates, template_values, top_dir)
                else: 
                    export_package(childnode, os.path.join(export_dir, relative_path), templates, template_values, top_dir, exported_revisions)


def prepare_main_mapping():
    #global mapping
    prepare_mapping(mapping) 

def prepare_mapping(mapping):
    """
    Adding default node info "not in use" where 0 is "not in use" and 1 is in "in use" (while 2 is leaf). 
    """
    log.debug('Preparing node:' + mapping[0])
    if mapping[0].find('.') > -1 and  mapping[0][0] != '<': #Set mark Customized Leaf (file to be found among pushed files). 
        mapping.append(-1)
    else: 
        mapping.append(0)
    
    nodes = mapping[2]
    for node in nodes: 
        prepare_mapping(node)

msg_missing_commit =  ' is defined in the package template, but has not been committed for this package.'
 
def check_package_validity():
	return check_node_validity(mapping)

def check_node_validity(node):
    is_correct = True
    node_name = node[0]
    node_type = node[3]
    if node_type == -1:
        log.warn(node_name + msg_missing_commit)
        is_correct = False
        
    nodes = node[2]
    for childnode in nodes:
        childnode_name = childnode[0]
        childnode_type = childnode[3]
        if childnode_type == 0 or childnode_type == 1: 
            child_is_correct = check_node_validity(childnode)
            if is_correct: 
                is_correct =  child_is_correct
        elif childnode_type == -1:
            log.warn(childnode_name + msg_missing_commit)
            is_correct = False
            
    return is_correct


def top_push_file(pushed_filename, origin_path_svnurl, context, is_include, revision=-1): 
	if not push_file(pushed_filename, origin_path_svnurl, context, mapping, is_include, revision): 
		logtxt = 'No mapping found for the file [' + context + '] ' + pushed_filename + '. Please check your delivery template.'
		log.critical(logtxt)


def configure_mapping(template_path, parentlog):
	global mapping
	global log
	log = parentlog
	json_data=open(template_path).read()
	mapping = json.loads(json_data)
	log.debug('Loaded mapping from ' + template_path + ':' + str(mapping))
	#return mapping 


def main():
	#global mapping
	#global template_values 

	export_dir = '.'
	#configure_mapping('/cygdrive/c/karol/builder/template-example.json')
	configure_mapping('/drives/c/dev/builder/template-example.json') # Running on MobaXterm

	"""
	Mapping tests
	"""
	prepare_main_mapping()
	debug_message = 'Package definition:' + str(mapping) + '\n'
	log.debug(debug_message)

	top_push_file('hjk.phd', 'http://voila', 'aol', False, revision=-1)
	top_push_file('v_sample.vw', 'http://voici', 'siamo', False, revision=-1)
	top_push_file('abc.pihd', 'http://voici', 'siamo', False, revision=-1)
	top_push_file('abc.phd', 'http://voici', 'siamo', False, revision=-1)
	top_push_file('another_example.vw', 'http://voila', 'siamo', False, revision=-1)
	
	debug_message = 'Virtual Package:' + str(mapping) + '\n'
	log.debug(debug_message)

	export_package(mapping, os.path.join(export_dir,'database'), templates, template_values)

	if check_package_validity(): 
	    log.info('The package definition has been checked and seems to be correct. ')
	else:
	    log.error('The package definition has errors. ')

	log.info('All mapping and export Done.')

if __name__ == '__main__':
	main()

