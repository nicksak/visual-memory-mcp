import base64
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import visual_memory as vm

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR1sAAAAASUVORK5CYII=')

class VisualMemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base/'screens'; self.root.mkdir()
        self.db = self.base/'index.sqlite3'
        self.a = self.root/'Athens hotel receipt.png'; self.a.write_bytes(PNG)
        self.b = self.root/'Mac MCP settings.png'; self.b.write_bytes(PNG)

    def scan(self, **kw):
        return vm.scan(self.root,self.db,**kw)

    def search(self, query='', **kw):
        with contextlib.closing(vm.connect(self.db, True)) as conn:
            return vm.query_images(conn,query,**kw)

    def test_search_and_incremental(self):
        self.assertEqual(self.scan()['added'],2)
        self.assertEqual(self.scan()['unchanged'],2)
        self.assertEqual(len(self.search('athens receipt')),1)
        self.assertEqual(self.search('athens mac'),[])
        self.assertEqual(self.search('" OR receipt'),[])
        self.a.unlink()
        self.assertEqual(self.scan()['removed'],1)
        self.assertEqual(self.search('athens'),[])

    def test_ocr_helper_and_updates(self):
        helper = self.base/'helper'
        helper.write_text('#!/bin/sh\nprintf "reservation confirmation 42"\n')
        helper.chmod(0o700)
        self.scan(helper=helper)
        self.assertEqual(len(self.search('confirmation 42')),2)
        self.assertIn('reservation',vm.call_tool(self.db,'read_screenshot_text',{'id':self.search()[0]['id']},False)['content'][0]['text'])
        self.assertEqual(self.scan(helper=helper)['unchanged'],2)
        self.assertEqual(self.scan()['updated'],2)
        self.assertEqual(self.search('confirmation'),[])

    def test_dates_and_validation(self):
        self.scan()
        self.assertEqual(len(self.search(after='2000-01-01',before='2099-01-01')),2)
        self.assertEqual(self.search(before='2000-01-01'),[])
        for args in ({'limit':51},{'after':'today'},{'limit':True}):
            with self.assertRaises(ValueError): self.search(**args)
        with self.assertRaises(ValueError): self.search('***')
        with self.assertRaises(ValueError): vm.call_tool(self.db,'search_screenshots',{'query':'receipt','other':1},False)

    def test_symlinks_and_image_gate(self):
        external = self.base/'private.png'; external.write_bytes(PNG)
        (self.root/'secret.png').symlink_to(external)
        (self.root/'outside').symlink_to(self.base,target_is_directory=True)
        self.scan()
        self.assertEqual(len(self.search()),2)
        item = self.search('athens')[0]['id']
        with self.assertRaises(ValueError): vm.call_tool(self.db,'view_screenshot',{'id':item},False)
        result = vm.call_tool(self.db,'view_screenshot',{'id':item},True)
        self.assertEqual(base64.b64decode(result['content'][0]['data']),PNG)
        self.a.unlink(); self.a.symlink_to(external)
        with self.assertRaises(ValueError): vm.call_tool(self.db,'view_screenshot',{'id':item},True)

    def test_changed_image_rejected(self):
        self.scan(); item = self.search('athens')[0]['id']
        self.a.write_bytes(PNG+b'extra')
        with self.assertRaises(ValueError): vm.call_tool(self.db,'view_screenshot',{'id':item},True)
        self.assertEqual(self.scan()['updated'],1)

    def test_root_binding(self):
        self.scan(); other = self.base/'other'; other.mkdir()
        with self.assertRaises(ValueError): vm.scan(other,self.db)
        with self.assertRaises(ValueError): vm.scan(self.root,self.root/'index.db')
        self.assertEqual(len(self.search()),2)

    def test_protocol(self):
        self.scan()
        requests = [
          {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},
          {'jsonrpc':'2.0','method':'notifications/initialized'},
          {'jsonrpc':'2.0','id':2,'method':'tools/list'},
          {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'search_screenshots','arguments':{'query':'Athens'}}},
          {'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'read_screenshot_text','arguments':{'id':999}}},
          {'jsonrpc':'2.0','id':5,'method':'unknown'}]
        run = subprocess.run([sys.executable,str(Path(vm.__file__).resolve()),'--db',str(self.db),'serve'],
              input='\n'.join(map(json.dumps,requests))+'\n',text=True,capture_output=True,check=True,timeout=10)
        messages = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual([m['id'] for m in messages],[1,2,3,4,5])
        self.assertEqual(messages[0]['result']['protocolVersion'],'2025-11-25')
        self.assertEqual(len(messages[1]['result']['tools']),3)
        self.assertEqual(len(json.loads(messages[2]['result']['content'][0]['text'])),1)
        self.assertTrue(messages[3]['result']['isError'])
        self.assertEqual(messages[4]['error']['code'],-32601)

if __name__=='__main__': unittest.main()
