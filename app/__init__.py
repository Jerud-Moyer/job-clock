import os
from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix

db = SQLAlchemy()

def create_app():
    app = Flask(__name__, static_folder='../dist', static_url_path='/')
    # Heroku terminates TLS at its router; trust its X-Forwarded-* headers so
    # request.is_secure is true there (needed for Secure session cookies).
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    uri = os.getenv("DATABASE_URL")
    
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)

    app.config['SQLALCHEMY_DATABASE_URI'] = uri

    db.init_app(app)
    migrate = Migrate(app, db)

    from .api import api

    app.register_blueprint(api, url_prefix='/api')
    @app.route('/', defaults={'path': ''})
    @app.route('/<string:path>')
    @app.route('/<path:path>', methods=['GET'])

    def catch_all(path):
        return send_from_directory(app.static_folder, 'index.html')

    app.config.from_pyfile('config.py', silent=True)

    try:
      os.makedirs(app.instance_path)
    except OSError:
        pass

    return app