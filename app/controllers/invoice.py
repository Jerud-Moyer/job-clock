from flask import Blueprint, request, jsonify
from app.models import Invoice
from app import db

invoice_controller = Blueprint('invoice_controller', __name__)

@invoice_controller.route('/add-invoice')
def add_invoice():
    data = request.get_json()

    new_invoice = Invoice(  
        notes=data['notes'],
        start_date=data['start_date'],
        end_date=data['end_date'],
        client_id=data['client_id']
    )

    db.session.add(new_invoice)

    try:
        db.session.commit()
        return jsonify({'invoice': new_invoice.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400   
