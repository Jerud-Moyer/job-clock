from app import db
from sqlalchemy.ext.hybrid import hybrid_property
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal('0.01')

def to_hours(td):
    """timedelta -> Decimal hours, rounded to 2 places."""
    return (Decimal(td.total_seconds()) / Decimal(3600)).quantize(TWO_PLACES, ROUND_HALF_UP)

class TimeEntry(db.Model):
    __tablename__ = 'time_entries'
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    # duration = db.Column(db.Interval, nullable=False)
    notes = db.Column(db.String(255), nullable=True)
    currently_open = db.Column(db.Boolean, default=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    client = db.relationship('Client', backref=db.backref('time_entries', lazy=True))
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    job = db.relationship('Job', backref=db.backref('time_entries', lazy=True))
    # NULL = unbilled. Set when the entry is attached to an invoice.
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=True, index=True)
    invoice = db.relationship('Invoice', backref=db.backref('time_entries', lazy=True))

    @property
    def is_locked(self):
        """Entries on an issued/paid invoice must not change."""
        return self.invoice is not None and self.invoice.status in ('issued', 'paid')

    @property
    def duration(self):
        if self.end_time:
            return self.end_time - self.start_time
        return None

    def __repr__(self):
        return f'<TimeEntry {self.id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'duration': str(self.duration),
            'notes': self.notes,
            'job_name': self.job.title,
            'job_id': self.job.id,
            'client_name': self.client.client_name,
            'client_id': self.client_id,
            'invoice_id': self.invoice_id,
            'invoice_number': self.invoice.number if self.invoice else None,
            'invoice_status': self.invoice.status if self.invoice else None,
            'locked': self.is_locked
        }

    # def save(self, session):
    #     #need to move this stuff to controller!
    #         if not self.end_time:
    #             self.end_time = self.start_time
    #         client_id = session.query(Job).filter(Job.id == self.job_id).first().client_id
    #         self.client_id = client_id
    #         session.add(self)
    #         session.commit()

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    # may be first and last fields? And a company name field?
    # name = db.Column(db.String(100), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True)
    phone = db.Column(db.String(20), nullable=True)
    # maybe separate address fied out?
    # address = db.Column(db.String(255), nullable=True)
    street_address = db.Column(db.String(100), nullable=True)
    city = db.Column(db.String(50), nullable=True)
    state = db.Column(db.String(50), nullable=True)
    zip_code = db.Column(db.String(20), nullable=True)
    current_rate = db.Column(db.Numeric(8, 2), nullable=False, default=0)

    def __repr__(self):
        return f'<Client {self.name}>'#need to fix
        

    @hybrid_property
    def client_name(self):
        return f"{self.first_name} {self.last_name}"

    def to_dict(self):
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'client_name': self.client_name,
            'email': self.email,
            'phone': self.phone,
            'street_address': self.street_address,
            'city': self.city,
            'state': self.state,
            'zip_code': self.zip_code,
            'current_rate': float(self.current_rate) if self.current_rate is not None else None
        }

class Job(db.Model):
    __tablename__ = 'jobs'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    active = db.Column(db.Boolean, default=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    client = db.relationship('Client', backref=db.backref('jobs', lazy=True))
    last_clocked = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<Job {self.title}>'

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'client': self.client.to_dict(),
            'client_id': self.client_id,
            'last_clocked': self.last_clocked
        }

INVOICE_STATUSES = ('draft', 'issued', 'paid', 'void')
DETAIL_LEVELS = ('summary', 'detailed')

class Invoice(db.Model):
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(20), unique=True, nullable=True)  # assigned on issue, e.g. 2026-001
    status = db.Column(db.String(10), nullable=False, default='draft')
    detail_level = db.Column(db.String(10), nullable=False, default='summary')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    issued_at = db.Column(db.DateTime, nullable=True)
    due_date = db.Column(db.Date, nullable=True)
    paid_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    # Billing period: descriptive only. time_entries.invoice_id is the source of truth.
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    client = db.relationship('Client', backref=db.backref('invoices', lazy=True))

    def __repr__(self):
        return f'<Invoice {self.number or self.id}>'

    def computed_line_items(self):
        """Group attached entries by job. Used for drafts (live) and at issue time."""
        by_job = {}
        for entry in sorted(self.time_entries, key=lambda e: e.start_time):
            by_job.setdefault(entry.job_id, []).append(entry)

        rate = Decimal(self.client.current_rate or 0).quantize(TWO_PLACES)
        items = []
        for job_id, entries in by_job.items():
            total = sum((e.duration for e in entries), timedelta())
            hours = to_hours(total)
            items.append({
                'id': None,
                'job_id': job_id,
                'description': entries[0].job.title,
                'hours': hours,
                'rate': rate,
                'amount': (hours * rate).quantize(TWO_PLACES, ROUND_HALF_UP),
            })
        return items

    def line_items_dicts(self):
        if self.status == 'draft':
            return self.computed_line_items()
        return [li.to_dict() for li in self.line_items]

    def to_dict(self, include_entries=False):
        items = self.line_items_dicts()
        total_hours = sum((li['hours'] for li in items), Decimal(0))
        total_amount = sum((li['amount'] for li in items), Decimal(0))
        data = {
            'id': self.id,
            'number': self.number,
            'status': self.status,
            'detail_level': self.detail_level,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'issued_at': self.issued_at.isoformat() if self.issued_at else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'client_id': self.client_id,
            'client': self.client.to_dict(),
            'line_items': [{**li, 'hours': float(li['hours']), 'rate': float(li['rate']),
                            'amount': float(li['amount'])} for li in items],
            'total_hours': float(total_hours),
            'total_amount': float(total_amount),
        }
        if include_entries:
            data['time_entries'] = [e.to_dict() for e in sorted(self.time_entries, key=lambda e: e.start_time)]
        return data

class InvoiceLineItem(db.Model):
    """Snapshot of one job's billed time, written when an invoice is issued."""
    __tablename__ = 'invoice_line_items'

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    hours = db.Column(db.Numeric(6, 2), nullable=False) # snapshot at issue time
    rate = db.Column(db.Numeric(8, 2), nullable=True) # rate at issue time

    invoice = db.relationship('Invoice', backref=db.backref('line_items', lazy=True, cascade='all, delete-orphan'))
    job = db.relationship('Job')

    def __repr__(self):
        return f'<Invoice Line Item {self.id}>'

    @property
    def amount(self):
        return (Decimal(self.hours) * Decimal(self.rate or 0)).quantize(TWO_PLACES, ROUND_HALF_UP)

    def to_dict(self):
        return {
            'id': self.id,
            'job_id': self.job_id,
            'description': self.description,
            'hours': Decimal(self.hours),
            'rate': Decimal(self.rate or 0),
            'amount': self.amount,
        }
