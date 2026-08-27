"""
mapping.py

Maps pushed files onto the JSON delivery-structure template, and exports
the resulting package to disk.

Ported to Python 3 / Windows:
  - tab/space indentation made consistent
  - os.popen('svn export ...') -> svn_client.export() (subprocess-based)
  - os.path.join(<svn url>, ...) -> svn_client.url_join() where an SVN URL
    is being built (os.path.join() inserts '\\' on Windows, which corrupts
    an https:// URL)
  - container/template files are read/written as text (latin-1, byte
    preserving) instead of opened in binary mode and string-mangled
  - the trailing `os.popen('unix2dos ...')` call is gone: the container
    file is opened with newline='\r\n', so every line written to it is
    automatically translated to CRLF -- no external tool needed
  - a missing `exported_revisions` argument in the container-at-top-level
    recursion branch of export_package() (a bug in the original) is fixed
"""

import sys
import os
import json
import shutil
import fnmatch
import re

import svn_client
from build_delivery_package_config import *
package_config_dir

TEXT_ENCODING = 'latin-1'

mapping = []
template_values = {'package_version': 'HLz-13xy'}


def ext(filename):
    return filename[filename.find('.'):].lower()


def is_abstract_name(name):
    return name[0] == '<' and name[-1] == '>'


def get_filtered_filename(filename):
    if is_abstract_name(filename):
        res = filename[1:-1]
    else:
        res = filename
    if res is None:
        log.critical('Abstract name ' + filename + ' is filtered to None.')
        sys.exit(1)
    return res


def push_file(filename, origin_path_svnurl, context, mapping, is_include, revision=-1, relative_path='.'):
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
    log.debug('    local_relative_path:' + local_relative_path)

    # Browse/Check children nodes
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

        # Check for filename match
        # CAUTION: this functionality is disabled to allow the json structure to map RTF files that may have similar names in different context.
        if childnode_name.lower() == filename.lower() and childnode_relative_path[0] == '/':  # ATTENTION! Only designed for the '/'-style relative paths used in the JSON templates
            childnode[2] = origin_path_svnurl
            if is_include:
                log.debug('        is_include')
                childnode[3] = 3  # This is a template file that will be included in the container
            else:
                log.debug('        not(is_include)')
                childnode[3] = 2
            mapped = True
            break

        # Check for wildcard match
        if childnode_name.find('<') > -1:
            childnode_context = childnode_name[1:childnode_name.find('>')]

            # Check if found match
            if context == childnode_context and ext(filename) == ext(childnode_name):
                index = nodes.index(childnode)
                log.debug('         Inserting node: [%s, %s, %s, %d, %s]' % (filename, local_path, origin_path_svnurl, 2, revision))
                nodes.insert(index, [filename, local_path, origin_path_svnurl, 2, revision])
                mapped = True
                break

    # Recurse
    log.debug('        Recurse on nodes: ' + str(nodes))
    if not mapped and (type(nodes) == list):
        for childnode in nodes:
            if type(childnode[2]) == list:
                mapped = push_file(filename, origin_path_svnurl, context, childnode, is_include, revision, local_relative_path)
            if mapped:
                break

    # Tag this node in use
    if mapped:
        mapping[3] = 1

    return mapped


def main_export_package(export_dir, templates, template_values, top_dir, exported_revisions):
    log.debug('main_export_package(), with the following mapping:' + str(mapping))
    export_package(mapping, export_dir, templates, template_values, top_dir, exported_revisions)


def get_container_templates(path, templates, level):
    log.debug('Get container templates for ' + path)
    """
    level = container | files
    """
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
            index = index + 1

    if container_templates is None:
        log.critical('    No templates found for the container path: ' + str(path))
        log.debug('   path:' + path)
        log.debug('   templates:' + str(templates))
        log.debug('   level:' + level)
        sys.exit(1)

    return container_templates


def apply_template_values(line, template_path, original_template_values, filename=''):
    """
    Example of template_values = {'package_version': 'HL4-13XW'}
    """
    log.debug('apply_template_values(): ')
    log.debug('    line: ' + line)
    log.debug('    template_path: ' + template_path)
    log.debug('    original_template_values: ' + str(original_template_values))
    log.debug('    filename: ' + filename)

    if filename != '':
        template_values = original_template_values.copy()
        template_values['file'] = filename
        pos_ext = filename.find('.')
        if pos_ext > 0:  # the filename should contain at least one character before the extension.
            template_values['file-without-extension'] = filename[0:pos_ext]
        log.debug('    local template_values: ' + str(template_values))
    else:
        template_values = original_template_values.copy()

    original_line = line

    # Line endings are handled on write (the container file is opened with
    # newline='\r\n'), so we only need to strip stray '\r' here.
    line = line.replace('\r', '')

    openchar = line.find('<')
    closechar = line.find('>')

    if openchar > -1 and closechar > openchar:
        value_str = line[openchar + 1:closechar]
        if value_str == 'files':
            line = '<files>'
        else:
            try:
                value = template_values[value_str]
                line = line[:openchar] + value + line[closechar + 1:]
            except KeyError:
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

    log.debug('Exporting ' + node_name + ' with relative path [' + relative_path + '] ')

    if node_type == 1:  # Container
        nodes = node[2]

        if relative_path == '.':
            filename = get_filtered_filename(node_name)
            log.debug('filename=' + filename)
            debug_text = "Creating:" + filename + ' in ' + export_dir + ' (relative_path=.)'
            log.debug(debug_text)
            os.makedirs(export_dir, exist_ok=True)
            container_dir = export_dir
        else:
            filename = get_filtered_filename(node_name)
            log.debug('filename=' + filename)
            debug_text = "Creating:" + filename + ' in ' + os.path.join(export_dir, relative_path)
            log.debug(debug_text)
            os.makedirs(os.path.join(export_dir, relative_path), exist_ok=True)
            container_dir = os.path.join(export_dir, relative_path)

        container_file_path = os.path.join(container_dir, filename)
        log.debug('   container_file_path = [' + container_file_path + '] ')

        # newline='\r\n' translates every '\n' written below into CRLF --
        # this replaces the old `os.popen('unix2dos ...')` post-processing step.
        container_file = open(container_file_path, mode='w', encoding=TEXT_ENCODING, newline='\r\n')
        log.debug('container_file_path:' + container_file_path)
        container_templates = get_container_templates(container_file_path, templates, 'container')
        log.debug('container_templates:' + str(container_templates))
        body_template_path = os.path.join(package_config_dir, container_templates['body'])
        with open(body_template_path, mode='r', encoding=TEXT_ENCODING) as body_template:
            bodyline = True
            while bodyline:
                bodyline = body_template.readline()
                bodyline = apply_template_values(bodyline, body_template_path, template_values, filename)
                if bodyline != '<files>':
                    container_file.write(bodyline)
                else:
                    # Browse/Check children nodes
                    for childnode in nodes:
                        childnode_type = childnode[3]

                        if childnode_type == 1 or childnode_type == 2:
                            childnode_name = get_filtered_filename(childnode[0])
                            log.debug("> @" + childnode_name)

                            log.debug('      childnode = ' + childnode_name + ' type [' + str(childnode_type) + ']  ')

                            # get the correct children container template
                            children_file_path = os.path.join(container_dir, childnode_name)
                            log.debug('    children_file_path=' + children_file_path)
                            children_templates = get_container_templates(children_file_path, container_templates['files'], 'files')
                            log.debug('    children_templates=' + str(children_templates))
                            children_template_path = os.path.join(package_config_dir, children_templates[1])
                            log.debug('    children_template_path=' + children_template_path)

                            with open(children_template_path, mode='r', encoding=TEXT_ENCODING) as children_template:
                                line = True
                                while line:
                                    line = children_template.readline()
                                    line = apply_template_values(line, children_template_path, template_values, childnode_name)
                                    container_file.write(line)

                            if childnode_type == 2:  # Fetch a file
                                childnode_name = childnode[0]
                                childnode_relative_path = childnode[1]
                                debug_text = "   Exporting: " + childnode_name
                                log.debug(debug_text)
                                origin = childnode[2]
                                if origin[0:6] == 'https:':
                                    svn_url = origin
                                    full_export_path = os.path.join(top_dir, childnode_relative_path, childnode_name)
                                    os.makedirs(os.path.dirname(full_export_path), exist_ok=True)
                                    revision = childnode[4]
                                    svn_client.export(svn_url, full_export_path, revision=revision)
                                    exported_revisions.add(revision)
                                    if not os.path.isfile(full_export_path):
                                        log.error('Revision ' + str(revision) + ' of ' + svn_url + ' could not be exported to ' + full_export_path)
                                else:
                                    full_export_path = os.path.join(export_dir, relative_path, childnode_name)
                                    debug_text = "Copy file " + childnode_name + ' (dir:' + export_dir + ') full_path:' + full_export_path
                                    log.debug(debug_text)
                                    os.makedirs(os.path.dirname(full_export_path), exist_ok=True)
                                    shutil.copyfile(os.path.join(origin, childnode_name), full_export_path)
                                    log.debug('         copyfile to ' + full_export_path + ' from [' + origin + '][' + childnode_name + ']  ')

                            elif childnode_type == 3:  # Fetch contents to be included in the container
                                childnode_name = childnode[0]
                                debug_text = "> @" + childnode_name
                                log.debug(debug_text)
                                origin = childnode[2]

                                full_export_path = os.path.join(export_dir, childnode_name)
                                log.debug("Copy contents " + childnode_name + ' dir:' + export_dir + ' full:' + full_export_path)

                                template_path = os.path.join(origin, childnode_name)
                                log.debug('Using include file:' + template_path)
                                with open(template_path, mode='r', encoding=TEXT_ENCODING) as template_file:
                                    line = True
                                    while line:
                                        line = template_file.readline()
                                        line = apply_template_values(line, template_path, template_values)
                                        container_file.write(line)

        container_file.close()

        # Recurse containers
        for childnode in nodes:
            childnode_type = childnode[3]
            if childnode_type == 1:
                if relative_path == '.':
                    export_package(childnode, export_dir, templates, template_values, top_dir, exported_revisions)
                else:
                    export_package(childnode, os.path.join(export_dir, relative_path), templates, template_values, top_dir, exported_revisions)


def prepare_main_mapping():
    prepare_mapping(mapping)


def prepare_mapping(mapping):
    """
    Adding default node info "not in use" where 0 is "not in use" and 1 is in "in use" (while 2 is leaf).
    """
    log.debug('Preparing node:' + mapping[0])
    if mapping[0].find('.') > -1 and mapping[0][0] != '<':  # Set mark Customized Leaf (file to be found among pushed files).
        mapping.append(-1)
    else:
        mapping.append(0)

    nodes = mapping[2]
    for node in nodes:
        prepare_mapping(node)


msg_missing_commit = ' is defined in the package template, but has not been committed for this package.'


def check_package_validity():
    return check_node_validity(mapping)


def check_node_validity(node):
    is_correct = True
    node_name = node[0]
    node_type = node[3]
    if node_type == -1:
        log.warning(node_name + msg_missing_commit)
        is_correct = False

    nodes = node[2]
    for childnode in nodes:
        childnode_name = childnode[0]
        childnode_type = childnode[3]
        if childnode_type == 0 or childnode_type == 1:
            child_is_correct = check_node_validity(childnode)
            if is_correct:
                is_correct = child_is_correct
        elif childnode_type == -1:
            log.warning(childnode_name + msg_missing_commit)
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
    with open(template_path, encoding=TEXT_ENCODING) as f:
        json_data = f.read()
    mapping = json.loads(json_data)
    log.debug('Loaded mapping from ' + template_path + ':' + str(mapping))
