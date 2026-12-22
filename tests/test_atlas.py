import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from atlas import service
from atlas.analysis import detect, retrieve

class AtlasTests(unittest.TestCase):
    def test_anomaly(self):
        self.assertTrue(detect([10,10,11,9,10,90])["anomaly"])
        self.assertFalse(detect([10,10,11,9,10,10])["anomaly"])
    def test_invalid_sample(self):
        with self.assertRaises(ValueError):
            detect([1,2])
    def test_retrieval(self):
        rows=[{"id":1,"service":"api","summary":"timeout"},{"id":2,"service":"db","summary":"disk"}]
        self.assertEqual(retrieve("timeout",rows)[0]["id"],1)
    def test_http(self):
        old=service.DB
        with tempfile.TemporaryDirectory() as tmp:
            service.DB=str(Path(tmp)/"test.db")
            service.search.cache_clear()
            server=ThreadingHTTPServer(("127.0.0.1",0),service.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                def get(path):
                    with urlopen(base+path,timeout=3) as res:
                        return json.load(res)
                self.assertEqual(get("/health")["status"],"ok")
                self.assertGreaterEqual(len(get("/incidents")),6)
                self.assertTrue(get("/search?q=timeout"))
                req=Request(base+"/incidents",data=json.dumps({"service":"test","summary":"synthetic incident","severity":"low"}).encode(),headers={"Content-Type":"application/json"})
                with urlopen(req,timeout=3) as res:
                    self.assertEqual(res.status,201)
                self.assertEqual(len(get("/incidents")),7)
                req=Request(base+"/analyze",data=b'{"values":[10,10,10,10,10,50]}',headers={"Content-Type":"application/json"})
                with urlopen(req,timeout=3) as res:
                    self.assertTrue(json.load(res)["anomaly"])
                with self.assertRaises(HTTPError) as error:
                    get("/missing")
                self.assertEqual(error.exception.code,404)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()
                service.DB=old
                service.search.cache_clear()
