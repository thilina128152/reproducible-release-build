"""Run kathavan-api locally: python -m kathavan_api (from the src folder)."""
import os
from wsgiref.simple_server import make_server

from .app import create_app


def main():
    port = int(os.environ.get("KATHAVAN_PORT", "8000"))
    with make_server("127.0.0.1", port, create_app()) as server:
        print(f"kathavan-api listening on http://127.0.0.1:{port}  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
