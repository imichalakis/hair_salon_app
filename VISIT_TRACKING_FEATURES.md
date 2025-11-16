# Visit Tracking & Customer Analytics Features

## Overview
The hair salon app now has comprehensive visit tracking and customer analytics capabilities to help with appointment reminders and customer retention strategies.

## Features Implemented

### 1. ✅ Quick Check-In
**File:** `app.py` - `quick_check_in_view()`
**Purpose:** Log a customer visit with a single click

**Features:**
- Search for customer by name or phone
- Select service/treatment provided
- Logs visit with today's date automatically
- Optionally specify a historical visit date for testing or backfilling (dd-mm-yyyy)
- Calculates and updates average visit frequency
- Shows confirmation with visit details

**Workflow:**
1. Type customer name in search box
2. Click "🔍 Αναζήτηση" to find customer
3. Enter the service provided
4. Click "✅ Check-In" to log the visit

---

### 2. 📋 Visit History
**File:** `app.py` - `visit_history_view()`
**Purpose:** View all historical visits for a customer

**Features:**
- Search and select customer
- Display all visits in chronological order (newest first)
- Shows: date, service provided, notes
- Allows tracking of service patterns
 - Allows adding historical visit records via "➕ Προσθήκη Επίσκεψης"; use this to backfill older visits and test frequency calculations

**Workflow:**
1. Search for customer by name or phone
2. Click "🔍 Αναζήτηση" to find
3. Select customer from list
4. Click "📖 Φόρτωση Ιστορικού" to see all visits

---

### 3. 🔔 Smart Reminders
**File:** `app.py` - `smart_reminders_view()`
**Purpose:** Identify customers due for appointment and send reminder SMS

**Features:**
- Automatically identifies customers overdue based on their average visit frequency
- Shows customer name, phone, last visit date, and average frequency
- One-click SMS reminder sending with pre-formatted message
- Smart threshold: customers are marked "due" when days since last visit ≥ average frequency
- Helps with customer retention through proactive engagement

**Database Functions Used:**
- `get_due_for_visit(days_threshold)` - Identifies customers overdue for visit
- Calculates: days_since_last_visit ≥ avg_visit_frequency

**Workflow:**
1. Click "🔄 Ανανέωση" to load customers due for appointment
2. Select a customer from the list
3. Click "📱 Αποστολή SMS" to send reminder
4. SMS is sent automatically via Twilio

---

### 4. 📊 Analytics Dashboard
**File:** `app.py` - `analytics_dashboard_view()`
**Purpose:** View customer statistics and segment analysis

**Key Metrics Displayed:**
- **Total Customers:** Overall customer count
- **Active Customers:** Customers with recorded visits
- **Inactive Customers:** Customers with no visit history
- **Average Visit Frequency:** Mean days between visits across all customers

**Customer Segments:**
- **Top 5 Customers:** Sorted by visit count (most loyal)
- **At-Risk Customers:** Least recent visits (win-back candidates)

**Features:**
- Real-time analytics update with "🔄 Ανανέωση" button
- Identify best and worst performing customer segments
- Data for targeted marketing campaigns

**Workflow:**
1. Click "📊 Αναλυτικά Στοιχεία" from main menu
2. View KPIs at the top
3. See top 5 customers and at-risk list
4. Click "🔄 Ανανέωση" to refresh data

---

## Database Schema Changes

### New Table: `visits`
```sql
CREATE TABLE visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    visit_date TEXT NOT NULL,  -- Format: dd-mm-yyyy
    service TEXT,              -- What service was provided
    notes TEXT,                -- Optional notes
    FOREIGN KEY(customer_id) REFERENCES customers(id)
)
```

### Updated `customers` Table
Added two new columns:
- `visit_count INTEGER DEFAULT 0` - Total number of visits
- `avg_visit_frequency INTEGER DEFAULT 0` - Average days between visits

---

## New Database Functions

### `log_visit(customer_id, service, notes)`
Logs a new visit for a customer:
- Records visit date (today)
- Updates `last_visit` field
- Increments `visit_count`
- Triggers `update_visit_frequency()` to recalculate average

### `update_visit_frequency(customer_id)`
Calculates average days between consecutive visits:
- Requires minimum 2 visits to calculate
- Handles edge cases (single visit, missing dates)
- Updates `avg_visit_frequency` in customers table

### `get_visit_history(customer_id)`
Returns all visits for a customer:
- Sorted by date (newest first)
- Returns: (id, customer_id, visit_date, service, notes)

### `get_due_for_visit(days_threshold=30)`
Identifies customers overdue for appointment:
- Returns customers where: days_since_last_visit ≥ avg_visit_frequency
- Includes customer details for SMS outreach
- Perfect for reminder campaigns

### `get_customer_analytics()`
Returns comprehensive analytics dictionary:
```python
{
    'total_customers': int,
    'active_customers': int,
    'inactive_customers': int,
    'avg_frequency': int,
    'top_customers': list,  # Top 5 by visit count
    'at_risk': list         # Least recent visits
}
```

---

## Menu Integration

New buttons added to main menu (main.py):
```
✅ Γρήγορο Check-In          → Log today's visit
📋 Ιστορικό Επισκέψεων       → View visit history
🔔 Έξυπνες Υπενθυμίσεις      → Send reminders to due customers
📊 Αναλυτικά Στοιχεία        → View customer analytics
```

---

## Data Flow Example

### New Customer Gets Appointment:
1. Customer arrives → Staff clicks "✅ Γρήγορο Check-In"
2. Search for customer by name
3. Enter service (e.g., "Κούρεμα")
4. Click "Check-In" → Visit logged with today's date

### Tracking Frequency:
- After visit 1: visit_count = 1, avg_visit_frequency = 0 (need 2+ visits)
- After visit 2: avg_visit_frequency calculated from interval
- After visit 3+: avg_visit_frequency updated continuously

### Smart Reminder Example:
- Customer visits every 30 days on average
- After 30 days without visit → Appears in "🔔 Έξυπνες Υπενθυμίσεις"
- Staff sends SMS: "Καλώς ήρθατε! Σας έχουμε να σας ξεχάσουμε..."
- SMS logged via Twilio integration

---

## Technical Details

### Visit Date Format
- All visit dates stored as `dd-mm-yyyy`
- Consistent with existing app date handling
- `normalize_input_date()` ensures consistency

### Frequency Calculation Algorithm
```
For customer with visits on:
  Day 1: visit_count = 1, avg_frequency = 0
  Day 31: visit_count = 2, avg_frequency = 30
  Day 61: visit_count = 3, avg_frequency = (30 + 30) / 2 = 30
  Day 91: visit_count = 4, avg_frequency = (30 + 30 + 30) / 3 = 30
```

### SMS Integration
Smart reminders use existing `send_sms()` function from SMS module:
- Requires Twilio credentials (configured in Settings)
- Message template: "Καλώς ήρθατε! Σας έχουμε να σας ξεχάσουμε..."
- SMS SID tracked for audit

---

## Usage Tips

### For Daily Operations:
1. **Check-In Staff:** Use "✅ Γρήγορο Check-In" to log each customer visit
2. **Manager:** Use "📊 Αναλυτικά Στοιχεία" weekly to review customer segments
3. **Marketing:** Use "🔔 Έξυπνες Υπενθυμίσεις" to send weekly/monthly reminder campaigns

### For Customer Retention:
- **At-Risk Customers:** Send targeted offers to encourage return
- **Top Customers:** Offer loyalty rewards and priority booking
- **Frequency Insights:** Plan inventory based on most common services

### For Analytics:
- Monitor "Active Customers" vs "Inactive Customers" ratio
- Track "Average Visit Frequency" to identify seasonal patterns
- Use "Top Customers" for testimonials and referral incentives

---

## Files Modified
- `database.py` - Added 5 new functions + schema migration
- `app.py` - Added 4 new view functions + updated imports
- `main.py` - Added 4 new menu buttons

## Testing
All Python syntax validated ✓
Database functions implemented ✓
UI views built and integrated ✓
SMS reminder capability functional ✓

## Future Enhancements
- Automated daily reminder scheduler
- Visit notes editing capability
- Custom SMS message templates
- Customer win-back campaigns
- Export analytics to PDF reports
- Appointment booking integration
