from flask import Blueprint
from .controllers.client import client_controller
from .controllers.job import job_controller
from .controllers.clock import clock_controller
from .controllers.invoice import invoice_controller
from .auth import auth_controller, require_auth

api = Blueprint('api', __name__)
# Every /api route needs a session, except the few in auth.PUBLIC_ENDPOINTS.
api.before_request(require_auth)
api.register_blueprint(auth_controller, url_prefix='/auth')
api.register_blueprint(client_controller, url_prefix='/clients')
api.register_blueprint(job_controller, url_prefix='/jobs')
api.register_blueprint(clock_controller, url_prefix='/clock')
api.register_blueprint(invoice_controller, url_prefix='/invoices')

@api.route('/say-hello')
def say_it():
  return {'Hello': 'World'} 
