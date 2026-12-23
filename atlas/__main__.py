from http.server import ThreadingHTTPServer
from atlas.service import Handler
import os
if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "8000"))), Handler).serve_forever()
  