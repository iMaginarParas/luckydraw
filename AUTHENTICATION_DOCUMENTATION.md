# 🔐 Authentication System Documentation - Loyalty Draw Application

## Overview

This application uses **JWT (JSON Web Token) based authentication** with **role-based access control (RBAC)**. The system supports three user types: **Customer**, **Business**, and **Admin**.

---

## 🏗️ Architecture

### Stack Components:
- **Backend**: FastAPI (Python)
- **Frontend**: React
- **Database**: MongoDB
- **Token**: JWT (JSON Web Tokens)
- **Password Hashing**: Bcrypt via Passlib
- **Token Library**: python-jose

---

## 🔧 Backend Implementation

### 1. Core Dependencies

```python
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
```

### 2. Configuration (server.py)

```python
# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'loyalty-draw-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password Hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()  # For Bearer token authentication
```

### 3. Password Management

#### Hash Password (Registration)
```python
def get_password_hash(password):
    return pwd_context.hash(password)
```

**Usage Example:**
```python
hashed_password = get_password_hash("user_password123")
# Stores: $2b$12$... (bcrypt hash)
```

#### Verify Password (Login)
```python
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)
```

**Usage Example:**
```python
is_valid = verify_password("user_password123", stored_hash)
# Returns: True or False
```

### 4. JWT Token Management

#### Create Access Token
```python
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
```

**Token Payload Structure:**
```json
{
  "sub": "USER-XXXXXXXX",     // user_id/business_id/admin_id
  "role": "customer",          // customer/business/admin
  "exp": 1735689600            // expiration timestamp
}
```

**Example Token:**
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJDVVNULTEyMzQ1Njc4Iiwicm9sZSI6ImN1c3RvbWVyIiwiZXhwIjoxNzM1Njg5NjAwfQ.signature
```

#### Verify Token (Middleware)
```python
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        # Extract token from Authorization header
        token = credentials.credentials
        
        # Decode and verify token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        
        if user_id is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Fetch user from database based on role
        if role == 'customer':
            user = await db.customers.find_one({"user_id": user_id}, {"_id": 0, "password": 0})
        elif role == 'business':
            user = await db.businesses.find_one({"business_id": user_id}, {"_id": 0, "password": 0})
        elif role == 'admin':
            user = await db.admins.find_one({"admin_id": user_id}, {"_id": 0, "password": 0})
        else:
            raise HTTPException(status_code=401, detail="Invalid role")
        
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user  # Returns full user object (without password)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

**Usage in Protected Endpoints:**
```python
@api_router.get("/protected-endpoint")
async def protected_route(current_user: dict = Depends(get_current_user)):
    # current_user contains: {user_id, email, name, role, ...}
    return {"message": f"Hello {current_user['email']}"}
```

---

## 🔐 Authentication Endpoints

### 1. Customer Registration

**Endpoint:** `POST /api/auth/customer/register`

**Request Body:**
```json
{
  "email": "customer@example.com",
  "password": "secure_password",
  "full_name": "John Doe",
  "phone_number": "+1234567890",
  "address": "123 Main St"
}
```

**Process:**
1. Check if email already exists
2. Hash password with bcrypt
3. Create customer record with unique `user_id` (CUST-XXXXXXXX)
4. Create JWT token with `{sub: user_id, role: "customer"}`
5. Return token + user object

**Response:**
```json
{
  "token": "eyJhbGci...",
  "user": {
    "user_id": "CUST-12345678",
    "email": "customer@example.com",
    "full_name": "John Doe",
    "approval_status": "pending"
  }
}
```

### 2. Business Registration

**Endpoint:** `POST /api/auth/business/register`

**Request Body:**
```json
{
  "email": "business@example.com",
  "password": "secure_password",
  "owner_name": "Jane Smith",
  "business_name": "Smith's Store",
  "business_type": "Retail",
  "business_description": "Local retail store",
  "address": "456 Business Ave"
}
```

**Process:**
1. Check if email already exists
2. Hash password
3. Create business record with `business_id` (BIZ-XXXXXXXX)
4. **Auto-generate QR code** data (business_id)
5. Create JWT token
6. Return token + user object

**Response:**
```json
{
  "token": "eyJhbGci...",
  "user": {
    "business_id": "BIZ-87654321",
    "email": "business@example.com",
    "business_name": "Smith's Store",
    "approval_status": "pending",
    "qr_code_data": "BIZ-87654321"
  }
}
```

### 3. Login (All User Types)

**Endpoint:** `POST /api/auth/login`

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "password123",
  "role": "customer"  // or "business" or "admin"
}
```

**Process:**
1. Query database by email + role
2. Verify password using bcrypt
3. Create JWT token with user_id and role
4. Return token + user object

**Response:**
```json
{
  "token": "eyJhbGci...",
  "user": { /* user data */ },
  "role": "customer"
}
```

---

## 🎨 Frontend Implementation

### 1. Login Flow (Auth.js)

```javascript
const handleCustomerSubmit = async (e) => {
  e.preventDefault();
  
  try {
    // Send login request
    const response = await axios.post(`${API}/auth/login`, {
      email: customerForm.email,
      password: customerForm.password,
      role: 'customer'
    });
    
    // Store authentication data in localStorage
    localStorage.setItem('token', response.data.token);
    localStorage.setItem('user', JSON.stringify(response.data.user));
    localStorage.setItem('role', 'customer');
    
    // Update app state
    onAuthSuccess(response.data.user, 'customer');
    
    // Redirect to dashboard
    navigate('/customer/events');
    
    toast.success('Login successful!');
  } catch (error) {
    toast.error('Login failed');
  }
};
```

### 2. Token Storage

**LocalStorage Keys:**
```javascript
localStorage.setItem('token', 'eyJhbGci...')           // JWT token
localStorage.setItem('user', JSON.stringify({...}))     // User object
localStorage.setItem('role', 'customer')                // User role
```

**Why localStorage?**
- ✅ Persists across browser sessions
- ✅ Survives page refresh
- ✅ Simple to implement
- ⚠️ Vulnerable to XSS attacks (mitigated by CSP headers)

### 3. Protected Routes (App.js)

```javascript
const ProtectedRoute = ({ children, allowedRole }) => {
  // Show loading state
  if (loading) {
    return <LoadingSpinner />;
  }
  
  // Redirect to login if no user
  if (!user) {
    return <Navigate to="/login" />;
  }
  
  // Check role-based access
  if (allowedRole && role !== allowedRole) {
    return <Navigate to="/" />;
  }
  
  // Allow access
  return children;
};
```

**Usage:**
```javascript
<Route
  path="/customer/events"
  element={
    <ProtectedRoute allowedRole="customer">
      <CustomerEvents />
    </ProtectedRoute>
  }
/>
```

### 4. Session Persistence (App.js)

```javascript
useEffect(() => {
  // On app load, check localStorage for existing session
  const storedUser = localStorage.getItem('user');
  const storedRole = localStorage.getItem('role');
  
  if (storedUser && storedRole) {
    setUser(JSON.parse(storedUser));
    setRole(storedRole);
  }
  
  setLoading(false);
}, []);
```

**Result:** User stays logged in after page refresh!

### 5. Making Authenticated API Calls

```javascript
const fetchProtectedData = async () => {
  try {
    const token = localStorage.getItem('token');
    
    const response = await axios.get(`${API}/protected-endpoint`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    
    return response.data;
  } catch (error) {
    if (error.response?.status === 401) {
      // Token expired or invalid - redirect to login
      localStorage.clear();
      navigate('/login');
    }
    throw error;
  }
};
```

### 6. Logout Flow

```javascript
const handleLogout = () => {
  // Clear all authentication data
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  localStorage.removeItem('role');
  
  // Clear app state
  setUser(null);
  setRole(null);
  
  // Redirect to home
  navigate('/');
};
```

---

## 🛡️ Role-Based Access Control (RBAC)

### User Roles

| Role | ID Format | Access Level |
|------|-----------|-------------|
| **Customer** | CUST-XXXXXXXX | Browse/join businesses & events, submit receipts |
| **Business** | BIZ-XXXXXXXX | Manage events, approve receipts, execute draws |
| **Admin** | ADMIN-XXXXXXXX | Approve users, manage all entities, system settings |

### Backend Role Protection

```python
@api_router.post("/business/events")
async def create_event(current_user: dict = Depends(get_current_user)):
    # Check if user is a business
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can create events")
    
    # Business can proceed
    # ...
```

```python
@api_router.post("/admin/approve/customer/{user_id}")
async def approve_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    # Check if user is admin
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Admin can proceed
    # ...
```

### Frontend Role Protection

```javascript
// Only show to customers
{role === 'customer' && (
  <Button onClick={() => navigate('/customer/notifications')}>
    Notifications
  </Button>
)}

// Only show to businesses
{role === 'business' && (
  <Button onClick={() => navigate('/business/profile')}>
    QR Code
  </Button>
)}

// Only show to admins
{role === 'admin' && (
  <Button onClick={() => navigate('/admin/dashboard')}>
    Admin Panel
  </Button>
)}
```

---

## 🔒 Security Measures

### 1. Password Security
- ✅ **Bcrypt hashing** with automatic salt generation
- ✅ **Never stored in plain text**
- ✅ **One-way encryption** (cannot be reversed)
- ✅ **Cost factor of 12** (secure against brute force)

### 2. Token Security
- ✅ **7-day expiration** (ACCESS_TOKEN_EXPIRE_MINUTES = 10080)
- ✅ **HS256 algorithm** (HMAC with SHA-256)
- ✅ **Secret key** stored in environment variables
- ✅ **Signature verification** on every request
- ✅ **Bearer token scheme** (HTTP standard)

### 3. API Security
- ✅ **CORS middleware** (restricts allowed origins)
- ✅ **Password excluded** from API responses
- ✅ **MongoDB _id excluded** from responses
- ✅ **Role-based endpoint protection**
- ✅ **Token validation** via dependency injection

### 4. Database Security
- ✅ **Password field never returned** in queries: `{"_id": 0, "password": 0}`
- ✅ **Unique email constraints** (no duplicates)
- ✅ **Audit logging** for sensitive operations

---

## 📊 Authentication Flow Diagram

```
┌─────────────┐
│   Client    │
│  (Browser)  │
└──────┬──────┘
       │
       │ 1. POST /auth/login
       │    {email, password, role}
       ▼
┌─────────────┐
│   Backend   │
│  (FastAPI)  │
└──────┬──────┘
       │
       │ 2. Query DB by email + role
       ▼
┌─────────────┐
│   MongoDB   │
└──────┬──────┘
       │
       │ 3. Return user with hashed password
       ▼
┌─────────────┐
│   Backend   │
└──────┬──────┘
       │
       │ 4. Verify password with bcrypt
       │ 5. Create JWT token {sub, role, exp}
       │ 6. Return {token, user, role}
       ▼
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       │ 7. Store in localStorage:
       │    - token
       │    - user (JSON)
       │    - role
       │
       │ 8. Subsequent requests:
       │    Authorization: Bearer {token}
       ▼
┌─────────────┐
│   Backend   │
└──────┬──────┘
       │
       │ 9. Decode JWT token
       │ 10. Fetch user from DB
       │ 11. Return user object to endpoint
       ▼
    [Protected Endpoint]
```

---

## 🚨 Error Handling

### Backend Errors

```python
# Invalid credentials
HTTPException(status_code=401, detail="Invalid credentials")

# Invalid token
HTTPException(status_code=401, detail="Invalid token")

# User not found
HTTPException(status_code=401, detail="User not found")

# Wrong role
HTTPException(status_code=403, detail="Admin access required")

# Email already exists
HTTPException(status_code=400, detail="Email already registered")
```

### Frontend Handling

```javascript
try {
  const response = await axios.post('/auth/login', data);
} catch (error) {
  if (error.response?.status === 401) {
    toast.error('Invalid email or password');
  } else if (error.response?.status === 403) {
    toast.error('Access denied');
  } else {
    toast.error('Login failed. Please try again.');
  }
}
```

---

## 🔄 Token Refresh Strategy

**Current Implementation:** 
- Tokens expire after **7 days**
- No automatic refresh
- User must log in again after expiration

**Recommended Enhancement (Future):**
```python
# Add refresh token endpoint
@api_router.post("/auth/refresh")
async def refresh_token(refresh_token: str):
    # Verify refresh token
    # Issue new access token
    # Return new token
```

---

## 📝 Best Practices Implemented

✅ **Passwords are never logged or exposed**
✅ **Tokens are signed and verified**
✅ **HTTPS required in production** (handled by deployment)
✅ **Role-based access control** enforced
✅ **Sensitive data excluded** from API responses
✅ **Environment variables** for secrets
✅ **Password complexity** can be enforced (add validation)
✅ **Session persistence** via localStorage
✅ **Audit logging** for important actions

---

## 🔮 Future Enhancements

1. **Refresh Tokens**: Implement token refresh without re-login
2. **2FA (Two-Factor Authentication)**: Add OTP or authenticator app support
3. **Password Reset**: Email-based password reset flow
4. **Account Lockout**: After X failed login attempts
5. **Session Management**: View and revoke active sessions
6. **OAuth Integration**: Google/Facebook login
7. **Rate Limiting**: Prevent brute force attacks
8. **CSRF Protection**: For sensitive operations
9. **HttpOnly Cookies**: More secure than localStorage
10. **Password Strength Meter**: Frontend validation

---

## 🧪 Testing Authentication

### Register Customer
```bash
curl -X POST $API_URL/api/auth/customer/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123",
    "full_name": "Test User",
    "phone_number": "+1234567890",
    "address": "123 Test St"
  }'
```

### Login
```bash
curl -X POST $API_URL/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123",
    "role": "customer"
  }'
```

### Access Protected Endpoint
```bash
curl -X GET $API_URL/api/customers/my-businesses \
  -H "Authorization: Bearer eyJhbGci..."
```

---

## 📚 Key Takeaways

1. **JWT-based stateless authentication**
2. **Three user roles**: Customer, Business, Admin
3. **Bcrypt password hashing** for security
4. **7-day token expiration**
5. **Role-based access control** on all endpoints
6. **LocalStorage** for session persistence
7. **Bearer token** authorization scheme
8. **Protected routes** on frontend and backend
9. **No verification codes** (direct login)
10. **Comprehensive error handling**

---

**Last Updated:** January 2025
**Version:** 1.0
**Author:** Loyalty Draw Development Team
