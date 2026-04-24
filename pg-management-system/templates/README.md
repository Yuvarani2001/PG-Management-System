# PG House and Mess Management System

A comprehensive web-based application for managing Paying Guest (PG) accommodations with integrated restaurant billing, UPI payments, and Google Maps integration.

## Features

### For Administrators
- **Dashboard**: Overview with statistics, charts, and recent activities
- **PG House Management**: Add and manage multiple PG locations
- **Room Management**: Track room availability, capacity, and occupancy
- **Booking Management**: View and manage all room bookings
- **User Management**: Manage registered customers
- **Announcements**: Post important notices for residents
- **Support Tickets**: Handle resident complaints and requests
- **Mess Menu**: Manage food items and pricing
- **Billing System**: Create and manage mess bills

### For Customers
- **Browse Rooms**: View available rooms across different PG locations
- **Book Rooms**: Online room booking with date selection
- **My Bookings**: Track booking history and payment status
- **Announcements**: View important notices from management
- **Support Tickets**: Raise complaints and service requests
- **My Bills**: View and pay mess bills

### Payment Integration
- **UPI Payments**: Secure payments via Razorpay (Google Pay, PhonePe, Paytm)
- **Card Payments**: Credit/Debit card support
- **Net Banking**: All major banks supported

### Map Integration
- **Google Maps**: View PG locations on an interactive map
- **Location Details**: Get directions and contact information

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Backend**: Python, Flask
- **Database**: SQLite (can be upgraded to MySQL/PostgreSQL)
- **Payment Gateway**: Razorpay
- **Maps**: Google Maps API
- **Authentication**: Flask-Login
- **Forms**: Flask-WTF, WTForms

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Step 1: Clone the Repository
```bash
git clone https://github.com/yourusername/pg-management-system.git
cd pg-management-system
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
```bash
cp .env.example .env
```

Edit the `.env` file and add your:
- Razorpay API keys (get from https://dashboard.razorpay.com/)
- Google Maps API key (get from https://developers.google.com/maps/)
- Secret key for Flask

### Step 5: Initialize Database
```bash
python app.py
```
The database will be automatically created and populated with sample data.

### Step 6: Run the Application
```bash
python app.py
```

The application will be available at: http://localhost:5000

## Default Login Credentials

### Admin Account
- **Email**: admin@pghr.com
- **Password**: admin123

### Customer Account
Create a new customer account through the signup page.

## Project Structure

```
pg-management-system/
├── app.py                  # Main application file
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── README.md              # Project documentation
├── pghr/                  # Application package
│   ├── __init__.py
│   ├── models.py          # Database models
│   ├── forms.py           # WTForms
│   └── utils.py           # Utility functions
├── static/                # Static files
│   ├── css/              # Stylesheets
│   ├── js/               # JavaScript files
│   └── images/           # Images
└── templates/            # HTML templates
    ├── index/            # Public pages
    ├── admin/            # Admin dashboard
    └── customer/         # Customer portal
```

## Key Features Explained

### Room Booking System
- Customers can browse available rooms
- Filter by PG location, room type, and price
- Book rooms with check-in/check-out dates
- Secure online payment integration

### Restaurant Billing
- Admin can create bills for customers
- Add multiple menu items
- Automatic tax calculation (5%)
- Online payment for bills

### Support Ticket System
- Customers can raise tickets for issues
- Categorize tickets (cleaning, maintenance, complaint)
- Priority levels (low, medium, high, urgent)
- Admin can assign and resolve tickets

### Announcement System
- Admin can post announcements
- Priority levels for important notices
- Category-based announcements
- Customers can view all announcements

## API Endpoints

### Public APIs
- `GET /api/pg-locations` - Get all PG locations for map
- `GET /api/rooms/<pg_id>` - Get rooms for a specific PG

### Payment APIs
- `POST /payment/verify` - Verify room booking payment
- `POST /payment/bill/verify` - Verify restaurant bill payment

## Security Features

- Password hashing with Werkzeug
- CSRF protection on all forms
- Session-based authentication
- Role-based access control (Admin/Customer)
- Secure payment processing via Razorpay

## Customization

### Adding New PG Locations
1. Login as admin
2. Go to "PG Houses" section
3. Click "Add PG House"
4. Fill in the details including latitude and longitude for map

### Adding Menu Items
1. Login as admin
2. Go to "Menu Items" section
3. Click "Add Item"
4. Set name, description, category, and price

### Customizing Payment Gateway
1. Sign up at https://razorpay.com/
2. Get your API keys from the dashboard
3. Update the `.env` file with your keys

## Troubleshooting

### Database Issues
If you encounter database errors:
```bash
# Delete the existing database
rm pghr.db

# Run the application again to recreate
python app.py
```

### Payment Issues
- Ensure Razorpay API keys are correct
- Check if you're using test keys for testing
- Verify the order is created before payment

### Map Issues
- Ensure Google Maps API key is valid
- Check if Maps JavaScript API is enabled
- Verify billing is set up for the project

## Future Enhancements

- [ ] Email notifications for bookings and tickets
- [ ] SMS notifications using Twilio
- [ ] Room photos upload functionality
- [ ] Advanced reporting and analytics
- [ ] Mobile app (React Native/Flutter)
- [ ] Multi-language support
- [ ] Review and rating system
- [ ] Referral program

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support, email info@pghr.com or create an issue on GitHub.

## Acknowledgments

- Bootstrap 5 for the UI framework
- Flask for the web framework
- Razorpay for payment processing
- Google Maps Platform for map integration
