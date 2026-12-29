import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import server
from werkzeug.middleware.proxy_fix import ProxyFix

if hasattr(server, "bootstrap"):
    server.bootstrap()

app = server.app
# реальные IP клиентов из-за Caddy (для аудита и сессий)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
