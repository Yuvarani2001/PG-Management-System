"""
PG House and Mess Management System
A comprehensive web application for managing Paying Guest accommodations
with integrated mess billing, UPI payments, and Google Maps integration.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, EmailField, SelectField, TextAreaField, IntegerField, FloatField, DateField
from wtforms.validators import DataRequired, Email, Length, NumberRange
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import os
import json
import razorpay
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'pg-management-secret-key-2025')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pghr.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Razorpay configuration for UPI payments
razorpay_key_id = os.getenv('RAZORPAY_KEY_ID', 'rzp_test_your_key_id')
razorpay_key_secret = os.getenv('RAZORPAY_KEY_SECRET', 'your_key_secret')
try:
    razorpay_client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret))
except:
    razorpay_client = None

# Google Maps API Key - Using a demo key for display
GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY', 'AIzaSyDemoKeyForDisplayOnly')

# ==================== DATABASE MODELS ====================

class User(UserMixin, db.Model):
    """User model for both admin and customers"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='customer')  # admin, customer
    full_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class PGHouse(db.Model):
    """PG House model"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(50), default='Bangalore')
    state = db.Column(db.String(50), default='Karnataka')
    pincode = db.Column(db.String(10))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    description = db.Column(db.Text)
    amenities = db.Column(db.Text)
    contact_phone = db.Column(db.String(20))
    contact_email = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    rooms = db.relationship('Room', backref='pg_house', lazy=True)

class Room(db.Model):
    """Room model"""
    id = db.Column(db.Integer, primary_key=True)
    pg_house_id = db.Column(db.Integer, db.ForeignKey('pg_house.id'), nullable=False)
    room_number = db.Column(db.String(20), nullable=False)
    room_type = db.Column(db.String(50), nullable=False)  # single, double, triple, dormitory
    rent_per_month = db.Column(db.Float, nullable=False)
    deposit_amount = db.Column(db.Float, default=0)
    capacity = db.Column(db.Integer, default=1)
    occupied_beds = db.Column(db.Integer, default=0)
    amenities = db.Column(db.Text)
    description = db.Column(db.Text)
    images = db.Column(db.Text)
    is_available = db.Column(db.Boolean, default=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    bookings = db.relationship('Booking', backref='room', lazy=True)

class Booking(db.Model):
    """Booking model"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    check_in_date = db.Column(db.Date, nullable=False)
    check_out_date = db.Column(db.Date)
    number_of_occupants = db.Column(db.Integer, default=1)
    total_amount = db.Column(db.Float)
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, failed, refunded
    payment_id = db.Column(db.String(100))
    order_id = db.Column(db.String(100))
    status = db.Column(db.String(20), default='active')  # active, cancelled, completed
    notes = db.Column(db.Text)
    
    user = db.relationship('User', backref='bookings')

class Announcement(db.Model):
    """Announcement model"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default='general')  # general, maintenance, event, emergency
    priority = db.Column(db.String(20), default='normal')  # low, normal, high, urgent
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    creator = db.relationship('User', backref='announcements')

class Ticket(db.Model):
    """Service ticket/complaint model"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default='general')  # cleaning, maintenance, complaint, other
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, urgent
    status = db.Column(db.String(20), default='open')  # open, in_progress, resolved, closed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)
    resolution_notes = db.Column(db.Text)
    assigned_to = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    user = db.relationship('User', foreign_keys=[user_id], backref='tickets')
    assignee = db.relationship('User', foreign_keys=[assigned_to])

class MenuItem(db.Model):
    """Mess menu item"""
    __tablename__ = 'menu_item'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), nullable=False)  # breakfast, lunch, dinner, snack, beverage
    price = db.Column(db.Float, nullable=False)
    is_veg = db.Column(db.Boolean, default=True)
    is_available = db.Column(db.Boolean, default=True)
    image_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class MessBill(db.Model):
    """Mess billing model"""
    __tablename__ = 'mess_bill'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    bill_number = db.Column(db.String(50), unique=True, nullable=False)
    bill_date = db.Column(db.DateTime, default=datetime.utcnow)
    subtotal = db.Column(db.Float, default=0)
    tax_amount = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, default=0)
    payment_status = db.Column(db.String(20), default='pending')
    payment_id = db.Column(db.String(100))
    order_id = db.Column(db.String(100))
    notes = db.Column(db.Text)
    
    user = db.relationship('User', backref='mess_bills')
    items = db.relationship('BillItem', backref='mess_bill', lazy=True)

class BillItem(db.Model):
    """Individual items in a mess bill"""
    __tablename__ = 'bill_item'
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('mess_bill.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    
    menu_item = db.relationship('MenuItem')

class PaymentTransaction(db.Model):
    """Payment transaction log"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    transaction_type = db.Column(db.String(50), nullable=False)  # room_booking, mess_bill
    reference_id = db.Column(db.Integer, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    razorpay_order_id = db.Column(db.String(100))
    razorpay_payment_id = db.Column(db.String(100))
    razorpay_signature = db.Column(db.String(255))
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='payments')

# ==================== FORMS ====================

class LoginForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    full_name = StringField('Full Name', validators=[DataRequired()])
    phone = StringField('Phone Number', validators=[DataRequired()])

class RoomForm(FlaskForm):
    room_number = StringField('Room Number', validators=[DataRequired()])
    room_type = SelectField('Room Type', choices=[
        ('single', 'Single Occupancy'),
        ('double', 'Double Sharing'),
        ('triple', 'Triple Sharing'),
        ('dormitory', 'Dormitory')
    ], validators=[DataRequired()])
    rent_per_month = FloatField('Rent per Month', validators=[DataRequired(), NumberRange(min=0)])
    deposit_amount = FloatField('Deposit Amount', validators=[NumberRange(min=0)])
    capacity = IntegerField('Capacity', validators=[DataRequired(), NumberRange(min=1)])
    amenities = TextAreaField('Amenities')
    description = TextAreaField('Description')

class BookingForm(FlaskForm):
    check_in_date = DateField('Check-in Date', validators=[DataRequired()])
    check_out_date = DateField('Check-out Date')
    number_of_occupants = IntegerField('Number of Occupants', validators=[DataRequired(), NumberRange(min=1)])

class AnnouncementForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    content = TextAreaField('Content', validators=[DataRequired()])
    category = SelectField('Category', choices=[
        ('general', 'General'),
        ('maintenance', 'Maintenance'),
        ('event', 'Event'),
        ('emergency', 'Emergency')
    ])
    priority = SelectField('Priority', choices=[
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ])

class TicketForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    category = SelectField('Category', choices=[
        ('cleaning', 'Room Cleaning'),
        ('maintenance', 'Maintenance'),
        ('complaint', 'Complaint'),
        ('other', 'Other')
    ])
    priority = SelectField('Priority', choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ])

class MenuItemForm(FlaskForm):
    name = StringField('Item Name', validators=[DataRequired()])
    description = TextAreaField('Description')
    category = SelectField('Category', choices=[
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
        ('beverage', 'Beverage')
    ], validators=[DataRequired()])
    price = FloatField('Price', validators=[DataRequired(), NumberRange(min=0)])

# ==================== USER LOADER ====================

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== CONTEXT PROCESSORS ====================

@app.context_processor
def inject_globals():
    return {
        'GOOGLE_MAPS_API_KEY': GOOGLE_MAPS_API_KEY,
        'razorpay_key_id': razorpay_key_id,
        'now': datetime.now()
    }

# ==================== ROUTES ====================

# ----- Public Routes -----

@app.route('/')
def index():
    """Landing page"""
    pg_houses = PGHouse.query.filter_by(is_active=True).all()
    featured_rooms = Room.query.filter_by(is_available=True, is_active=True).limit(6).all()
    return render_template('index/index.html', pg_houses=pg_houses, featured_rooms=featured_rooms)

@app.route('/pgs')
def list_pgs():
    """List all PG accommodations with city filter"""
    city = request.args.get('city', '')
    
    # Get all unique cities for filter dropdown
    all_cities = db.session.query(PGHouse.city).filter_by(is_active=True).distinct().all()
    cities = [c[0] for c in all_cities if c[0]]
    
    # Filter by city if specified
    if city:
        pg_houses = PGHouse.query.filter_by(is_active=True, city=city).all()
    else:
        pg_houses = PGHouse.query.filter_by(is_active=True).all()
    
    return render_template('index/pgs.html', pg_houses=pg_houses, cities=cities, selected_city=city)

@app.route('/pg/<int:pg_id>')
def pg_detail(pg_id):
    """PG detail page with rooms"""
    pg = PGHouse.query.get_or_404(pg_id)
    rooms = Room.query.filter_by(pg_house_id=pg_id, is_active=True).all()
    return render_template('index/pg_detail.html', pg=pg, rooms=rooms)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                next_page = request.args.get('next')
                flash('Login successful!', 'success')
                return redirect(next_page) if next_page else redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password', 'danger')
    return render_template('index/login.html', form=form)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegistrationForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            if User.query.filter_by(email=form.email.data).first():
                flash('Email already registered', 'danger')
                return render_template('index/signup.html', form=form)
            
            if User.query.filter_by(username=form.username.data).first():
                flash('Username already taken', 'danger')
                return render_template('index/signup.html', form=form)
            
            user = User(
                username=form.username.data,
                email=form.email.data,
                full_name=form.full_name.data,
                phone=form.phone.data,
                role='customer'
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
    return render_template('index/signup.html', form=form)

@app.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

# ----- Dashboard Routes -----

@app.route('/dashboard')
@login_required
def dashboard():
    """User dashboard"""
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('customer_dashboard'))

# ----- Admin Routes -----

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    stats = {
        'total_users': User.query.filter_by(role='customer').count(),
        'total_rooms': Room.query.count(),
        'available_rooms': Room.query.filter_by(is_available=True).count(),
        'active_bookings': Booking.query.filter_by(status='active').count(),
        'open_tickets': Ticket.query.filter_by(status='open').count(),
        'total_revenue': db.session.query(db.func.sum(Booking.total_amount)).filter_by(payment_status='paid').scalar() or 0
    }
    
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    recent_tickets = Ticket.query.order_by(Ticket.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html', stats=stats, recent_bookings=recent_bookings, recent_tickets=recent_tickets)

@app.route('/admin/users')
@login_required
def admin_users():
    """Manage users"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    users = User.query.filter_by(role='customer').all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/pg-houses', methods=['GET', 'POST'])
@login_required
def admin_pg_houses():
    """Manage PG Houses"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        pg = PGHouse(
            name=request.form['name'],
            address=request.form['address'],
            city=request.form.get('city', 'Bangalore'),
            pincode=request.form.get('pincode'),
            latitude=float(request.form['latitude']) if request.form.get('latitude') else None,
            longitude=float(request.form['longitude']) if request.form.get('longitude') else None,
            description=request.form.get('description'),
            amenities=request.form.get('amenities'),
            contact_phone=request.form.get('contact_phone'),
            contact_email=request.form.get('contact_email')
        )
        db.session.add(pg)
        db.session.commit()
        flash('PG House added successfully!', 'success')
        return redirect(url_for('admin_pg_houses'))
    
    pg_houses = PGHouse.query.all()
    return render_template('admin/pg_houses.html', pg_houses=pg_houses)

@app.route('/admin/rooms', methods=['GET', 'POST'])
@login_required
def admin_rooms():
    """Manage rooms"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    form = RoomForm()
    if request.method == 'POST' and form.validate_on_submit():
        room = Room(
            pg_house_id=request.form.get('pg_house_id', 1),
            room_number=form.room_number.data,
            room_type=form.room_type.data,
            rent_per_month=form.rent_per_month.data,
            deposit_amount=form.deposit_amount.data,
            capacity=form.capacity.data,
            amenities=form.amenities.data,
            description=form.description.data
        )
        db.session.add(room)
        db.session.commit()
        flash('Room added successfully!', 'success')
        return redirect(url_for('admin_rooms'))
    
    rooms = Room.query.all()
    pg_houses = PGHouse.query.all()
    return render_template('admin/rooms.html', rooms=rooms, pg_houses=pg_houses, form=form)

@app.route('/admin/bookings')
@login_required
def admin_bookings():
    """Manage bookings"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
    return render_template('admin/bookings.html', bookings=bookings)

@app.route('/admin/booking/<int:booking_id>/update', methods=['POST'])
@login_required
def admin_update_booking(booking_id):
    """Update booking status"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    booking = Booking.query.get_or_404(booking_id)
    booking.status = request.form.get('status', booking.status)
    booking.payment_status = request.form.get('payment_status', booking.payment_status)
    db.session.commit()
    flash('Booking updated successfully!', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/admin/announcements', methods=['GET', 'POST'])
@login_required
def admin_announcements():
    """Manage announcements"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    form = AnnouncementForm()
    if request.method == 'POST' and form.validate_on_submit():
        announcement = Announcement(
            title=form.title.data,
            content=form.content.data,
            category=form.category.data,
            priority=form.priority.data,
            created_by=current_user.id
        )
        db.session.add(announcement)
        db.session.commit()
        flash('Announcement posted successfully!', 'success')
        return redirect(url_for('admin_announcements'))
    
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template('admin/announcements.html', announcements=announcements, form=form)

@app.route('/admin/tickets')
@login_required
def admin_tickets():
    """Manage tickets"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    tickets = Ticket.query.order_by(Ticket.created_at.desc()).all()
    return render_template('admin/tickets.html', tickets=tickets)

@app.route('/admin/ticket/<int:ticket_id>/update', methods=['POST'])
@login_required
def admin_update_ticket(ticket_id):
    """Update ticket status"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    ticket = Ticket.query.get_or_404(ticket_id)
    ticket.status = request.form.get('status', ticket.status)
    if ticket.status == 'resolved':
        ticket.resolved_at = datetime.utcnow()
        ticket.resolution_notes = request.form.get('resolution_notes', '')
    ticket.assigned_to = request.form.get('assigned_to', ticket.assigned_to)
    db.session.commit()
    flash('Ticket updated successfully!', 'success')
    return redirect(url_for('admin_tickets'))

@app.route('/admin/menu', methods=['GET', 'POST'])
@login_required
def admin_menu():
    """Manage mess menu"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    form = MenuItemForm()
    if request.method == 'POST' and form.validate_on_submit():
        item = MenuItem(
            name=form.name.data,
            description=form.description.data,
            category=form.category.data,
            price=form.price.data,
            is_veg=request.form.get('is_veg') == 'on'
        )
        db.session.add(item)
        db.session.commit()
        flash('Menu item added successfully!', 'success')
        return redirect(url_for('admin_menu'))
    
    menu_items = MenuItem.query.all()
    return render_template('admin/menu.html', menu_items=menu_items, form=form)

@app.route('/admin/billing', methods=['GET', 'POST'])
@login_required
def admin_billing():
    """Mess billing"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    menu_items = MenuItem.query.filter_by(is_available=True).all()
    customers = User.query.filter_by(role='customer').all()
    
    if request.method == 'POST':
        user_id = request.form.get('user_id')
        items_data = json.loads(request.form.get('items', '[]'))
        
        if not items_data:
            flash('Please add items to the bill', 'danger')
            return redirect(url_for('admin_billing'))
        
        subtotal = sum(item['price'] * item['quantity'] for item in items_data)
        tax_amount = subtotal * 0.05  # 5% tax
        total = subtotal + tax_amount
        
        bill = MessBill(
            user_id=user_id,
            bill_number=f"BILL{datetime.now().strftime('%Y%m%d%H%M%S')}",
            subtotal=subtotal,
            tax_amount=tax_amount,
            total_amount=total
        )
        db.session.add(bill)
        db.session.flush()
        
        for item_data in items_data:
            bill_item = BillItem(
                bill_id=bill.id,
                menu_item_id=item_data['menu_item_id'],
                quantity=item_data['quantity'],
                unit_price=item_data['price'],
                total_price=item_data['price'] * item_data['quantity']
            )
            db.session.add(bill_item)
        
        db.session.commit()
        flash('Bill created successfully!', 'success')
        return redirect(url_for('admin_bill_detail', bill_id=bill.id))
    
    recent_bills = MessBill.query.order_by(MessBill.bill_date.desc()).limit(10).all()
    return render_template('admin/billing.html', menu_items=menu_items, customers=customers, recent_bills=recent_bills)

@app.route('/admin/bill/<int:bill_id>')
@login_required
def admin_bill_detail(bill_id):
    """View bill details"""
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bill = MessBill.query.get_or_404(bill_id)
    return render_template('admin/bill_detail.html', bill=bill)

# ----- Customer Routes -----

@app.route('/customer/dashboard')
@login_required
def customer_dashboard():
    """Customer dashboard"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    active_booking = Booking.query.filter_by(user_id=current_user.id, status='active').first()
    recent_announcements = Announcement.query.filter_by(is_active=True).order_by(Announcement.created_at.desc()).limit(5).all()
    my_tickets = Ticket.query.filter_by(user_id=current_user.id).order_by(Ticket.created_at.desc()).limit(5).all()
    
    return render_template('customer/dashboard.html', 
                         active_booking=active_booking, 
                         announcements=recent_announcements,
                         tickets=my_tickets)

@app.route('/customer/rooms')
@login_required
def customer_rooms():
    """Browse available rooms"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    pg_houses = PGHouse.query.filter_by(is_active=True).all()
    rooms = Room.query.filter_by(is_available=True, is_active=True).all()
    return render_template('customer/rooms.html', rooms=rooms, pg_houses=pg_houses)

@app.route('/customer/book-room/<int:room_id>', methods=['GET', 'POST'])
@login_required
def customer_book_room(room_id):
    """Book a room"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    room = Room.query.get_or_404(room_id)
    if not room.is_available:
        flash('Room is not available', 'danger')
        return redirect(url_for('customer_rooms'))
    
    form = BookingForm()
    if request.method == 'POST' and form.validate_on_submit():
        check_in = form.check_in_date.data
        check_out = form.check_out_date.data
        
        if check_out and check_out <= check_in:
            flash('Check-out date must be after check-in date', 'danger')
            return render_template('customer/book_room.html', room=room, form=form)
        
        if check_out:
            months = max(1, (check_out.year - check_in.year) * 12 + check_out.month - check_in.month)
        else:
            months = 1
        
        total_amount = (room.rent_per_month * months) + room.deposit_amount
        
        booking = Booking(
            user_id=current_user.id,
            room_id=room_id,
            check_in_date=check_in,
            check_out_date=check_out,
            number_of_occupants=form.number_of_occupants.data,
            total_amount=total_amount
        )
        db.session.add(booking)
        db.session.commit()
        
        # Create Razorpay order
        if razorpay_client:
            try:
                order_data = {
                    'amount': int(total_amount * 100),
                    'currency': 'INR',
                    'receipt': f'booking_{booking.id}',
                    'payment_capture': 1
                }
                order = razorpay_client.order.create(data=order_data)
                booking.order_id = order['id']
                db.session.commit()
                
                return redirect(url_for('payment', booking_id=booking.id))
            except Exception as e:
                flash(f'Error creating payment order: {str(e)}', 'danger')
                return redirect(url_for('customer_rooms'))
        else:
            # Demo mode - skip payment
            booking.payment_status = 'paid'
            db.session.commit()
            flash('Booking successful! (Demo Mode)', 'success')
            return redirect(url_for('customer_bookings'))
    
    return render_template('customer/book_room.html', room=room, form=form)

@app.route('/customer/my-bookings')
@login_required
def customer_bookings():
    """View my bookings"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    return render_template('customer/bookings.html', bookings=bookings)

@app.route('/customer/announcements')
@login_required
def customer_announcements():
    """View announcements"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    announcements = Announcement.query.filter_by(is_active=True).order_by(Announcement.created_at.desc()).all()
    return render_template('customer/announcements.html', announcements=announcements)

@app.route('/customer/tickets', methods=['GET', 'POST'])
@login_required
def customer_tickets():
    """Manage tickets"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    form = TicketForm()
    if request.method == 'POST' and form.validate_on_submit():
        ticket = Ticket(
            user_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            category=form.category.data,
            priority=form.priority.data
        )
        db.session.add(ticket)
        db.session.commit()
        flash('Ticket created successfully!', 'success')
        return redirect(url_for('customer_tickets'))
    
    tickets = Ticket.query.filter_by(user_id=current_user.id).order_by(Ticket.created_at.desc()).all()
    return render_template('customer/tickets.html', tickets=tickets, form=form)

@app.route('/customer/bills')
@login_required
def customer_bills():
    """View mess bills"""
    if current_user.role != 'customer':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bills = MessBill.query.filter_by(user_id=current_user.id).order_by(MessBill.bill_date.desc()).all()
    return render_template('customer/bills.html', bills=bills)

# ----- Payment Routes -----

@app.route('/payment/<int:booking_id>')
@login_required
def payment(booking_id):
    """Payment page for booking"""
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.user_id != current_user.id and current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    return render_template('payment.html', booking=booking, razorpay_key_id=razorpay_key_id)

@app.route('/payment/verify', methods=['POST'])
@login_required
def verify_payment():
    """Verify Razorpay payment"""
    data = request.json
    
    if not razorpay_client:
        return jsonify({'success': True, 'message': 'Demo mode - payment accepted'})
    
    try:
        params_dict = {
            'razorpay_order_id': data.get('razorpay_order_id'),
            'razorpay_payment_id': data.get('razorpay_payment_id'),
            'razorpay_signature': data.get('razorpay_signature')
        }
        
        razorpay_client.utility.verify_payment_signature(params_dict)
        
        booking = Booking.query.filter_by(order_id=data.get('razorpay_order_id')).first()
        if booking:
            booking.payment_status = 'paid'
            booking.payment_id = data.get('razorpay_payment_id')
            
            room = Room.query.get(booking.room_id)
            if room:
                room.occupied_beds += booking.number_of_occupants
                if room.occupied_beds >= room.capacity:
                    room.is_available = False
            
            transaction = PaymentTransaction(
                user_id=current_user.id,
                transaction_type='room_booking',
                reference_id=booking.id,
                amount=booking.total_amount,
                razorpay_order_id=data.get('razorpay_order_id'),
                razorpay_payment_id=data.get('razorpay_payment_id'),
                razorpay_signature=data.get('razorpay_signature'),
                status='success'
            )
            db.session.add(transaction)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Payment verified successfully'})
        
        return jsonify({'success': False, 'message': 'Booking not found'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/payment/bill/<int:bill_id>')
@login_required
def pay_bill(bill_id):
    """Payment page for mess bill"""
    bill = MessBill.query.get_or_404(bill_id)
    
    if bill.user_id != current_user.id and current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    if not bill.order_id and razorpay_client:
        try:
            order_data = {
                'amount': int(bill.total_amount * 100),
                'currency': 'INR',
                'receipt': f'bill_{bill.id}',
                'payment_capture': 1
            }
            order = razorpay_client.order.create(data=order_data)
            bill.order_id = order['id']
            db.session.commit()
        except Exception as e:
            flash(f'Error creating payment order: {str(e)}', 'danger')
            return redirect(url_for('customer_bills'))
    
    return render_template('bill_payment.html', bill=bill, razorpay_key_id=razorpay_key_id)

@app.route('/payment/bill/verify', methods=['POST'])
@login_required
def verify_bill_payment():
    """Verify bill payment"""
    data = request.json
    
    if not razorpay_client:
        bill = MessBill.query.get(data.get('bill_id', 0))
        if bill:
            bill.payment_status = 'paid'
            db.session.commit()
        return jsonify({'success': True, 'message': 'Demo mode - payment accepted'})
    
    try:
        params_dict = {
            'razorpay_order_id': data.get('razorpay_order_id'),
            'razorpay_payment_id': data.get('razorpay_payment_id'),
            'razorpay_signature': data.get('razorpay_signature')
        }
        
        razorpay_client.utility.verify_payment_signature(params_dict)
        
        bill = MessBill.query.filter_by(order_id=data.get('razorpay_order_id')).first()
        if bill:
            bill.payment_status = 'paid'
            bill.payment_id = data.get('razorpay_payment_id')
            
            transaction = PaymentTransaction(
                user_id=current_user.id,
                transaction_type='mess_bill',
                reference_id=bill.id,
                amount=bill.total_amount,
                razorpay_order_id=data.get('razorpay_order_id'),
                razorpay_payment_id=data.get('razorpay_payment_id'),
                razorpay_signature=data.get('razorpay_signature'),
                status='success'
            )
            db.session.add(transaction)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Payment verified successfully'})
        
        return jsonify({'success': False, 'message': 'Bill not found'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# ----- API Routes -----

@app.route('/api/pg-locations')
def api_pg_locations():
    """API to get PG locations for map"""
    pg_houses = PGHouse.query.filter_by(is_active=True).all()
    locations = []
    for pg in pg_houses:
        if pg.latitude and pg.longitude:
            locations.append({
                'id': pg.id,
                'name': pg.name,
                'address': pg.address,
                'latitude': pg.latitude,
                'longitude': pg.longitude,
                'amenities': pg.amenities
            })
    return jsonify(locations)

@app.route('/api/rooms/<int:pg_id>')
def api_rooms(pg_id):
    """API to get rooms for a PG"""
    rooms = Room.query.filter_by(pg_house_id=pg_id, is_active=True).all()
    return jsonify([{
        'id': r.id,
        'room_number': r.room_number,
        'room_type': r.room_type,
        'rent_per_month': r.rent_per_month,
        'capacity': r.capacity,
        'occupied_beds': r.occupied_beds,
        'is_available': r.is_available,
        'amenities': r.amenities
    } for r in rooms])

# ==================== INITIALIZATION ====================

def init_db():
    """Initialize database with sample data"""
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        admin = User.query.filter_by(email='admin@pghr.com').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@pghr.com',
                full_name='System Administrator',
                phone='9876543210',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            print("Admin user created: admin@pghr.com / admin123")
        
        # Create sample PG Houses in multiple cities
        if not PGHouse.query.first():
            pg_houses = [
                # Bangalore PGs
                {
                    'name': 'Sunrise PG - Koramangala',
                    'address': '123, 4th Cross, Koramangala 5th Block, Bangalore',
                    'city': 'Bangalore',
                    'state': 'Karnataka',
                    'latitude': 12.9352,
                    'longitude': 77.6245,
                    'description': 'Premium PG accommodation with modern amenities in the heart of Koramangala.',
                    'amenities': 'WiFi, AC, TV, Washing Machine, Gym, 24/7 Security',
                    'contact_phone': '9876543211',
                    'contact_email': 'sunrise@pghr.com'
                },
                {
                    'name': 'Green Valley PG - Whitefield',
                    'address': '456, ITPL Road, Whitefield, Bangalore',
                    'city': 'Bangalore',
                    'state': 'Karnataka',
                    'latitude': 12.9698,
                    'longitude': 77.7500,
                    'description': 'Comfortable PG near IT companies with excellent connectivity.',
                    'amenities': 'WiFi, Hot Water, Parking, Food, Laundry',
                    'contact_phone': '9876543212',
                    'contact_email': 'greenvalley@pghr.com'
                },
                {
                    'name': 'Royal Stay PG - HSR Layout',
                    'address': '789, 27th Main, HSR Layout Sector 1, Bangalore',
                    'city': 'Bangalore',
                    'state': 'Karnataka',
                    'latitude': 12.9121,
                    'longitude': 77.6446,
                    'description': 'Luxury PG with premium facilities and homely atmosphere.',
                    'amenities': 'WiFi, AC, TV, Fridge, Housekeeping, Security',
                    'contact_phone': '9876543213',
                    'contact_email': 'royalstay@pghr.com'
                },
                {
                    'name': 'Comfort Home PG - Marathahalli',
                    'address': '321, Outer Ring Road, Marathahalli, Bangalore',
                    'city': 'Bangalore',
                    'state': 'Karnataka',
                    'latitude': 12.9569,
                    'longitude': 77.7011,
                    'description': 'Affordable PG with all basic amenities for working professionals.',
                    'amenities': 'WiFi, Hot Water, TV, Food, Parking',
                    'contact_phone': '9876543214',
                    'contact_email': 'comforthome@pghr.com'
                },
                {
                    'name': 'Elite PG - Electronic City',
                    'address': '555, Phase 1, Electronic City, Bangalore',
                    'city': 'Bangalore',
                    'state': 'Karnataka',
                    'latitude': 12.8458,
                    'longitude': 77.6612,
                    'description': 'Modern PG near major tech parks with excellent facilities.',
                    'amenities': 'WiFi, AC, Gym, Food, Laundry, 24/7 Security',
                    'contact_phone': '9876543215',
                    'contact_email': 'elitepg@pghr.com'
                },
                # Hyderabad PGs
                {
                    'name': 'Pearl City PG - Madhapur',
                    'address': '101, Hitech City Road, Madhapur, Hyderabad',
                    'city': 'Hyderabad',
                    'state': 'Telangana',
                    'latitude': 17.4439,
                    'longitude': 78.3772,
                    'description': 'Premium PG near IT hub with excellent facilities for tech professionals.',
                    'amenities': 'WiFi, AC, TV, Gym, Food, 24/7 Security',
                    'contact_phone': '9876543221',
                    'contact_email': 'pearlcity@pghr.com'
                },
                {
                    'name': 'Cyber Towers PG - Gachibowli',
                    'address': '202, Financial District, Gachibowli, Hyderabad',
                    'city': 'Hyderabad',
                    'state': 'Telangana',
                    'latitude': 17.4264,
                    'longitude': 78.3382,
                    'description': 'Modern PG near major tech companies with premium amenities.',
                    'amenities': 'WiFi, AC, TV, Washing Machine, Parking, Security',
                    'contact_phone': '9876543222',
                    'contact_email': 'cybertowers@pghr.com'
                },
                # Chennai PGs
                {
                    'name': 'Marina Stay PG - OMR',
                    'address': '303, Rajiv Gandhi Salai, OMR, Chennai',
                    'city': 'Chennai',
                    'state': 'Tamil Nadu',
                    'latitude': 12.8458,
                    'longitude': 80.2389,
                    'description': 'Comfortable PG in IT corridor with excellent connectivity.',
                    'amenities': 'WiFi, AC, TV, Food, Laundry, Security',
                    'contact_phone': '9876543231',
                    'contact_email': 'marina@pghr.com'
                },
                {
                    'name': 'Anna Nagar PG - Chennai',
                    'address': '404, 2nd Avenue, Anna Nagar, Chennai',
                    'city': 'Chennai',
                    'state': 'Tamil Nadu',
                    'latitude': 13.0891,
                    'longitude': 80.2096,
                    'description': 'Premium PG in prime residential area with all modern amenities.',
                    'amenities': 'WiFi, AC, TV, Fridge, Housekeeping, Security',
                    'contact_phone': '9876543232',
                    'contact_email': 'annanagar@pghr.com'
                },
                # Pune PGs
                {
                    'name': 'Oxford PG - Hinjewadi',
                    'address': '505, Phase 1, Hinjewadi, Pune',
                    'city': 'Pune',
                    'state': 'Maharashtra',
                    'latitude': 18.5913,
                    'longitude': 73.7389,
                    'description': 'Modern PG near IT park with excellent facilities for professionals.',
                    'amenities': 'WiFi, AC, TV, Gym, Food, 24/7 Security',
                    'contact_phone': '9876543241',
                    'contact_email': 'oxford@pghr.com'
                },
                {
                    'name': 'Koregaon Park PG - Pune',
                    'address': '606, North Main Road, Koregaon Park, Pune',
                    'city': 'Pune',
                    'state': 'Maharashtra',
                    'latitude': 18.5369,
                    'longitude': 73.8933,
                    'description': 'Luxury PG in upscale area with premium amenities.',
                    'amenities': 'WiFi, AC, TV, Washing Machine, Parking, Security',
                    'contact_phone': '9876543242',
                    'contact_email': 'koregaon@pghr.com'
                },
                # Mumbai PGs
                {
                    'name': 'Marine Lines PG - Andheri',
                    'address': '707, Link Road, Andheri West, Mumbai',
                    'city': 'Mumbai',
                    'state': 'Maharashtra',
                    'latitude': 19.1356,
                    'longitude': 72.8205,
                    'description': 'Premium PG in prime location with excellent connectivity.',
                    'amenities': 'WiFi, AC, TV, Food, Laundry, Security',
                    'contact_phone': '9876543251',
                    'contact_email': 'marinelines@pghr.com'
                },
                {
                    'name': 'Powai PG - Mumbai',
                    'address': '808, Hiranandani Gardens, Powai, Mumbai',
                    'city': 'Mumbai',
                    'state': 'Maharashtra',
                    'latitude': 19.1197,
                    'longitude': 72.9051,
                    'description': 'Luxury PG near IIT Bombay with world-class amenities.',
                    'amenities': 'WiFi, AC, TV, Gym, Swimming Pool, Security',
                    'contact_phone': '9876543252',
                    'contact_email': 'powai@pghr.com'
                },
                # Delhi PGs
                {
                    'name': 'Capital PG - Dwarka',
                    'address': '909, Sector 10, Dwarka, New Delhi',
                    'city': 'Delhi',
                    'state': 'Delhi',
                    'latitude': 28.5860,
                    'longitude': 77.0470,
                    'description': 'Modern PG with excellent connectivity to metro and airport.',
                    'amenities': 'WiFi, AC, TV, Food, Parking, Security',
                    'contact_phone': '9876543261',
                    'contact_email': 'capital@pghr.com'
                },
                {
                    'name': 'Connaught Place PG - Delhi',
                    'address': '1010, Barakhamba Road, Connaught Place, New Delhi',
                    'city': 'Delhi',
                    'state': 'Delhi',
                    'latitude': 28.6315,
                    'longitude': 77.2167,
                    'description': 'Premium PG in heart of Delhi with all modern amenities.',
                    'amenities': 'WiFi, AC, TV, Fridge, Housekeeping, Security',
                    'contact_phone': '9876543262',
                    'contact_email': 'cp@pghr.com'
                }
            ]
            
            for pg_data in pg_houses:
                pg = PGHouse(**pg_data)
                db.session.add(pg)
            
            db.session.flush()
            
            # Create sample rooms for each PG
            room_types = [
                ('single', 'Single Occupancy', 8000, 1),
                ('double', 'Double Sharing', 6000, 2),
                ('triple', 'Triple Sharing', 4500, 3),
                ('dormitory', 'Dormitory', 3000, 6)
            ]
            
            for pg in PGHouse.query.all():
                for i, (room_type, type_name, rent, capacity) in enumerate(room_types, 1):
                    for j in range(1, 4):  # 3 rooms of each type
                        room = Room(
                            pg_house_id=pg.id,
                            room_number=f'{room_type[0].upper()}{j}',
                            room_type=room_type,
                            rent_per_month=rent,
                            deposit_amount=rent,
                            capacity=capacity,
                            occupied_beds=0,
                            amenities='Bed, Wardrobe, Study Table, Chair',
                            description=f'{type_name} room with all basic amenities',
                            is_available=True
                        )
                        db.session.add(room)
            
            # Create sample menu items for mess
            menu_items = [
                ('Masala Dosa', 'Crispy dosa with potato masala filling', 'breakfast', 60, True),
                ('Idli Sambar', 'Soft idlis with sambar and chutney', 'breakfast', 40, True),
                ('Poha', 'Flattened rice with spices and peanuts', 'breakfast', 35, True),
                ('North Indian Thali', 'Complete meal with roti, rice, dal, sabzi, and dessert', 'lunch', 120, True),
                ('South Indian Meals', 'Rice, sambar, rasam, poriyal, and curd', 'lunch', 100, True),
                ('Chapati Curry', '3 chapatis with vegetable curry', 'dinner', 80, True),
                ('Fried Rice', 'Chinese style fried rice with vegetables', 'dinner', 90, True),
                ('Samosa', 'Crispy pastry with potato filling', 'snack', 20, True),
                ('Vada Pav', 'Mumbai style vada pav', 'snack', 30, True),
                ('Tea', 'Hot masala tea', 'beverage', 15, True),
                ('Coffee', 'Filter coffee', 'beverage', 20, True),
                ('Cold Drink', 'Assorted cold beverages', 'beverage', 25, True),
                ('Chicken Biryani', 'Aromatic rice with chicken and spices', 'lunch', 180, False),
                ('Egg Curry', 'Spicy egg curry with gravy', 'dinner', 100, False),
            ]
            
            for name, desc, category, price, is_veg in menu_items:
                item = MenuItem(
                    name=name,
                    description=desc,
                    category=category,
                    price=price,
                    is_veg=is_veg,
                    is_available=True
                )
                db.session.add(item)
        
        db.session.commit()
        print("Database initialized successfully!")

# ==================== MAIN ====================

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
