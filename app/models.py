from app import db
from sqlalchemy.ext.hybrid import hybrid_property
from datetime import datetime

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
            'client_id': self.client_id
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
    current_rate = db.Column(db.Float, nullable=False, default=0.0)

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
            'current_rate': self.current_rate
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

class Invoice(db.Model):
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text, nullable=True)
    paid = db.Column(db.Boolean, default=False)
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    client = db.relationship('Client', backref=db.backref('invoices', lazy=True))

    def __repr__(self):
        return f'<Invoice {self.id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'notes': self.notes,
            'paid': self.paid,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'client': self.client.to_dict(),
            'line_items': [li.to_dict() for li in self.line_items]
        }

class InvoiceLineItem(db.Model):
    __tablename__ = 'invoice_line_items'

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    hours = db.Column(db.Numeric(6, 2), nullable=False) # snapshot at generation time
    rate = db.Column(db.Numeric(8, 2), nullable=True) # rate at billing time

    invoice = db.relationship('Invoice', backref=db.backref('line_items', lazy=True))
    job = db.relationship('Job')

    def __repr__(self):
        return f'<Invoice Line Item {self.id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'job_id': self.job_id,
            'hours': self.hours,
            'rate': self.rate,        
        }
