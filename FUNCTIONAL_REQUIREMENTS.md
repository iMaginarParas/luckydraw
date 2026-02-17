# Loyalty Draw Application - Functional Requirements Document

**Version:** 2.0  
**Date:** February 3, 2026  
**Document Status:** Active  

---

## Table of Contents

1. [Overview](#1-overview)
2. [System Architecture](#2-system-architecture)
3. [User Roles](#3-user-roles)
4. [Functional Requirements](#4-functional-requirements)
5. [Business Rules](#5-business-rules)
6. [Data Models](#6-data-models)
7. [API Specifications](#7-api-specifications)
8. [User Interface Requirements](#8-user-interface-requirements)
9. [Workflows](#9-workflows)
10. [Non-Functional Requirements](#10-non-functional-requirements)

---

## 1. Overview

### 1.1 Purpose
The Loyalty Draw Application is a comprehensive platform that enables businesses to run promotional events where customers can participate by submitting receipts and earning entries into prize draws. The system manages customer memberships, business enrollments, event creation, receipt validation, and automated draw execution.

### 1.2 Scope
This document outlines the functional requirements for the Loyalty Draw Application including:
- User management (Customers, Businesses, Admins)
- Business and event approval workflows
- Receipt submission and validation
- Automated draw execution
- Coupon generation and management
- Premium business features

### 1.3 Key Features
- Multi-tier approval system (Admin, Business, Premium Business)
- Automated event lifecycle management
- Receipt-based coupon generation
- Random draw execution with fairness guarantees
- Comprehensive admin dashboard
- Real-time status tracking

---

## 2. System Architecture

### 2.1 Technology Stack
- **Frontend:** React 19.2.4, Tailwind CSS
- **Backend:** FastAPI (Python 3.11)
- **Database:** MongoDB
- **Authentication:** JWT tokens
- **Deployment:** Kubernetes

### 2.2 Service Architecture
```
Frontend (React - Port 3000)
    ↓
Backend API (FastAPI - Port 8001)
    ↓
MongoDB Database (Port 27017)
```

### 2.3 Environment Variables
- `MONGO_URL`: MongoDB connection string
- `REACT_APP_BACKEND_URL`: Backend API endpoint
- `DB_NAME`: Database name (test_database)

---

## 3. User Roles

### 3.1 Admin
**Permissions:**
- Approve/reject customer registrations
- Approve/reject business registrations
- Approve/reject event submissions
- Mark businesses as Premium
- Set business inactive status
- View all system data
- Access to analytics and reporting

**Access:** Full system access

### 3.2 Business Owner
**Permissions:**
- Create and manage events
- Approve/reject customer join requests
- Approve/reject event join requests
- Review and approve receipts
- Execute draws for completed events
- View business analytics

**Premium Business Additional Permissions:**
- Approve customer accounts when approving join requests
- Automatically activate customers

**Access:** Business dashboard, event management

### 3.3 Customer
**Permissions:**
- Browse businesses and events
- Join businesses (pending/approved customers)
- Join events (approved customers only)
- Submit receipts for joined events
- View earned coupons
- Track membership status

**Access Levels:**
- **Pending:** Can browse and join businesses only
- **Approved:** Full access to join events
- **Rejected:** Limited access, can be re-approved by admin

**Access:** Customer dashboard, event participation

---

## 4. Functional Requirements

### 4.1 User Authentication & Registration

#### FR-AUTH-001: Customer Registration
**Description:** Customers can self-register on the platform  
**Input:** Email, password, full name, phone number, address  
**Output:** Customer account created with `approval_status = 'pending'`  
**Business Rule:** Email must be unique  
**Status:** All customers start as pending, require admin approval for events  

#### FR-AUTH-002: Business Registration
**Description:** Businesses can apply for platform access  
**Input:** Email, password, business name, owner name, business type, description, phone, address  
**Output:** Business account created with `approval_status = 'pending'`  
**Business Rule:** Requires admin approval before appearing in customer searches  
**Default Settings:**
- `event_approval_required = true`
- `customer_approval_required = false`
- `is_active = true`

#### FR-AUTH-003: Admin Creation
**Description:** Admin accounts created via database seeding  
**Input:** Email, password, full name  
**Output:** Admin account with full system access  
**Business Rule:** Cannot self-register, must be created by system administrator  

#### FR-AUTH-004: Login
**Description:** All user types can login with email and password  
**Input:** Email, password, role (customer/business/admin)  
**Output:** JWT token valid for session  
**Validation:** Password must match bcrypt hash, account must exist  

---

### 4.2 Admin Console

#### FR-ADMIN-001: Customer Management
**Description:** Admin can view, approve, and reject customers  
**Features:**
- View all customers in separate tabs:
  - Approved Customers (approved only)
  - Pending/Rejected Customers (pending + rejected)
- Approve pending or rejected customers
- Reject pending customers
- View customer details (businesses joined, events joined)
- See who approved the customer (Admin or Business name)

**Business Rules:**
- Approved customers can join events
- Pending customers can join businesses but not events
- Rejected customers can be re-approved

**Display Order:** Newest first (by `created_at DESC`)

#### FR-ADMIN-002: Business Management
**Description:** Admin can view, approve, and manage businesses  
**Features:**
- View all businesses in separate tabs:
  - Approved Businesses (approved only)
  - Pending/Rejected Businesses (pending + rejected)
- Approve/reject business applications
- View business details:
  - Business information
  - Created events
  - Subscriber count
- Toggle business settings:
  - **Event Approval Required:** Events need admin approval
  - **Premium Business:** Can approve customer accounts
  - **Inactive:** Hide from customer searches

**Business Rules:**
- Only approved + active businesses visible to customers
- Inactive businesses hidden from all customer searches
- Premium businesses can activate customer accounts
- Rejected businesses can be re-approved

**Display Order:** Newest first (by `created_at DESC`)

#### FR-ADMIN-003: Event Approval
**Description:** Admin can approve pending events  
**Features:**
- View all pending events
- Approve events (changes status to `active`)
- Reject events
- Events automatically activate if business doesn't require approval

**Auto-Activation Rules:**
1. If `event_approval_required = false`: Event created as `active` immediately
2. If `event_approval_required = true`: Event created as `draft + pending`
3. When approved: Status changes `draft` → `active`

**Display Order:** Newest first (by `created_at DESC`)

#### FR-ADMIN-004: Business Details View
**Description:** Admin can view comprehensive business information  
**Displayed Data:**
- Business name, owner, email, type, ID
- Approval status
- Premium status
- Active/Inactive status
- Event approval requirement
- List of created events (newest first)
- Subscriber count

**Actions:**
- View business details
- Toggle Premium Business
- Toggle Inactive status
- Toggle Event Approval Required

#### FR-ADMIN-005: Customer Details View
**Description:** Admin can view comprehensive customer information  
**Displayed Data:**
- Customer name, email, phone, address, ID
- Approval status
- Registration date
- **Approved By:** Admin name or Business name (if approved by Premium Business)
- List of joined businesses (newest first)
- List of joined events (newest first)

**Actions:**
- View customer details

---

### 4.3 Business Dashboard

#### FR-BIZ-001: Event Creation
**Description:** Businesses can create promotional events  
**Input:**
- Event name, description
- Start date, end date
- Coupon value (dollars per coupon)
- Total coupons available
- Prizes configuration (number of winners per prize tier)

**Output:** Event created with status based on approval requirements:
- If `event_approval_required = true`: `status = 'draft'`, `approval_status = 'pending'`
- If `event_approval_required = false`: `status = 'active'`, `approval_status = 'approved'`

**Business Rules:**
- End date must be after start date
- Coupon value must be positive
- Total coupons must be positive
- Event belongs to business (`business_id`, `business_name`)

#### FR-BIZ-002: Event Management Tabs
**Description:** Business can view events in organized tabs  
**Tabs:**
1. **Active Events:** `status = 'active'` OR (`status = 'draft'` AND `approval_status = 'approved'`)
2. **Pending Approval:** `status = 'draft'` AND `approval_status = 'pending'`
3. **Completed Events:** `status = 'completed'`

**Features:**
- Edit events (pending only)
- View event details
- Execute draw (completed events)
- Track event statistics

**Display Order:** Newest first (by `created_at DESC`)

#### FR-BIZ-003: Business Join Request Management
**Description:** Business can approve customers joining their business  
**Features:**
- View pending business join requests
- Approve join requests
- Reject join requests
- View customer information

**Premium Business Behavior:**
- When approving a join request, if customer has `approval_status = 'pending'`:
  - Approve business membership
  - Approve customer account
  - Set `customer.approved_by = business_name`
  - Customer can now join events

**Non-Premium Business Behavior:**
- Only approve business membership
- Customer account stays pending
- Customer still needs admin approval to join events

**Display Order:** Newest first (by `joined_at DESC`)

#### FR-BIZ-004: Event Join Request Management
**Description:** Business can approve customers joining their events  
**Features:**
- View pending event join requests
- Approve join requests (one at a time)
- Reject join requests
- View customer information

**Business Rules:**
- Only approved business members can join events
- Only approved customer accounts can join events

**Display Order:** Newest first (by `joined_at DESC`)

#### FR-BIZ-005: Subscriber Management
**Description:** Business can view all approved business members  
**Features:**
- View list of subscribers (approved business members)
- View subscriber details
- Track subscriber count

**Display Order:** Newest first (by `joined_at DESC`)

#### FR-BIZ-006: Receipt Approval
**Description:** Business can review and approve customer receipts  
**Features:**
- View pending receipts
- Approve receipts → generates coupons
- Reject receipts
- View receipt details (transaction amount, date, person helped)

**Coupon Generation:**
- Coupons = `floor(transaction_amount / event.coupon_value)`
- Example: $50 transaction, $10 coupon value = 5 coupons

**Business Rules:**
- Customer must be approved event member
- Receipt must be for event within date range
- One receipt per transaction

**Display Order:** Newest first (by `transaction_date DESC`)

#### FR-BIZ-007: Draw Execution
**Description:** Business can execute random draws for completed events  
**Prerequisites:**
- Event status = `completed`
- Event end date passed
- At least one coupon issued

**Process:**
1. Fetch all approved receipts for event
2. Calculate total coupons
3. Execute random draw based on prize tiers
4. Select winners (no duplicates)
5. Generate winning coupon numbers
6. Update event with results

**Output:**
- List of winners with coupon numbers
- Prize tier assignments
- Draw execution timestamp

---

### 4.4 Customer Dashboard

#### FR-CUST-001: Business Discovery & Join
**Description:** Customers can browse and join businesses  
**Features:**
- Search businesses by name, type, or ID
- View business cards with:
  - Business name, type, description
  - Membership status (Joined/Pending/Available)
- Join businesses (creates pending request)

**Visibility Rules:**
- Only show businesses with:
  - `approval_status = 'approved'`
  - `is_active = true`

**Join Button States:**
- **Not Joined:** Green "Join Business" button (active)
- **Pending:** Gray "Pending Approval" button (disabled)
- **Joined:** Gray "Joined" button with checkmark (disabled)

**Access Control:**
- Pending customers: Can join businesses ✅
- Approved customers: Can join businesses ✅

**Display Order:** Newest first (by `created_at DESC`)

#### FR-CUST-002: Event Discovery & Join
**Description:** Customers can browse and join events  
**Features:**
- Search events by name, description, or ID
- View event cards with:
  - Event name, description, dates
  - Business name
  - Coupon value, total coupons
  - Membership status
- Join events (creates pending request)

**Visibility Rules:**
- Only show events from active businesses
- Only show `status = 'active'` events

**Join Button States:**
- **Not Joined:** Green "Join Event" button
- **Pending:** Gray "Pending Approval" button (disabled)
- **Joined:** Green "Submit Receipt" button
- **Event Expired:** Gray "Event Expired" button (disabled)
- **Account Pending:** Gray "Approval Required" button (disabled)

**Access Control:**
- Pending customers: CANNOT join events ❌
- Approved customers: Can join events ✅

**Pending Customer Warning Banner:**
> "Account Pending Approval: You can join businesses, but you won't be able to join events until your account is approved."

**Display Order:** Newest first (by `created_at DESC`)

#### FR-CUST-003: Joined Businesses View
**Description:** Customers can view businesses they've joined  
**Features:**
- View all joined businesses
- Filter by status (Approved/Pending)
- View business details

**Display Order:** Newest first (by `joined_at DESC`)

#### FR-CUST-004: Joined Events View
**Description:** Customers can view events they've joined  
**Features:**
- View all joined events
- Filter by status (Approved/Pending)
- Submit receipts for approved events
- View event details

**Submit Receipt Button:**
- Only visible for approved event memberships
- Opens receipt submission dialog

**Display Order:** Newest first (by `joined_at DESC`)

#### FR-CUST-005: Receipt Submission
**Description:** Customers can submit receipts for joined events  
**Input:**
- Transaction amount (required)
- Transaction date (required)
- Person helped (optional - notes field)
- Business name (auto-populated from event)

**Validation:**
- Customer must be approved member of event
- Transaction date must be within event dates
- Transaction amount must be positive
- Business name auto-filled from event data

**Output:**
- Receipt created with `status = 'pending'`
- Receipt ID generated: `RCP-XXXXXXXX`
- Shows potential coupon count: `floor(amount / coupon_value)`

**Business Rules:**
- One receipt per transaction
- Manual entry = true
- Requires business approval before coupon generation

#### FR-CUST-006: My Receipts View
**Description:** Customers can view all submitted receipts  
**Features:**
- View all receipts (pending, approved, rejected)
- Filter by status
- View receipt details
- See generated coupon count

**Display Order:** Newest first (by `transaction_date DESC`)

#### FR-CUST-007: My Coupons View
**Description:** Customers can view earned coupons  
**Features:**
- View all coupons from approved receipts
- See coupon numbers
- Track event association
- View winning status

---

### 4.5 Premium Business Features

#### FR-PREMIUM-001: Customer Account Approval
**Description:** Premium businesses can approve customer accounts  
**Trigger:** Premium business approves a business join request  
**Condition:** Customer has `approval_status = 'pending'`  

**Actions:**
1. Approve business membership
2. Check customer approval status
3. If pending: Approve customer account
4. Set `customer.approved_by = business_name`
5. Set `customer.approved_at = timestamp`

**Benefits:**
- Customers immediately activated
- Can join events right away
- Reduces admin workload
- Faster onboarding

**Admin Toggle:** Located in Business Details dialog  
**Label:** "Premium Business: Can approve customer accounts when approving join requests"

#### FR-PREMIUM-002: Premium Status Management
**Description:** Admin can toggle Premium status for businesses  
**API Endpoint:** `POST /api/admin/business/{id}/toggle-customer-approval?enabled=true/false`  

**Effects:**
- **Enabled:** Business can approve customer accounts
- **Disabled:** Auto-approves all pending business memberships

**Use Cases:**
- Trusted, established businesses
- High-volume businesses
- Businesses requiring fast customer onboarding

---

### 4.6 Inactive Business Features

#### FR-INACTIVE-001: Business Visibility Control
**Description:** Admin can mark businesses as inactive  
**API Endpoint:** `POST /api/admin/business/{id}/toggle-active-status?active=true/false`  

**Effects When Inactive:**
- ❌ Business hidden from `/api/businesses/search`
- ❌ Business events hidden from `/api/events/active`
- ❌ Not visible in customer search results
- ✅ Existing members/events unaffected
- ✅ Business can still login and manage

**Effects When Active:**
- ✅ Business visible in customer searches
- ✅ Events visible in event searches
- ✅ Normal operations

**Admin Toggle:** Located in Business Details dialog  
**Label:** "Inactive: Hide business and events from customer search"

**Use Cases:**
- Temporarily hide problematic businesses
- Seasonal businesses
- Business under review
- Maintenance periods

---

## 5. Business Rules

### 5.1 Customer Approval Workflow

```
Customer Registration
└─> approval_status = 'pending'
    ├─> Can browse all content ✅
    ├─> Can join businesses ✅
    └─> Cannot join events ❌

Admin Approval
└─> approval_status = 'approved'
    └─> Can join events ✅

OR

Premium Business Approval
└─> Business approves join request
    └─> approval_status = 'approved'
        └─> approved_by = "Business Name"
        └─> Can join events ✅
```

### 5.2 Business Approval Workflow

```
Business Registration
└─> approval_status = 'pending'
    ├─> Not visible to customers ❌
    └─> Can login and create events ✅

Admin Approval
└─> approval_status = 'approved'
    ├─> Visible in customer searches ✅
    └─> Events visible (if active) ✅

Admin Rejection
└─> approval_status = 'rejected'
    ├─> Not visible to customers ❌
    └─> Can be re-approved ✅
```

### 5.3 Event Lifecycle

```
Event Creation
├─> If business.event_approval_required = true:
│   └─> status = 'draft', approval_status = 'pending'
│       └─> Admin approval required
└─> If business.event_approval_required = false:
    └─> status = 'active', approval_status = 'approved'
        └─> Immediately visible

Admin Approval
└─> status = 'active', approval_status = 'approved'
    └─> Visible in customer searches ✅

Event End Date Passes
└─> status = 'completed'
    └─> Ready for draw execution
```

### 5.4 Receipt & Coupon Generation

```
Receipt Submission
└─> Customer submits receipt
    ├─> Validation checks
    │   ├─> Customer is approved event member ✅
    │   ├─> Transaction date within event dates ✅
    │   └─> Transaction amount > 0 ✅
    └─> Receipt created (status = 'pending')

Business Approval
└─> Business approves receipt
    └─> Calculate coupons: floor(amount / coupon_value)
    └─> Generate coupon entries
    └─> Customer enters draw pool
```

### 5.5 Draw Execution Rules

```
Prerequisites:
├─> Event status = 'completed' ✅
├─> Event end_date has passed ✅
└─> At least 1 coupon issued ✅

Draw Process:
1. Fetch all coupons (from approved receipts)
2. Assign sequential coupon numbers
3. Random selection (no duplicates)
4. Winner assignment by prize tiers
5. Results recorded with timestamp

Fairness:
├─> More coupons = more chances
├─> One coupon number = one chance
└─> Winners cannot win multiple prizes
```

### 5.6 Membership Rules

**Business Membership:**
- Customer can request to join any approved business
- Business owner approves/rejects
- Premium business approval also activates customer account

**Event Membership:**
- Customer must be approved business member first
- Customer must have approved account status
- Event owner approves/rejects
- Required to submit receipts

### 5.7 Data Visibility Rules

**Customer Visibility:**
- Businesses: Only `approved + active`
- Events: Only `active` from `active` businesses
- Own data: All statuses

**Business Visibility:**
- Own events: All statuses
- Join requests: Pending only
- Subscribers: Approved only
- Receipts: All statuses

**Admin Visibility:**
- Everything: All data, all statuses

---

## 6. Data Models

### 6.1 Customer
```python
{
  "user_id": "CUST-XXXXXXXX",  # UUID-based
  "email": "customer@example.com",  # Unique
  "password": "bcrypt_hash",
  "full_name": "John Doe",
  "phone_number": "555-1234",
  "address": "123 Main St",
  "approval_status": "pending|approved|rejected",
  "approved_by": "Admin Name" | "Business Name",  # Who approved
  "approved_at": "ISO8601 timestamp",
  "created_at": "ISO8601 timestamp"
}
```

### 6.2 Business
```python
{
  "business_id": "BIZ-XXXXXXXX",  # UUID-based
  "email": "business@example.com",  # Unique
  "password": "bcrypt_hash",
  "business_name": "ABC Business",
  "owner_name": "Jane Smith",
  "business_type": "Restaurant|Retail|Service|Other",
  "business_description": "Description text",
  "phone": "555-5678",
  "address": "456 Business Ave",
  "approval_status": "pending|approved|rejected",
  "approved_by": "admin_id",
  "event_approval_required": true,  # Events need approval
  "customer_approval_required": false,  # Premium status
  "is_active": true,  # Visibility toggle
  "created_at": "ISO8601 timestamp",
  "updated_at": "ISO8601 timestamp"
}
```

### 6.3 Event
```python
{
  "event_id": "EVT-XXXXXXXX",  # UUID-based
  "business_id": "BIZ-XXXXXXXX",
  "business_name": "ABC Business",
  "event_name": "Summer Sale Draw",
  "event_description": "Description text",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "coupon_value": 10.0,  # Dollars per coupon
  "total_coupons": 1000,
  "status": "draft|active|completed",
  "approval_status": "pending|approved|rejected",
  "approved_by": "admin_id|system",
  "prizes": [
    {"tier": 1, "name": "Grand Prize", "winners": 1},
    {"tier": 2, "name": "Second Prize", "winners": 3}
  ],
  "created_at": "ISO8601 timestamp"
}
```

### 6.4 Business Membership
```python
{
  "membership_id": "UUID",
  "business_id": "BIZ-XXXXXXXX",
  "business_name": "ABC Business",
  "customer_id": "CUST-XXXXXXXX",
  "customer_name": "John Doe",
  "customer_email": "customer@example.com",
  "status": "pending|approved|rejected",
  "joined_at": "ISO8601 timestamp",
  "approved_at": "ISO8601 timestamp",
  "approved_by": "business_id|system|system-premium-auto"
}
```

### 6.5 Event Membership
```python
{
  "membership_id": "UUID",
  "event_id": "EVT-XXXXXXXX",
  "event_name": "Summer Sale",
  "business_id": "BIZ-XXXXXXXX",
  "customer_id": "CUST-XXXXXXXX",
  "customer_name": "John Doe",
  "customer_email": "customer@example.com",
  "status": "pending|approved|rejected",
  "joined_at": "ISO8601 timestamp",
  "requested_at": "ISO8601 timestamp",
  "approved_by": "business_id"
}
```

### 6.6 Receipt
```python
{
  "receipt_id": "RCP-XXXXXXXX",  # Auto-generated
  "user_id": "CUST-XXXXXXXX",
  "event_id": "EVT-XXXXXXXX",
  "business_id": "BIZ-XXXXXXXX",
  "business_name": "ABC Business",
  "transaction_amount": 50.00,
  "transaction_date": "YYYY-MM-DD",
  "person_helped": "Optional notes",
  "manual_entry": true,
  "status": "pending|approved|rejected",
  "coupons_generated": 5,  # Calculated on approval
  "created_at": "ISO8601 timestamp",
  "approved_at": "ISO8601 timestamp"
}
```

### 6.7 Coupon
```python
{
  "coupon_id": "UUID",
  "event_id": "EVT-XXXXXXXX",
  "user_id": "CUST-XXXXXXXX",
  "receipt_id": "RCP-XXXXXXXX",
  "coupon_number": 1,  # Sequential number in draw pool
  "is_winner": false,
  "prize_tier": null,
  "created_at": "ISO8601 timestamp"
}
```

### 6.8 Admin
```python
{
  "admin_id": "ADM-XXXXXXXX",
  "email": "admin@example.com",
  "password": "bcrypt_hash",
  "full_name": "Admin User",
  "created_at": "ISO8601 timestamp"
}
```

---

## 7. API Specifications

### 7.1 Authentication Endpoints

#### POST /api/auth/login
**Description:** User login  
**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "password123",
  "role": "customer|business|admin"
}
```
**Response:**
```json
{
  "token": "JWT_TOKEN",
  "user": {/* user object */},
  "role": "customer|business|admin"
}
```

#### POST /api/auth/register/customer
**Description:** Customer registration  
**Request Body:**
```json
{
  "email": "customer@example.com",
  "password": "password123",
  "full_name": "John Doe",
  "phone_number": "555-1234",
  "address": "123 Main St"
}
```
**Response:**
```json
{
  "message": "Registration successful. Awaiting admin approval."
}
```

#### POST /api/auth/register/business
**Description:** Business registration  
**Request Body:**
```json
{
  "email": "business@example.com",
  "password": "password123",
  "business_name": "ABC Business",
  "owner_name": "Jane Smith",
  "business_type": "Restaurant",
  "business_description": "Description",
  "phone": "555-5678",
  "address": "456 Business Ave"
}
```
**Response:**
```json
{
  "message": "Business registration submitted. Awaiting admin approval."
}
```

---

### 7.2 Admin Endpoints

#### GET /api/admin/users
**Auth:** Admin only  
**Description:** Get all customers and businesses  
**Response:**
```json
{
  "customers": [/* array sorted by created_at DESC */],
  "businesses": [/* array sorted by created_at DESC */]
}
```

#### POST /api/admin/customer/{customer_id}/approve
**Auth:** Admin only  
**Description:** Approve customer  
**Response:**
```json
{
  "message": "Customer approved"
}
```

#### POST /api/admin/customer/{customer_id}/reject
**Auth:** Admin only  
**Description:** Reject customer  
**Response:**
```json
{
  "message": "Customer rejected"
}
```

#### POST /api/admin/business/{business_id}/approve
**Auth:** Admin only  
**Description:** Approve business  
**Response:**
```json
{
  "message": "Business approved"
}
```

#### POST /api/admin/business/{business_id}/reject
**Auth:** Admin only  
**Description:** Reject business  
**Response:**
```json
{
  "message": "Business rejected"
}
```

#### POST /api/admin/business/{business_id}/toggle-customer-approval
**Auth:** Admin only  
**Params:** `enabled=true|false`  
**Description:** Toggle Premium Business status  
**Response:**
```json
{
  "message": "Premium Business enabled. Can now approve customer accounts with join requests"
}
```

#### POST /api/admin/business/{business_id}/toggle-active-status
**Auth:** Admin only  
**Params:** `active=true|false`  
**Description:** Toggle business active status  
**Response:**
```json
{
  "message": "Business status set to inactive. Business and its events are now hidden from customer searches"
}
```

#### POST /api/admin/business/{business_id}/toggle-event-approval
**Auth:** Admin only  
**Params:** `enabled=true|false`  
**Description:** Toggle event approval requirement  
**Response:**
```json
{
  "message": "Event approval enabled for this business"
}
```

#### GET /api/admin/events/pending
**Auth:** Admin only  
**Description:** Get all pending events  
**Response:** Array of events sorted by `created_at DESC`

#### POST /api/admin/event/{event_id}/approve
**Auth:** Admin only  
**Description:** Approve event (activates it)  
**Response:**
```json
{
  "message": "Event approved and activated"
}
```

#### GET /api/admin/customer/{customer_id}/details
**Auth:** Admin only  
**Description:** Get customer details with memberships  
**Response:**
```json
{
  "customer": {/* customer object */},
  "businesses": [/* joined businesses sorted by joined_at DESC */],
  "events": [/* joined events sorted by joined_at DESC */]
}
```

#### GET /api/admin/business/{business_id}/details
**Auth:** Admin only  
**Description:** Get business details with events  
**Response:**
```json
{
  "business": {/* business object */},
  "events": [/* created events sorted by created_at DESC */],
  "subscriber_count": 42
}
```

---

### 7.3 Business Endpoints

#### POST /api/events/create
**Auth:** Business only  
**Description:** Create event  
**Request Body:**
```json
{
  "event_name": "Summer Sale",
  "event_description": "Description",
  "start_date": "2024-06-01",
  "end_date": "2024-08-31",
  "coupon_value": 10.0,
  "total_coupons": 1000,
  "prizes": [
    {"tier": 1, "name": "Grand Prize", "winners": 1}
  ]
}
```
**Response:**
```json
{
  "message": "Event created",
  "event_id": "EVT-XXXXXXXX",
  "status": "draft|active"
}
```

#### GET /api/events/my
**Auth:** Business only  
**Description:** Get business's events  
**Response:** Array sorted by `created_at DESC`

#### GET /api/businesses/join-requests
**Auth:** Business only  
**Description:** Get pending business join requests  
**Response:** Array sorted by `joined_at DESC`

#### POST /api/businesses/approve-join/{membership_id}
**Auth:** Business only  
**Description:** Approve business join request  
**Premium Business Behavior:**
- Approves membership
- If customer pending: Approves customer account
**Response:**
```json
{
  "message": "Join request approved. Premium Business: Customer account also approved",
  "customer_account_approved": true
}
```

#### GET /api/events/join-requests
**Auth:** Business only  
**Description:** Get pending event join requests  
**Response:** Array sorted by `joined_at DESC`

#### POST /api/events/approve-join/{membership_id}
**Auth:** Business only  
**Description:** Approve event join request  
**Response:**
```json
{
  "message": "Join request approved"
}
```

#### GET /api/businesses/subscribers
**Auth:** Business only  
**Description:** Get approved business members  
**Response:** Array sorted by `joined_at DESC`

#### GET /api/receipts/pending
**Auth:** Business only  
**Description:** Get pending receipts  
**Response:** Array sorted by `transaction_date DESC`

#### POST /api/receipts/{receipt_id}/approve
**Auth:** Business only  
**Description:** Approve receipt and generate coupons  
**Response:**
```json
{
  "message": "Receipt approved",
  "coupons_generated": 5
}
```

---

### 7.4 Customer Endpoints

#### GET /api/businesses/search
**Params:** `query` (optional)  
**Description:** Search businesses  
**Filters:** Only `approved + active` businesses  
**Response:** Array sorted by `created_at DESC`

#### GET /api/events/active
**Params:** `search` (optional)  
**Description:** Search active events  
**Filters:** Only events from `active` businesses  
**Response:** Array sorted by `created_at DESC`

#### POST /api/businesses/join
**Auth:** Customer only  
**Params:** `business_id`  
**Access:** Pending and approved customers  
**Description:** Join business  
**Response:**
```json
{
  "message": "Join request sent",
  "membership_id": "UUID",
  "status": "pending"
}
```

#### POST /api/events/join
**Auth:** Customer only  
**Params:** `event_id`  
**Access:** Approved customers only  
**Validation:** Customer account must be approved  
**Description:** Join event  
**Response:**
```json
{
  "message": "Join request sent",
  "membership_id": "UUID",
  "status": "pending"
}
```
**Error (if pending):**
```json
{
  "detail": "Your account must be approved by an admin before you can join events. Please wait for approval."
}
```

#### GET /api/businesses/my
**Auth:** Customer only  
**Description:** Get joined businesses  
**Response:** Array sorted by `joined_at DESC`

#### GET /api/events/joined
**Auth:** Customer only  
**Description:** Get joined events  
**Response:** Array sorted by `joined_at DESC`

#### POST /api/receipts/submit
**Auth:** Customer only  
**Request Body:**
```json
{
  "event_id": "EVT-XXXXXXXX",
  "transaction_amount": 50.00,
  "transaction_date": "2024-07-15",
  "business_name": "ABC Business",
  "person_helped": "Optional notes"
}
```
**Validation:**
- Customer must be approved event member
- Transaction date within event dates
**Response:**
```json
{
  "message": "Receipt submitted successfully",
  "receipt_id": "RCP-XXXXXXXX"
}
```

#### GET /api/receipts/my
**Auth:** Customer only  
**Description:** Get customer's receipts  
**Response:** Array sorted by `transaction_date DESC`

---

### 7.5 Draw Execution

#### POST /api/events/{event_id}/execute-draw
**Auth:** Business only  
**Prerequisites:**
- Event status = `completed`
- End date passed
- At least 1 coupon issued
**Description:** Execute random draw  
**Response:**
```json
{
  "message": "Draw executed successfully",
  "winners": [
    {
      "customer_id": "CUST-XXXXXXXX",
      "customer_name": "John Doe",
      "coupon_number": 42,
      "prize_tier": 1,
      "prize_name": "Grand Prize"
    }
  ],
  "total_coupons": 150,
  "draw_executed_at": "ISO8601 timestamp"
}
```

---

## 8. User Interface Requirements

### 8.1 Admin Console

**Layout:**
```
Header: "Admin Dashboard"
Stats Cards: [Customers Count] [Businesses Count] [Pending Events Count]
Tabs:
  - Approved Customers
  - Pending/Rejected Customers
  - Approved Businesses
  - Pending/Rejected Businesses
  - Pending Events
```

**Customer Card:**
- Name, Email, Phone, User ID
- Status Badge (Yellow=Pending, Red=Rejected, Green=Approved)
- Actions: View, Approve, Reject (conditional)

**Business Card:**
- Name, Owner, Email, Type, Business ID
- Status Badge
- Actions: View, Approve, Reject (conditional)

**Business Details Dialog:**
- Business information
- Events list (newest first)
- Subscriber count
- Toggle switches:
  - Event Approval Required
  - Premium Business
  - Inactive

**Customer Details Dialog:**
- Customer information
- Approved By field
- Joined businesses list
- Joined events list

**Color Scheme:**
- Primary: Teal/Blue
- Success: Green
- Warning: Yellow
- Danger: Red
- Background: Cream

### 8.2 Business Dashboard

**Layout:**
```
Header: "Business Dashboard"
Stats Cards: [Active Events] [Pending Events] [Subscribers] [Pending Requests]
Tabs:
  - Active Events
  - Pending Approval
  - Completed Events
  - Business Join Requests
  - Event Join Requests
  - Subscribers
```

**Event Card:**
- Event name, dates, status
- Coupon info, prize info
- Actions: Edit (pending), View, Execute Draw (completed)

**Join Request Card:**
- Customer name, email, join date
- Actions: View, Approve, Reject

**Receipt Card:**
- Transaction amount, date, receipt ID
- Customer name
- Coupon count preview
- Actions: Approve, Reject

### 8.3 Customer Dashboard

**Layout:**
```
Header: "Discover & Join"
Warning Banner: (if pending account)
Tabs:
  - Events
  - Businesses
```

**Business Card:**
- Business name, type, description
- Join status
- Join button (conditional)

**Event Card:**
- Event name, description, dates
- Business name
- Coupon value, total coupons
- Join/Submit Receipt button (conditional)

**Joined Businesses Page:**
- List of joined businesses
- Status indicators

**Joined Events Page:**
- List of joined events
- Submit Receipt button (for approved)
- Status indicators

**My Receipts Page:**
- Receipt cards with status
- Transaction details
- Coupon count

**Receipt Submission Dialog:**
- Transaction Amount (required)
- Transaction Date (required)
- Person Helped (optional)
- Coupon count preview
- Submit button

---

## 9. Workflows

### 9.1 Customer Onboarding (Standard)

```mermaid
Customer Registers
    ↓
approval_status = 'pending'
    ↓
Customer browses & joins businesses
    ↓
Admin approves customer
    ↓
approval_status = 'approved'
    ↓
Customer can join events
    ↓
Customer submits receipts
    ↓
Business approves receipts
    ↓
Coupons generated
    ↓
Customer enters draw pool
```

### 9.2 Customer Onboarding (Premium Business)

```mermaid
Customer Registers
    ↓
approval_status = 'pending'
    ↓
Customer joins Premium Business
    ↓
Premium Business approves join
    ↓
approval_status = 'approved'
approved_by = 'Business Name'
    ↓
Customer can immediately join events
    ↓
(Same as above from here)
```

### 9.3 Business Onboarding

```mermaid
Business Registers
    ↓
approval_status = 'pending'
    ↓
Business creates events
    ↓
Admin approves business
    ↓
approval_status = 'approved'
    ↓
Business visible to customers
    ↓
Business manages join requests
    ↓
Business approves receipts
    ↓
Business executes draws
```

### 9.4 Event Lifecycle (Approval Required)

```mermaid
Business creates event
    ↓
status = 'draft'
approval_status = 'pending'
    ↓
Admin approves event
    ↓
status = 'active'
approval_status = 'approved'
    ↓
Customers join event
    ↓
Event period active
    ↓
End date passes
    ↓
status = 'completed'
    ↓
Business executes draw
    ↓
Winners announced
```

### 9.5 Event Lifecycle (No Approval)

```mermaid
Business creates event
    ↓
status = 'active'
approval_status = 'approved'
    ↓
Immediately visible to customers
    ↓
(Same as above from here)
```

### 9.6 Receipt to Coupon Flow

```mermaid
Customer submits receipt
    ↓
Receipt: status = 'pending'
    ↓
Business reviews receipt
    ↓
Business approves
    ↓
System calculates coupons
floor(amount / coupon_value)
    ↓
Coupons created
    ↓
Customer enters draw pool
    ↓
Event completes
    ↓
Draw executed
    ↓
Winners selected
```

---

## 10. Non-Functional Requirements

### 10.1 Performance

- **API Response Time:** < 500ms for 95% of requests
- **Search Results:** Return within 1 second
- **Draw Execution:** Complete within 30 seconds for 10,000 coupons
- **Database Queries:** Indexed on frequently queried fields
- **Frontend Load Time:** < 3 seconds initial load

### 10.2 Security

- **Password Storage:** bcrypt with salt rounds ≥ 12
- **JWT Tokens:** Secure, HTTP-only, expire after session
- **Role-Based Access:** Strict endpoint validation
- **Input Validation:** All user inputs sanitized
- **SQL Injection:** N/A (MongoDB, but still validated)
- **XSS Protection:** React automatic escaping

### 10.3 Scalability

- **Horizontal Scaling:** Kubernetes deployment ready
- **Database:** MongoDB for flexible schema
- **Caching:** Consider Redis for session management
- **Load Balancing:** Kubernetes ingress controller

### 10.4 Reliability

- **Uptime Target:** 99.5%
- **Error Handling:** Graceful degradation
- **Logging:** Comprehensive audit logs
- **Backup:** Database backup strategy required
- **Recovery:** Disaster recovery plan

### 10.5 Usability

- **Responsive Design:** Mobile, tablet, desktop
- **Accessibility:** WCAG 2.1 AA compliance goal
- **Browser Support:** Chrome, Firefox, Safari, Edge
- **Error Messages:** User-friendly, actionable
- **Loading States:** Clear indicators

### 10.6 Maintainability

- **Code Quality:** ESLint, proper formatting
- **Documentation:** Inline comments, API docs
- **Testing:** Unit tests, integration tests
- **Version Control:** Git with feature branches
- **Deployment:** Automated CI/CD pipeline

### 10.7 Compliance

- **Data Privacy:** GDPR considerations
- **User Consent:** Terms of service, privacy policy
- **Data Retention:** Configurable retention policies
- **Audit Trail:** All admin actions logged

---

## 11. Future Enhancements

### 11.1 Planned Features

- **Email Notifications:** User action confirmations
- **SMS Notifications:** Draw winner alerts
- **Analytics Dashboard:** Business performance metrics
- **Receipt OCR:** Automatic receipt scanning
- **Multi-language Support:** Internationalization
- **Mobile Apps:** iOS and Android native apps
- **Payment Integration:** Stripe for premium features
- **Referral System:** Customer referral rewards
- **Advanced Reporting:** Export capabilities
- **Bulk Operations:** Batch approve/reject

### 11.2 Technical Debt

- **React Warnings:** useEffect dependency warnings
- **bcrypt Deprecation:** Resolve passlib compatibility
- **Code Refactoring:** Break down large components
- **Test Coverage:** Increase to 80%+
- **Error Logging:** Implement Sentry or similar

---

## 12. Appendix

### 12.1 Glossary

- **Coupon:** Entry ticket in event draw, generated from receipts
- **Draw:** Random selection of winners from coupon pool
- **Event:** Time-bound promotional campaign with prizes
- **Membership:** Relationship between customer and business/event
- **Premium Business:** Business with customer approval capability
- **Receipt:** Proof of purchase submitted for coupon generation

### 12.2 Acronyms

- **API:** Application Programming Interface
- **FRD:** Functional Requirements Document
- **JWT:** JSON Web Token
- **OCR:** Optical Character Recognition
- **UUID:** Universally Unique Identifier

### 12.3 References

- MongoDB Documentation: https://docs.mongodb.com
- FastAPI Documentation: https://fastapi.tiangolo.com
- React Documentation: https://react.dev

---

**Document End**

---

**Document Control:**
- **Created:** February 3, 2026
- **Last Updated:** February 3, 2026
- **Version:** 2.0
- **Status:** Active
- **Next Review:** March 1, 2026
