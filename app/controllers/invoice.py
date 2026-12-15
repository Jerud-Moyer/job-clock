from datetime import datetime
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from app.models import Invoice, InvoiceLineItem, TimeEntry, Client, DETAIL_LEVELS
from app import db

invoice_controller = Blueprint('invoice_controller', __name__)

# Lifecycle: draft -> issued -> paid, with issued -> void for mistakes.
# A time entry is "accounted for" once its invoice_id is set; it is locked
# from edits once that invoice is issued or paid.


def _commit(payload, status=200):
    try:
        db.session.commit()
        return jsonify(payload() if callable(payload) else payload), status
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400


def _error(message, status=409):
    return jsonify({'error': message}), status


def _unbilled_entries_query(client_id, start_date=None, end_date=None):
    """Closed, non-empty, unbilled entries for a client (optionally within a range)."""
    query = TimeEntry.query.filter(
        TimeEntry.client_id == client_id,
        TimeEntry.invoice_id.is_(None),
        TimeEntry.currently_open.is_(False),
        TimeEntry.end_time != TimeEntry.start_time,
    )
    if start_date:
        query = query.filter(TimeEntry.start_time >= start_date)
    if end_date:
        query = query.filter(TimeEntry.end_time <= end_date)
    return query


def _next_invoice_number():
    year = datetime.utcnow().year
    prefix = f'{year}-'
    latest = db.session.query(func.max(Invoice.number)).filter(Invoice.number.like(f'{prefix}%')).scalar()
    seq = int(latest.split('-')[1]) + 1 if latest else 1
    return f'{prefix}{seq:03d}'


@invoice_controller.route('/create-draft', methods=['POST'])
def create_draft():
    """Create a draft and attach every unbilled entry for the client in the range."""
    data = request.get_json()
    detail_level = data.get('detail_level', 'summary')
    if detail_level not in DETAIL_LEVELS:
        return _error(f'detail_level must be one of {DETAIL_LEVELS}', 400)

    Client.query.get_or_404(data['client_id'])
    entries = _unbilled_entries_query(data['client_id'], data['start_date'], data['end_date']).all()
    if not entries:
        return _error('No unbilled time entries for this client in that range.', 400)

    invoice = Invoice(
        client_id=data['client_id'],
        start_date=data['start_date'],
        end_date=data['end_date'],
        notes=data.get('notes'),
        detail_level=detail_level,
        status='draft',
    )
    db.session.add(invoice)
    for entry in entries:
        entry.invoice = invoice

    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)}, 201)


@invoice_controller.route('/get-invoices', methods=['GET'])
def get_invoices():
    query = Invoice.query
    if request.args.get('status'):
        query = query.filter(Invoice.status == request.args['status'])
    if request.args.get('client_id'):
        query = query.filter(Invoice.client_id == int(request.args['client_id']))
    invoices = query.order_by(Invoice.created_at.desc()).all()
    return jsonify({'invoices': [inv.to_dict() for inv in invoices]}), 200


@invoice_controller.route('/get-invoice/<int:invoice_id>', methods=['GET'])
def get_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    return jsonify({'invoice': invoice.to_dict(include_entries=True)}), 200


@invoice_controller.route('/update-invoice/<int:invoice_id>', methods=['PUT'])
def update_invoice(invoice_id):
    """notes / due_date are editable on drafts; detail_level any time (layout only)."""
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json()

    if 'detail_level' in data:
        if data['detail_level'] not in DETAIL_LEVELS:
            return _error(f'detail_level must be one of {DETAIL_LEVELS}', 400)
        invoice.detail_level = data['detail_level']

    draft_fields = [k for k in ('notes', 'due_date') if k in data]
    if draft_fields and invoice.status != 'draft':
        return _error(f'Only drafts can change {", ".join(draft_fields)}.')
    for k in draft_fields:
        setattr(invoice, k, data[k])

    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)})


@invoice_controller.route('/refresh-draft/<int:invoice_id>', methods=['POST'])
def refresh_draft(invoice_id):
    """Pull in unbilled entries added to the invoice's range since the draft was made."""
    invoice = Invoice.query.get_or_404(invoice_id)
    if invoice.status != 'draft':
        return _error('Only drafts can be refreshed.')
    for entry in _unbilled_entries_query(invoice.client_id, invoice.start_date, invoice.end_date):
        entry.invoice = invoice
    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)})


@invoice_controller.route('/<int:invoice_id>/add-entry/<int:entry_id>', methods=['POST'])
def add_entry_to_draft(invoice_id, entry_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    entry = TimeEntry.query.get_or_404(entry_id)
    if invoice.status != 'draft':
        return _error('Only drafts can be changed.')
    if entry.invoice_id is not None:
        return _error('That entry is already on an invoice.')
    if entry.client_id != invoice.client_id:
        return _error('That entry belongs to a different client.')
    if entry.currently_open:
        return _error('That entry is still clocked in.')
    entry.invoice = invoice
    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)})


@invoice_controller.route('/<int:invoice_id>/remove-entry/<int:entry_id>', methods=['POST'])
def remove_entry_from_draft(invoice_id, entry_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    entry = TimeEntry.query.get_or_404(entry_id)
    if invoice.status != 'draft':
        return _error('Only drafts can be changed.')
    if entry.invoice_id != invoice.id:
        return _error('That entry is not on this invoice.', 400)
    entry.invoice = None
    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)})


@invoice_controller.route('/issue-invoice/<int:invoice_id>', methods=['POST'])
def issue_invoice(invoice_id):
    """Lock the draft: snapshot line items at the client's current rate and assign a number."""
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json(silent=True) or {}
    if invoice.status != 'draft':
        return _error('Only drafts can be issued.')
    if not invoice.time_entries:
        return _error('Cannot issue an invoice with no time entries.', 400)

    for item in invoice.computed_line_items():
        db.session.add(InvoiceLineItem(
            invoice=invoice,
            job_id=item['job_id'],
            description=item['description'],
            hours=item['hours'],
            rate=item['rate'],
        ))

    invoice.status = 'issued'
    invoice.issued_at = datetime.utcnow()
    invoice.number = _next_invoice_number()
    if 'due_date' in data:
        invoice.due_date = data['due_date']

    return _commit(lambda: {'invoice': invoice.to_dict(include_entries=True)})


@invoice_controller.route('/mark-paid/<int:invoice_id>', methods=['POST'])
def mark_paid(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json(silent=True) or {}
    if invoice.status != 'issued':
        return _error('Only issued invoices can be marked paid.')
    invoice.status = 'paid'
    invoice.paid_at = data.get('paid_at') or datetime.utcnow()
    return _commit(lambda: {'invoice': invoice.to_dict()})


@invoice_controller.route('/void-invoice/<int:invoice_id>', methods=['POST'])
def void_invoice(invoice_id):
    """Keep the record (its number stays used) but release its entries to be billed again."""
    invoice = Invoice.query.get_or_404(invoice_id)
    if invoice.status != 'issued':
        return _error('Only issued (unpaid) invoices can be voided.')
    for entry in list(invoice.time_entries):
        entry.invoice = None
    invoice.status = 'void'
    return _commit(lambda: {'invoice': invoice.to_dict()})


@invoice_controller.route('/delete-draft/<int:invoice_id>', methods=['DELETE'])
def delete_draft(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    if invoice.status != 'draft':
        return _error('Only drafts can be deleted; void an issued invoice instead.')
    for entry in list(invoice.time_entries):
        entry.invoice = None
    db.session.delete(invoice)
    return _commit({'message': 'Draft deleted'})


@invoice_controller.route('/unbilled-summary', methods=['GET'])
def unbilled_summary():
    """Unbilled hours per client: what you could invoice right now."""
    summary = {}
    for entry in TimeEntry.query.filter(
        TimeEntry.invoice_id.is_(None),
        TimeEntry.currently_open.is_(False),
        TimeEntry.end_time != TimeEntry.start_time,
    ):
        row = summary.setdefault(entry.client_id, {
            'client_id': entry.client_id,
            'client_name': entry.client.client_name,
            'entry_count': 0,
            'seconds': 0,
        })
        row['entry_count'] += 1
        row['seconds'] += entry.duration.total_seconds()

    rows = []
    for r in summary.values():
        seconds = r.pop('seconds')
        rows.append({**r, 'hours': round(seconds / 3600, 2)})
    return jsonify({'unbilled': rows}), 200
