// Customer Dashboard JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Sidebar toggle
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('show');
        });
    }

    // Auto-hide alerts
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Room filter functionality
    const pgFilter = document.getElementById('pgFilter');
    const typeFilter = document.getElementById('typeFilter');
    const priceFilter = document.getElementById('priceFilter');
    
    if (pgFilter || typeFilter || priceFilter) {
        [pgFilter, typeFilter, priceFilter].forEach(filter => {
            if (filter) {
                filter.addEventListener('change', filterRooms);
            }
        });
    }

    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
});

// Filter rooms based on selected criteria
function filterRooms() {
    const pgFilter = document.getElementById('pgFilter');
    const typeFilter = document.getElementById('typeFilter');
    const priceFilter = document.getElementById('priceFilter');
    
    const pgValue = pgFilter ? pgFilter.value : '';
    const typeValue = typeFilter ? typeFilter.value : '';
    const priceValue = priceFilter ? priceFilter.value : '';
    
    const rooms = document.querySelectorAll('.room-card-wrapper');
    
    rooms.forEach(room => {
        const pg = room.dataset.pg;
        const type = room.dataset.type;
        const price = parseInt(room.dataset.price);
        
        let show = true;
        
        if (pgValue && pg !== pgValue) show = false;
        if (typeValue && type !== typeValue) show = false;
        if (priceValue) {
            if (priceValue === '0-5000' && price >= 5000) show = false;
            if (priceValue === '5000-8000' && (price < 5000 || price > 8000)) show = false;
            if (priceValue === '8000+' && price <= 8000) show = false;
        }
        
        room.style.display = show ? '' : 'none';
    });
}

// Calculate booking total
function calculateBookingTotal() {
    const rentPerMonth = parseFloat(document.getElementById('rentPerMonth').value) || 0;
    const deposit = parseFloat(document.getElementById('depositAmount').value) || 0;
    const months = parseInt(document.getElementById('bookingMonths').value) || 1;
    
    const total = (rentPerMonth * months) + deposit;
    document.getElementById('totalAmount').textContent = '₹' + total.toLocaleString('en-IN');
}

// Update quantity for menu items in billing
function updateQuantity(itemId, change) {
    const qtyInput = document.getElementById(`qty-${itemId}`);
    if (qtyInput) {
        let qty = parseInt(qtyInput.value) + change;
        if (qty < 0) qty = 0;
        qtyInput.value = qty;
    }
}
