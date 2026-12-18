# A thin wrapper for the Confluence XML-RPC API 
# if python 3, comment in the _mydumps 

# Usage:

# serveruri = 'http://confluence.adeo.no/'
# server = ConfluenceServer(serveruri)
# server.login(username, password)
# server.getPage(...)
# server.storePage(...)
# server.logout()

# Author: Kenneth Pedersen, 17.06.09
from xmlrpclib import Server # python <2.6
#import xmlrpc.client # python 3
#import urllib.parse
import urllib #python <2.6
import re

class InvalidLoginError(IOError): pass
	

# Patch the xmlrpc.client library to fix an encoding bug
# Python v3 specific
## _dumps = xmlrpc.client.dumps
## def _mydumps(*args,<**kwargs):
## 	encoding = kwargs.get('encoding', None)
## 	if encoding is None: encoding = 'utf-8'
## 	d = _dumps(*args, **kwargs)
## 	return d.encode(encoding)
## xmlrpc.client.dumps = _mydumps
	
class ConfluenceServer:
	STORAGEFORMAT_NATIVE = 'NATIVE'
	STORAGEFORMAT_WIKI = 'WIKI'
	STORAGEFORMAT_XHTML = 'XHTML'
	
	# Creates a new instance. Uri is to the root of the confluence install,
	# The method automatically adds the path to the XMLRPC handler ('/rpc/xmlrpc')
	def __init__(self, uri):
		self.uri = uri + '/rpc/xmlrpc'
		#self.proxy = xmlrpc.client.ServerProxy(self.uri) #python v3
		self.proxy = Server(self.uri) #python <2.6
		self.token = ''
	
	# Login using the given username and password. The returned authentication token
	# is stored in this object and used automatically on method calls
	def login(self, username, password):
		self.token = self.proxy.confluence1.login(username, password)
		self.serverInfo = self.proxy.confluence1.getServerInfo(self.token)
	
	# Log out the current user, clearing the authentication token
	def logout(self):
		self.proxy.confluence1.logout(self.token)
		self.token = ''
	
	# Perform a method call. All methods that are not explicitly defined in this class
	# are called as XMLRPC methods on the confluence server
	def __getattr__(self, attr):
		def _funccall(*args, **kwargs):
			return self._call(attr, *args, **kwargs)
		
		return _funccall
	
	def storePage(self, *args, **kwargs):
		kwargs['readcall'] = False
		return self._call('storePage', *args, **kwargs)
	
	# Performs a getPage using the complete URI, which is parsed to find space and page title
	# NOTE: the method assumes that the host passed in as part of the uri points to the
	# current confluence server - this is not checked!
	def getPageByUri(self, uri, storageformat):
		pageinfo = self.parsePageUri(uri)
		return self.getPage(pageinfo['space'], pageinfo['pagetitle'], storageformat)
		
	def _call(self, method, *args, **kwargs):
		apiversion = kwargs.get('apiversion', None)
		storageformat = kwargs.get('storageformat', None)
		readcall = kwargs.get('readcall', True)
		if apiversion is None and storageformat is not None:
			if storageformat == self.STORAGEFORMAT_NATIVE:
				if int(self.serverInfo['majorVersion']) < 4:
					apiversion = 1
				else:
					apiversion = 2
			elif storageformat == self.STORAGEFORMAT_WIKI:
				if int(self.serverInfo['majorVersion']) >= 4 and readcall:
					raise RuntimeError, "Retrieval of WIKI storage format is not supported on Confluence 4.0 +"
				else:
					apiversion = 1
			elif storageformat == self.STORAGEFORMAT_XHTML:
				if int(self.serverInfo['majorVersion']) < 4:
					raise RuntimeError, "XHTML storage format is not supported on Confluence < 4.0"
				else:
					apiversion = 2
		if apiversion is None: apiversion = 1
		return getattr(self.proxy, 'confluence%d.%s' % (apiversion, method))(self.token, *args)					
		
	# Parses a confluence page URI and returns an object containing the 
	# URI to the server root, the space and the page title.
	#@staticmethod
	def parsePageUri(uri):
		matches = re.match('(.+)/display/([^/]*)/?(.*)', uri)
		if not matches:
			raise ValueError("Not a valid confluence page URI")		
		matches = matches.groups()
		pageinfo = {}
		pageinfo['serveruri'] = matches[0]
		pageinfo['space'] = matches[1] or None
		#pageinfo['pagetitle'] = urllib.parse.unquote_plus(matches[2]) or None # python 3
		pageinfo['pagetitle'] = urllib.unquote_plus(matches[2]) or None #python <2.6
		return pageinfo
	parsePageUri = staticmethod(parsePageUri)

	# Creates a server instance from a page URI
	#@staticmethod
	def createFromPageUri(uri):
		return ConfluenceServer(ConfluenceServer.parsePageUri(uri)['serveruri'])
	createFromPageUri = staticmethod(createFromPageUri)
