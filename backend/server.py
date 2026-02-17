from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import random
import secrets
import hashlib
import shutil
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

UPLOAD_DIR = ROOT_DIR / 'uploads' / 'receipts'
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Initialize scheduler for background tasks
scheduler = AsyncIOScheduler()

SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'loyalty-draw-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Optional authentication - returns None if no token provided"""
    try:
        if not credentials:
            return None
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        if user_id is None or role is None:
            return None
        
        # Fetch user based on role
        if role == 'customer':
            user = await db.customers.find_one({"user_id": user_id}, {"_id": 0, "password": 0})
        elif role == 'business':
            user = await db.businesses.find_one({"business_id": user_id}, {"_id": 0, "password": 0})
        elif role == 'admin':
            user = await db.admins.find_one({"admin_id": user_id}, {"_id": 0, "password": 0})
        else:
            return None
        
        return user
    except Exception:
        return None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        if user_id is None or role is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Fetch user based on role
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
        
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Email Configuration
SMTP_SERVER = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_EMAIL = os.environ.get('SMTP_EMAIL', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')

async def send_verification_email(to_email: str, code: str):
    """Send verification code email"""
    try:
        # For development, just log the code
        if not SMTP_EMAIL or not SMTP_PASSWORD:
            print(f"[VERIFICATION CODE] Email: {to_email}, Code: {code}")
            return True
        
        message = MIMEMultipart()
        message['From'] = SMTP_EMAIL
        message['To'] = to_email
        message['Subject'] = "Your Loyalty Draw Verification Code"
        
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
            <h2 style="color: #0F766E;">Loyalty Draw Login Verification</h2>
            <p>Your verification code is:</p>
            <h1 style="color: #0F766E; font-size: 36px; letter-spacing: 5px;">{code}</h1>
            <p>This code will expire in 5 minutes.</p>
            <p>If you didn't request this code, please ignore this email.</p>
            <br>
            <p style="color: #6B7280; font-size: 12px;">- Loyalty Draw Team</p>
        </body>
        </html>
        """
        
        message.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.send_message(message)
        
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        # For development, still return True and log the code
        print(f"[VERIFICATION CODE] Email: {to_email}, Code: {code}")
        return True

async def generate_verification_code() -> str:
    """Generate a 6-digit verification code"""
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

async def get_code_expiry_minutes() -> int:
    """Get verification code expiry time from settings"""
    settings = await db.system_settings.find_one({"setting_id": "SYSTEM_SETTINGS"})
    if settings:
        return settings.get('verification_code_expiry_minutes', 5)
    return 5  # Default 5 minutes

# ============ MODELS ============

class CustomerRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone_number: str
    address: Optional[str] = None


# Verification Code Model
class VerificationCode(BaseModel):
    code_id: str = Field(default_factory=lambda: f"VC-{uuid.uuid4().hex[:8].upper()}")
    email: str
    code: str
    role: str  # customer, business, or admin
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    expires_at: str
    used: bool = False

class SystemSettings(BaseModel):
    setting_id: str = Field(default_factory=lambda: "SYSTEM_SETTINGS")
    verification_code_expiry_minutes: int = 5  # Default 5 minutes
    theme_primary_color: str = "#0F766E"  # Default teal
    theme_secondary_color: str = "#D97706"  # Default amber
    theme_accent_color: str = "#0F766E"  # Default teal
    show_delete_buttons: bool = False  # Default: hide delete buttons
    show_receipt_image_upload: bool = True  # Default: show receipt image upload

class PageContent(BaseModel):
    model_config = ConfigDict(extra="ignore")
    page_name: str  # about_us, contact_us, faq, careers
    content: str
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_by: Optional[str] = None

class VerifyCodeRequest(BaseModel):
    email: str
    code: str
    role: str


class Customer(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str = Field(default_factory=lambda: f"CUST-{uuid.uuid4().hex[:8].upper()}")
    email: EmailStr
    full_name: str
    phone_number: str
    address: Optional[str] = None
    approval_status: str = "pending"
    approved_by: Optional[str] = None
    approved_by_type: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class BusinessRegister(BaseModel):
    email: EmailStr
    password: str
    owner_name: str
    business_name: str
    business_type: str
    business_description: Optional[str] = None
    address: Optional[str] = None
    phone_number: Optional[str] = None

class Business(BaseModel):
    model_config = ConfigDict(extra="ignore")
    business_id: str = Field(default_factory=lambda: f"BIZ-{uuid.uuid4().hex[:8].upper()}")
    email: EmailStr
    owner_name: str
    business_name: str
    business_type: str
    business_description: Optional[str] = None
    address: Optional[str] = None
    phone_number: Optional[str] = None
    business_address: Optional[str] = None
    support_email: Optional[str] = None
    facebook_url: Optional[str] = None
    instagram_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    youtube_url: Optional[str] = None
    approval_status: str = "pending"
    approved_by: Optional[str] = None
    event_approval_required: bool = True
    customer_approval_required: bool = False
    is_active: bool = True
    qr_code_data: Optional[str] = None  # Stores business_id for QR code
    allow_receipt_deletion: bool = False  # Admin can toggle this per business
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    customer_name: str
    customer_email: str
    business_id: str
    business_name: str
    status: str = "pending"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    responded_at: Optional[str] = None

class BusinessMembership(BaseModel):
    model_config = ConfigDict(extra="ignore")
    membership_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    customer_name: str
    customer_email: str
    business_id: str
    business_name: str
    status: str = "pending"
    requested_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    approved_at: Optional[str] = None
    approved_by: Optional[str] = None

class EventMembership(BaseModel):
    model_config = ConfigDict(extra="ignore")
    membership_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    customer_name: str
    customer_email: str
    event_id: str
    event_name: str
    business_id: str
    business_name: str
    status: str = "pending"
    requested_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    approved_at: Optional[str] = None
    approved_by: Optional[str] = None

class Notification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    notification_id: str = Field(default_factory=lambda: f"NOTIF-{uuid.uuid4().hex[:8].upper()}")
    customer_id: Optional[str] = None  # None means all customers
    event_id: str
    event_name: str
    business_name: str
    business_id: str
    event_status: str
    start_date: str
    end_date: str
    message: str
    is_read: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    role: str

class PrizeConfig(BaseModel):
    prize_name: str
    prize_amount: float
    prize_description: str

class EventCreate(BaseModel):
    event_name: str
    event_description: str
    coupon_value: float
    start_date: str
    end_date: str
    event_url: Optional[str] = None
    prizes: List[PrizeConfig]
    auto_draw: bool = False

class Event(BaseModel):
    model_config = ConfigDict(extra="ignore")
    event_id: str = Field(default_factory=lambda: f"EVT-{uuid.uuid4().hex[:8].upper()}")
    business_id: str
    business_name: str
    event_name: str
    event_description: str
    coupon_value: float
    start_date: str
    end_date: str
    event_url: Optional[str] = None
    prizes: List[dict]
    auto_draw: bool = False
    status: str = "draft"
    approval_status: str = "pending"  # pending, approved, rejected
    approved_by: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    draw_executed_at: Optional[str] = None

class ReceiptSubmit(BaseModel):
    event_id: str
    transaction_amount: float
    transaction_date: str
    business_name: str
    receipt_number: str
    person_helped: Optional[str] = None
    manual_entry: bool = True
    receipt_image_url: Optional[str] = None

class Receipt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    receipt_id: str = Field(default_factory=lambda: f"RCP-{uuid.uuid4().hex[:8].upper()}")
    user_id: str
    customer_name: str
    event_id: str
    business_id: str
    transaction_amount: float
    transaction_date: str
    business_name: str
    receipt_number: str
    person_helped: Optional[str] = None
    receipt_image_url: Optional[str] = None
    status: str = "pending"
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    submitted_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class Coupon(BaseModel):
    model_config = ConfigDict(extra="ignore")
    coupon_id: str
    user_id: str
    business_id: str
    event_id: str
    receipt_id: str
    status: str = "approved"
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class AuditLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    log_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    user_id: Optional[str] = None
    event_id: Optional[str] = None
    receipt_id: Optional[str] = None
    details: dict
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# ============ HELPER FUNCTIONS ============

async def log_audit(event_type: str, details: dict, user_id: str = None, event_id: str = None, receipt_id: str = None):
    log = AuditLog(
        event_type=event_type,
        user_id=user_id,
        event_id=event_id,
        receipt_id=receipt_id,
        details=details
    )
    await db.audit_logs.insert_one(log.model_dump())

def generate_coupon_id(event_id: str) -> str:
    """Generate unique coupon ID: EVT_PREFIX-RANDOM8"""
    random_part = secrets.token_hex(4).upper()
    return f"{event_id[:7]}-{random_part}"

# ============ AUTH ENDPOINTS ============

@api_router.post("/auth/customer/register")
async def register_customer(customer_data: CustomerRegister):
    # Check if email already exists
    existing_email = await db.customers.find_one({"email": customer_data.email}, {"_id": 0})
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already exists in system")
    
    # Check if phone number already exists
    if customer_data.phone_number:
        existing_phone = await db.customers.find_one({"phone_number": customer_data.phone_number}, {"_id": 0})
        if existing_phone:
            raise HTTPException(status_code=400, detail="Phone number already exists in system")
    
    hashed_password = get_password_hash(customer_data.password)
    customer = Customer(**customer_data.model_dump(exclude={"password"}))
    customer_dict = customer.model_dump()
    customer_dict['password'] = hashed_password
    
    await db.customers.insert_one(customer_dict)
    await log_audit("customer_registered", {"user_id": customer.user_id, "email": customer.email})
    
    token = create_access_token(data={"sub": customer.user_id, "role": "customer"})
    return {"token": token, "user": customer}

@api_router.post("/auth/business/register")
async def register_business(business_data: BusinessRegister):
    # Check if email already exists
    existing_email = await db.businesses.find_one({"email": business_data.email}, {"_id": 0})
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already exists in system")
    
    hashed_password = get_password_hash(business_data.password)
    business = Business(**business_data.model_dump(exclude={"password"}))
    
    # Auto-generate QR code data (business_id)
    business.qr_code_data = business.business_id
    
    business_dict = business.model_dump()
    business_dict['password'] = hashed_password
    
    await db.businesses.insert_one(business_dict)
    await log_audit("business_registered", {"business_id": business.business_id, "business_name": business.business_name})
    
    token = create_access_token(data={"sub": business.business_id, "role": "business"})
    return {"token": token, "user": business}

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    if credentials.role == 'customer':
        user = await db.customers.find_one({"email": credentials.email}, {"_id": 0})
        id_field = "user_id"
    elif credentials.role == 'business':
        user = await db.businesses.find_one({"email": credentials.email}, {"_id": 0})
        id_field = "business_id"
    elif credentials.role == 'admin':
        user = await db.admins.find_one({"email": credentials.email}, {"_id": 0})
        id_field = "admin_id"
    else:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    if not user or not verify_password(credentials.password, user['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # TEMPORARY: Skip verification code and return token directly
    token = create_access_token(data={"sub": user[id_field], "role": credentials.role})
    
    if credentials.role == 'customer':
        user_obj = Customer(**user)
    elif credentials.role == 'business':
        user_obj = Business(**user)
    else:
        user_obj = {"admin_id": user['admin_id'], "email": user['email'], "name": user.get('name', 'Admin')}
    
    return {"token": token, "user": user_obj, "role": credentials.role}

    # # EMAIL VERIFICATION FLOW (COMMENTED OUT FOR NOW)
    # # Generate and send verification code
    # code = await generate_verification_code()
    # expiry_minutes = await get_code_expiry_minutes()
    # expires_at = (datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)).isoformat()
    # 
    # verification_code = VerificationCode(
    #     email=credentials.email,
    #     code=code,
    #     role=credentials.role,
    #     expires_at=expires_at
    # )
    # 
    # # Delete any existing unused codes for this email/role
    # await db.verification_codes.delete_many({
    #     "email": credentials.email,
    #     "role": credentials.role,
    #     "used": False
    # })
    # 
    # # Store new verification code
    # await db.verification_codes.insert_one(verification_code.model_dump())
    # 
    # # Send email
    # await send_verification_email(credentials.email, code)
    # 
    # return {
    #     "message": "Verification code sent to your email",
    #     "email": credentials.email,
    #     "role": credentials.role,
    #     "expires_in_minutes": expiry_minutes
    # }

@api_router.post("/auth/verify-code")
async def verify_code(request: VerifyCodeRequest):
    # Find the verification code
    code_record = await db.verification_codes.find_one({
        "email": request.email,
        "code": request.code,
        "role": request.role,
        "used": False
    }, {"_id": 0})
    
    if not code_record:
        raise HTTPException(status_code=401, detail="Invalid or expired verification code")
    
    # Check if code is expired
    expires_at = datetime.fromisoformat(code_record['expires_at'])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=401, detail="Verification code has expired")
    
    # Mark code as used
    await db.verification_codes.update_one(
        {"code_id": code_record['code_id']},
        {"$set": {"used": True}}
    )
    
    # Get user and generate token
    if request.role == 'customer':
        user = await db.customers.find_one({"email": request.email}, {"_id": 0})
        id_field = "user_id"
        user_obj = Customer(**user)
    elif request.role == 'business':
        user = await db.businesses.find_one({"email": request.email}, {"_id": 0})
        id_field = "business_id"
        user_obj = Business(**user)
    else:  # admin
        user = await db.admins.find_one({"email": request.email}, {"_id": 0})
        id_field = "admin_id"
        user_obj = {"admin_id": user['admin_id'], "email": user['email'], "name": user.get('name', 'Admin')}
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    token = create_access_token(data={"sub": user[id_field], "role": request.role})
    
    return {"token": token, "user": user_obj, "role": request.role}

# ============ ADMIN ENDPOINTS ============

@api_router.get("/admin/users")
async def get_all_users(current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    customers = await db.customers.find({}, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(1000)
    businesses = await db.businesses.find({}, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(1000)
    
    return {
        "customers": customers,
        "businesses": businesses
    }

@api_router.post("/admin/approve/customer/{user_id}")
async def admin_approve_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.customers.update_one(
        {"user_id": user_id},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id'],
            "approved_by_type": "admin"
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    await log_audit("customer_approved_by_admin", {"user_id": user_id}, user_id=current_user['admin_id'])
    return {"message": "Customer approved"}

@api_router.post("/admin/approve/business/{business_id}")
async def admin_approve_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id']
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    await log_audit("business_approved_by_admin", {"business_id": business_id}, user_id=current_user['admin_id'])
    return {"message": "Business approved"}



# Admin - System Settings
@api_router.get("/admin/settings")
async def get_system_settings(current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    settings = await db.system_settings.find_one({"setting_id": "SYSTEM_SETTINGS"}, {"_id": 0})
    if not settings:
        # Create default settings
        default_settings = SystemSettings()
        await db.system_settings.insert_one(default_settings.model_dump())
        result = {
            **default_settings.model_dump(),
            "show_about_us": True,
            "show_careers": True,
            "show_faq": True,
            "show_contact_us": True
        }
        return result
    
    # Ensure page visibility settings exist
    result = dict(settings)
    result["show_about_us"] = settings.get("show_about_us", True)
    result["show_careers"] = settings.get("show_careers", True)
    result["show_faq"] = settings.get("show_faq", True)
    result["show_contact_us"] = settings.get("show_contact_us", True)
    
    return result

# Public endpoint for getting customer-facing settings
@api_router.get("/public/settings")
async def get_public_settings():
    settings = await db.system_settings.find_one({"setting_id": "SYSTEM_SETTINGS"}, {"_id": 0})
    if not settings:
        # Create default settings
        default_settings = SystemSettings()
        await db.system_settings.insert_one(default_settings.model_dump())
        return {
            "show_receipt_image_upload": default_settings.show_receipt_image_upload,
            "show_about_us": True,
            "show_careers": True,
            "show_faq": True,
            "show_contact_us": True
        }
    
    return {
        "show_receipt_image_upload": settings.get("show_receipt_image_upload", True),
        "show_about_us": settings.get("show_about_us", True),
        "show_careers": settings.get("show_careers", True),
        "show_faq": settings.get("show_faq", True),
        "show_contact_us": settings.get("show_contact_us", True)
    }

@api_router.post("/admin/settings/page-visibility")
async def update_page_visibility(
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update visibility of a specific page"""
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only admins can update page visibility")
    
    page = request.get("page")
    visible = request.get("visible")
    
    # Validate page name
    valid_pages = ['show_about_us', 'show_careers', 'show_faq', 'show_contact_us']
    if page not in valid_pages:
        raise HTTPException(status_code=400, detail="Invalid page name")
    
    # Update in database
    await db.system_settings.update_one(
        {"setting_id": "SYSTEM_SETTINGS"},
        {"$set": {page: visible}},
        upsert=True
    )
    
    await log_audit("page_visibility_updated", {"page": page, "visible": visible}, user_id=current_user['admin_id'])
    
    return {"message": f"Page visibility updated successfully", "page": page, "visible": visible}

@api_router.put("/admin/settings/verification-expiry")
async def update_verification_expiry(minutes: int, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if minutes < 1 or minutes > 60:
        raise HTTPException(status_code=400, detail="Expiry time must be between 1 and 60 minutes")
    
    # Update or create settings
    result = await db.system_settings.update_one(
        {"setting_id": "SYSTEM_SETTINGS"},
        {"$set": {"verification_code_expiry_minutes": minutes}},
        upsert=True
    )
    
    await log_audit("verification_expiry_updated", {"minutes": minutes}, user_id=current_user['admin_id'])
    
    return {
        "message": "Verification code expiry updated successfully",
        "verification_code_expiry_minutes": minutes
    }

@api_router.put("/admin/settings/theme")
async def update_theme_settings(
    primary_color: str,
    secondary_color: str, 
    accent_color: str,
    current_user: dict = Depends(get_current_user)
):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Validate hex color format
    import re
    color_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')
    if not all([color_pattern.match(c) for c in [primary_color, secondary_color, accent_color]]):
        raise HTTPException(status_code=400, detail="Invalid color format. Use hex format like #0F766E")
    
    # Update or create settings
    result = await db.system_settings.update_one(
        {"setting_id": "SYSTEM_SETTINGS"},
        {"$set": {
            "theme_primary_color": primary_color,
            "theme_secondary_color": secondary_color,
            "theme_accent_color": accent_color
        }},
        upsert=True
    )
    
    await log_audit("theme_updated", {
        "primary_color": primary_color,
        "secondary_color": secondary_color,
        "accent_color": accent_color
    }, user_id=current_user['admin_id'])
    
    return {
        "message": "Theme updated successfully",
        "theme_primary_color": primary_color,
        "theme_secondary_color": secondary_color,
        "theme_accent_color": accent_color
    }

@api_router.put("/admin/settings/delete-buttons")
async def update_delete_buttons_setting(
    enabled: bool,
    current_user: dict = Depends(get_current_user)
):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update or create settings
    result = await db.system_settings.update_one(
        {"setting_id": "SYSTEM_SETTINGS"},
        {"$set": {"show_delete_buttons": enabled}},
        upsert=True
    )
    
    await log_audit("delete_buttons_setting_updated", {"enabled": enabled}, user_id=current_user['admin_id'])
    
    return {
        "message": "Delete buttons setting updated",
        "show_delete_buttons": enabled
    }

@api_router.put("/admin/settings/receipt-image-upload")
async def update_receipt_image_upload_setting(
    enabled: bool,
    current_user: dict = Depends(get_current_user)
):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update or create settings
    result = await db.system_settings.update_one(
        {"setting_id": "SYSTEM_SETTINGS"},
        {"$set": {"show_receipt_image_upload": enabled}},
        upsert=True
    )
    
    await log_audit("receipt_image_upload_setting_updated", {"enabled": enabled}, user_id=current_user['admin_id'])
    
    return {
        "message": "Receipt image upload setting updated",
        "show_receipt_image_upload": enabled
    }

# Admin - Page Content Management
@api_router.get("/pages/{page_name}")
async def get_page_content(page_name: str):
    """Public endpoint to get page content"""
    valid_pages = ["about_us", "contact_us", "faq", "careers"]
    if page_name not in valid_pages:
        raise HTTPException(status_code=404, detail="Page not found")
    
    page = await db.page_content.find_one({"page_name": page_name}, {"_id": 0})
    
    # If page doesn't exist, return default content
    if not page:
        default_content = get_default_page_content(page_name)
        return {
            "page_name": page_name,
            "content": default_content,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "updated_by": None
        }
    
    return page

@api_router.put("/admin/pages/{page_name}")
async def update_page_content(
    page_name: str,
    content: str,
    current_user: dict = Depends(get_current_user)
):
    """Admin endpoint to update page content"""
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    valid_pages = ["about_us", "contact_us", "faq", "careers"]
    if page_name not in valid_pages:
        raise HTTPException(status_code=404, detail="Invalid page name")
    
    # Update or create page content
    result = await db.page_content.update_one(
        {"page_name": page_name},
        {"$set": {
            "page_name": page_name,
            "content": content,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "updated_by": current_user['admin_id']
        }},
        upsert=True
    )
    
    await log_audit("page_content_updated", {
        "page_name": page_name,
        "content_length": len(content)
    }, user_id=current_user['admin_id'])
    
    return {
        "message": f"{page_name.replace('_', ' ').title()} page updated successfully",
        "page_name": page_name
    }

@api_router.post("/admin/pages/init-defaults")
async def initialize_default_pages(current_user: dict = Depends(get_current_user)):
    """Initialize all pages with default content (admin only)"""
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    pages = ["about_us", "contact_us", "faq", "careers"]
    initialized = []
    
    for page_name in pages:
        # Check if page already exists
        existing = await db.page_content.find_one({"page_name": page_name})
        if not existing:
            default_content = get_default_page_content(page_name)
            page = PageContent(
                page_name=page_name,
                content=default_content,
                updated_by=current_user['admin_id']
            )
            await db.page_content.insert_one(page.model_dump())
            initialized.append(page_name)
    
    if initialized:
        return {"message": f"Initialized {len(initialized)} pages", "pages": initialized}
    else:
        return {"message": "All pages already exist"}

def get_default_page_content(page_name: str) -> str:
    """Return default content for each page"""
    defaults = {
        "about_us": """# About DogtyDraw

Welcome to DogtyDraw - Your trusted platform for customer loyalty and rewards!

## Our Mission
We connect businesses with their customers through innovative loyalty programs and exciting prize draws. Our platform makes it easy for businesses to reward their loyal customers while helping customers discover great deals and win amazing prizes.

## What We Do
- **For Businesses**: Create engaging loyalty programs, manage customer relationships, and run exciting prize draws
- **For Customers**: Join your favorite businesses, earn rewards, and participate in exclusive prize draws

## Why Choose Us?
✓ Easy to use platform
✓ Secure and transparent prize draws
✓ Real-time notifications
✓ Mobile-friendly experience

Join thousands of businesses and customers who trust DogtyDraw for their loyalty program needs!""",
        
        "contact_us": """# Contact Us

We'd love to hear from you! Get in touch with our team.

## Get In Touch

**Email**: support@dogtydraw.com  
**Phone**: +1 (555) 123-4567  
**Address**: 123 Business Street, Suite 100, City, State 12345

## Business Hours
Monday - Friday: 9:00 AM - 6:00 PM  
Saturday: 10:00 AM - 4:00 PM  
Sunday: Closed

## Support
For technical support or questions about your account, please email our support team at support@dogtydraw.com. We typically respond within 24 hours.

## Business Inquiries
Interested in partnering with us? Contact our business development team at partnerships@dogtydraw.com""",
        
        "faq": """# Frequently Asked Questions

## General Questions

**Q: What is DogtyDraw?**  
A: DogtyDraw is a platform that connects businesses with customers through loyalty programs and prize draws.

**Q: Is DogtyDraw free to use?**  
A: Yes! Customers can join for free. Businesses have various subscription plans available.

**Q: How do I sign up?**  
A: Click the "Get Started" button on our homepage and follow the registration process.

## For Customers

**Q: How do I join a business?**  
A: Search for your favorite business in the app and click "Join" to become a member.

**Q: How do I enter prize draws?**  
A: Once you're a member of a business and joined their event, submit your receipts to earn entries into their prize draws.

**Q: When are prize draws conducted?**  
A: Prize draws are conducted on the end date specified for each event.

## For Businesses

**Q: How do I create an event?**  
A: Log in to your business dashboard and click "Create Event" to set up a new loyalty event.

**Q: How do I approve customer receipts?**  
A: Navigate to the Receipt Approval section in your dashboard to review and approve customer submissions.

**Q: Can I customize my loyalty program?**  
A: Yes! You can set coupon values, prizes, event duration, and more.

## Need More Help?
Contact our support team at support@dogtydraw.com""",
        
        "careers": """# Careers at DogtyDraw

Join our team and help shape the future of customer loyalty!

## Why Work With Us?
- 🚀 Innovative and fast-growing company
- 💡 Work with cutting-edge technology
- 🌟 Collaborative and supportive team culture
- 📈 Growth opportunities and career development
- 🏠 Flexible work arrangements

## Current Openings

### Software Engineer (Full Stack)
**Location**: Remote / Hybrid  
**Type**: Full-time

We're looking for talented full-stack developers to join our engineering team. Experience with React, Node.js, and MongoDB preferred.

### Product Manager
**Location**: Remote / Hybrid  
**Type**: Full-time

Help drive our product strategy and roadmap. Experience in B2B SaaS and customer loyalty programs is a plus.

### Customer Success Manager
**Location**: Remote  
**Type**: Full-time

Be the voice of our customers. Help businesses succeed with our platform and drive customer satisfaction.

### Marketing Specialist
**Location**: Remote / Hybrid  
**Type**: Full-time

Create compelling content and campaigns to grow our user base. Experience in digital marketing and B2B marketing preferred.

## How to Apply
Send your resume and cover letter to careers@dogtydraw.com with the position title in the subject line.

We're an equal opportunity employer and value diversity at our company."""
    }
    
    return defaults.get(page_name, "Content coming soon...")

@api_router.post("/admin/reject/customer/{user_id}")
async def admin_reject_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.customers.update_one(
        {"user_id": user_id},
        {"$set": {"approval_status": "rejected"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    return {"message": "Customer rejected"}

@api_router.delete("/admin/delete/customer/{user_id}")
async def admin_delete_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete customer and all related data
    await db.customers.delete_one({"user_id": user_id})
    await db.business_memberships.delete_many({"customer_id": user_id})
    await db.event_memberships.delete_many({"customer_id": user_id})
    await db.receipts.delete_many({"customer_id": user_id})
    await db.coupons.delete_many({"customer_id": user_id})
    await db.notifications.delete_many({"customer_id": user_id})
    
    await log_audit("customer_deleted", {"user_id": user_id}, user_id=current_user['admin_id'])
    
    return {"message": "Customer and all related data deleted successfully"}

@api_router.post("/admin/reject/business/{business_id}")
async def admin_reject_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"approval_status": "rejected"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    return {"message": "Business rejected"}

@api_router.delete("/admin/delete/business/{business_id}")
async def admin_delete_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete business and all related data
    await db.businesses.delete_one({"business_id": business_id})
    await db.business_memberships.delete_many({"business_id": business_id})
    await db.events.delete_many({"business_id": business_id})
    await db.receipts.delete_many({"business_id": business_id})
    # Note: Don't delete customers, just their membership
    
    await log_audit("business_deleted", {"business_id": business_id}, user_id=current_user['admin_id'])
    
    return {"message": "Business and all related data deleted successfully"}

# Admin Update User Information
@api_router.put("/admin/customer/{user_id}")
async def admin_update_customer(user_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Only allow updating specific fields
    allowed_fields = ["full_name", "email", "phone_number", "address"]
    filtered_data = {k: v for k, v in update_data.items() if k in allowed_fields}
    
    if not filtered_data:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Check if email is being changed and if it already exists
    if "email" in filtered_data:
        existing = await db.customers.find_one({
            "email": filtered_data["email"],
            "user_id": {"$ne": user_id}
        }, {"_id": 0})
        if existing:
            raise HTTPException(status_code=400, detail="Email already exists in system")
    
    # Check if phone is being changed and if it already exists
    if "phone_number" in filtered_data and filtered_data["phone_number"]:
        existing = await db.customers.find_one({
            "phone_number": filtered_data["phone_number"],
            "user_id": {"$ne": user_id}
        }, {"_id": 0})
        if existing:
            raise HTTPException(status_code=400, detail="Phone number already exists in system")
    
    filtered_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.customers.update_one(
        {"user_id": user_id},
        {"$set": filtered_data}
    )
    
    if result.modified_count == 0:
        # Check if customer exists
        customer = await db.customers.find_one({"user_id": user_id}, {"_id": 0})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        # If exists but not modified, data was same
        return {"message": "Customer information unchanged"}
    
    await log_audit("customer_updated_by_admin", {"user_id": user_id, "fields": list(filtered_data.keys())}, user_id=current_user['admin_id'])
    return {"message": "Customer updated successfully"}

@api_router.put("/admin/business/{business_id}")
async def admin_update_business(business_id: str, update_data: dict, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Only allow updating specific fields
    allowed_fields = ["owner_name", "business_name", "business_type", "business_description", "email", "phone_number", "address"]
    filtered_data = {k: v for k, v in update_data.items() if k in allowed_fields}
    
    if not filtered_data:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Check if email is being changed and if it already exists
    if "email" in filtered_data:
        existing = await db.businesses.find_one({
            "email": filtered_data["email"],
            "business_id": {"$ne": business_id}
        }, {"_id": 0})
        if existing:
            raise HTTPException(status_code=400, detail="Email already exists in system")
    
    # Check if phone is being changed and if it already exists
    if "phone_number" in filtered_data and filtered_data["phone_number"]:
        existing = await db.businesses.find_one({
            "phone_number": filtered_data["phone_number"],
            "business_id": {"$ne": business_id}
        }, {"_id": 0})
        if existing:
            raise HTTPException(status_code=400, detail="Phone number already exists in system")
    
    filtered_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": filtered_data}
    )
    
    if result.modified_count == 0:
        # Check if business exists
        business = await db.businesses.find_one({"business_id": business_id}, {"_id": 0})
        if not business:
            raise HTTPException(status_code=404, detail="Business not found")
        return {"message": "Business information unchanged"}
    
    await log_audit("business_updated_by_admin", {"business_id": business_id, "fields": list(filtered_data.keys())}, user_id=current_user['admin_id'])
    return {"message": "Business updated successfully"}


@api_router.post("/admin/business/{business_id}/toggle-event-approval")
async def toggle_business_event_approval(business_id: str, enabled: bool, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update business setting
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"event_approval_required": enabled}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    # If turning OFF approval, auto-approve all pending events for this business
    if not enabled:
        # Get all pending events before updating them
        pending_events = await db.events.find(
            {"business_id": business_id, "approval_status": "pending"},
            {"_id": 0}
        ).to_list(None)
        
        # Auto-approve all pending events
        result = await db.events.update_many(
            {"business_id": business_id, "approval_status": "pending"},
            {"$set": {
                "approval_status": "approved",
                "approved_by": "system",
                "status": "active"
            }}
        )
        
        # Send notifications for all auto-approved events
        notifications_sent = 0
        for event in pending_events:
            # Get all approved members of this business
            business_memberships = await db.business_memberships.find(
                {"business_id": event['business_id'], "status": "approved"},
                {"_id": 0, "customer_id": 1}
            ).to_list(None)
            
            # Create a notification for each customer
            for membership in business_memberships:
                notification = {
                    "notification_id": f"NOTIF-{uuid.uuid4().hex[:8].upper()}",
                    "customer_id": membership['customer_id'],
                    "event_id": event['event_id'],
                    "event_name": event['event_name'],
                    "business_name": event['business_name'],
                    "business_id": event['business_id'],
                    "event_status": "active",
                    "start_date": event['start_date'],
                    "end_date": event['end_date'],
                    "message": f"New event '{event['event_name']}' is now active at {event['business_name']}!",
                    "is_read": False,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.notifications.insert_one(notification)
                notifications_sent += 1
        
        return {"message": f"Event approval disabled for this business. {result.modified_count} pending events auto-approved and activated. {notifications_sent} notifications sent"}
    
    return {"message": "Event approval enabled for this business"}

@api_router.post("/admin/business/{business_id}/toggle-customer-approval")
async def toggle_business_customer_approval(business_id: str, enabled: bool, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update business setting
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"customer_approval_required": enabled}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    # If turning OFF, auto-approve all pending customer memberships for this business
    if not enabled:
        result = await db.business_memberships.update_many(
            {"business_id": business_id, "status": "pending"},
            {"$set": {
                "status": "approved",
                "approved_by": "system",
                "approved_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        return {"message": f"Premium status disabled. {result.modified_count} pending business memberships auto-approved"}
    
    return {"message": "Premium Business enabled. Can now approve customer accounts with join requests"}

@api_router.post("/admin/business/{business_id}/toggle-active-status")
async def toggle_business_active_status(business_id: str, active: bool, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Update business active status
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"is_active": active}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    status_text = "active" if active else "inactive"
    return {"message": f"Business status set to {status_text}. {'Business and its events will now appear in customer searches' if active else 'Business and its events are now hidden from customer searches'}"}


@api_router.get("/admin/events/pending")
async def get_pending_events(current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    events = await db.events.find(
        {"approval_status": "pending"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(1000)
    
    return events

@api_router.post("/admin/approve/event/{event_id}")
async def admin_approve_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get event details before approval
    event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    result = await db.events.update_one(
        {"event_id": event_id},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id'],
            "status": "active"
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Create notifications for all customers who are members of this business
    business_memberships = await db.business_memberships.find(
        {"business_id": event['business_id'], "status": "approved"},
        {"_id": 0, "customer_id": 1}
    ).to_list(None)
    
    # Create a notification for each customer
    for membership in business_memberships:
        notification = {
            "notification_id": f"NOTIF-{uuid.uuid4().hex[:8].upper()}",
            "customer_id": membership['customer_id'],
            "event_id": event['event_id'],
            "event_name": event['event_name'],
            "business_name": event['business_name'],
            "business_id": event['business_id'],
            "event_status": "active",
            "start_date": event['start_date'],
            "end_date": event['end_date'],
            "message": f"New event '{event['event_name']}' is now active at {event['business_name']}!",
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    return {"message": "Event approved and activated", "notifications_sent": len(business_memberships)}

@api_router.post("/admin/reject/event/{event_id}")
async def admin_reject_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.events.update_one(
        {"event_id": event_id},
        {"$set": {"approval_status": "rejected"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return {"message": "Event rejected"}

@api_router.delete("/admin/delete/event/{event_id}")
async def admin_delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete event and all related data
    await db.events.delete_one({"event_id": event_id})
    await db.event_memberships.delete_many({"event_id": event_id})
    await db.receipts.delete_many({"event_id": event_id})
    await db.coupons.delete_many({"event_id": event_id})
    await db.winners.delete_many({"event_id": event_id})
    await db.notifications.delete_many({"event_id": event_id})
    
    await log_audit("event_deleted", {"event_id": event_id}, user_id=current_user['admin_id'])
    
    return {"message": "Event and all related data deleted successfully"}

@api_router.get("/admin/customer/{user_id}/details")
async def get_customer_details(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get customer info
    customer = await db.customers.find_one({"user_id": user_id}, {"_id": 0, "password": 0})
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    # Get joined businesses (sorted by join date)
    business_memberships = await db.business_memberships.find(
        {"customer_id": user_id, "status": "approved"},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    # Batch query for businesses (fix N+1)
    business_ids = [m['business_id'] for m in business_memberships]
    businesses = []
    if business_ids:
        businesses = await db.businesses.find(
            {"business_id": {"$in": business_ids}},
            {"_id": 0, "password": 0}
        ).to_list(None)
    
    # Get joined events (sorted by join date)
    event_memberships = await db.event_memberships.find(
        {"customer_id": user_id, "status": "approved"},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    # Batch query for events (fix N+1)
    event_ids = [m['event_id'] for m in event_memberships]
    events = []
    if event_ids:
        events = await db.events.find(
            {"event_id": {"$in": event_ids}},
            {"_id": 0}
        ).to_list(None)
    
    return {
        "customer": customer,
        "businesses": businesses,
        "events": events
    }

@api_router.get("/admin/business/{business_id}/details")
async def get_business_details(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get business info
    business = await db.businesses.find_one({"business_id": business_id}, {"_id": 0, "password": 0})
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    # Get all events created by this business (sorted by creation date)
    events = await db.events.find(
        {"business_id": business_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(1000)
    
    # Get subscriber count
    subscriber_count = await db.business_memberships.count_documents(
        {"business_id": business_id, "status": "approved"}
    )
    
    return {
        "business": business,
        "events": events,
        "subscriber_count": subscriber_count
    }

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

# ============ CUSTOMER ENDPOINTS ============

@api_router.get("/businesses/search")
async def search_businesses(query: Optional[str] = None):
    search_query = {"approval_status": "approved", "is_active": True}
    if query:
        search_query["$or"] = [
            {"business_name": {"$regex": query, "$options": "i"}},
            {"business_type": {"$regex": query, "$options": "i"}},
            {"business_id": {"$regex": query, "$options": "i"}}
        ]
    businesses = await db.businesses.find(search_query, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(100)
    return businesses

@api_router.post("/approval-requests/send")
async def send_approval_request(business_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can send approval requests")
    
    # Check if already approved
    if current_user.get('approval_status') == 'approved':
        raise HTTPException(status_code=400, detail="You are already approved")
    
    # Check if request already exists
    existing = await db.approval_requests.find_one({
        "customer_id": current_user['user_id'],
        "business_id": business_id,
        "status": "pending"
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Request already sent to this business")
    
    # Get business details
    business = await db.businesses.find_one({"business_id": business_id}, {"_id": 0})
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    request = ApprovalRequest(
        customer_id=current_user['user_id'],
        customer_name=current_user['full_name'],
        customer_email=current_user['email'],
        business_id=business_id,
        business_name=business['business_name']
    )
    
    await db.approval_requests.insert_one(request.model_dump())
    await log_audit("approval_request_sent", {"request_id": request.request_id}, user_id=current_user['user_id'])
    
    return {"message": "Approval request sent", "request_id": request.request_id}

@api_router.get("/approval-requests/my")
async def get_my_approval_requests(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view approval requests")
    
    requests = await db.approval_requests.find(
        {"business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    ).to_list(1000)
    
    return requests

@api_router.post("/approval-requests/{request_id}/approve")
async def approve_customer_request(request_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can approve requests")
    
    request = await db.approval_requests.find_one(
        {"request_id": request_id, "business_id": current_user['business_id']},
        {"_id": 0}
    )
    
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Update customer approval status
    await db.customers.update_one(
        {"user_id": request['customer_id']},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['business_id'],
            "approved_by_type": "business"
        }}
    )
    
    # Update request status
    await db.approval_requests.update_one(
        {"request_id": request_id},
        {"$set": {
            "status": "approved",
            "responded_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    await log_audit(
        "customer_approved_by_business",
        {"customer_id": request['customer_id'], "request_id": request_id},
        user_id=current_user['business_id']
    )
    
    return {"message": "Customer approved"}

@api_router.post("/approval-requests/{request_id}/reject")
async def reject_customer_request(request_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can reject requests")
    
    result = await db.approval_requests.update_one(
        {"request_id": request_id, "business_id": current_user['business_id']},
        {"$set": {
            "status": "rejected",
            "responded_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Request not found")
    
    return {"message": "Request rejected"}

# ============ BUSINESS MEMBERSHIP ENDPOINTS ============

@api_router.put("/business/profile")
async def update_business_profile(
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update business profile information"""
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can update their profile")
    
    # Extract fields from request
    update_data = {}
    allowed_fields = [
        'business_address', 'phone_number', 'support_email',
        'facebook_url', 'instagram_url', 'linkedin_url', 'youtube_url'
    ]
    
    for field in allowed_fields:
        if field in request:
            update_data[field] = request[field]
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Update business profile
    result = await db.businesses.update_one(
        {"business_id": current_user['business_id']},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    await log_audit(
        "business_profile_updated",
        {"business_id": current_user['business_id'], "fields": list(update_data.keys())},
        user_id=current_user['business_id']
    )
    
    return {"message": "Profile updated successfully"}

@api_router.post("/businesses/join")
async def join_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can join businesses")
    
    # Check if already a member or pending
    existing = await db.business_memberships.find_one({
        "customer_id": current_user['user_id'],
        "business_id": business_id,
        "status": {"$in": ["pending", "approved"]}
    }, {"_id": 0})
    
    if existing:
        if existing['status'] == 'approved':
            raise HTTPException(status_code=400, detail="Already a member of this business")
        else:
            raise HTTPException(status_code=400, detail="Join request already pending")
    
    # Get business details
    business = await db.businesses.find_one({"business_id": business_id}, {"_id": 0})
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    membership = BusinessMembership(
        customer_id=current_user['user_id'],
        customer_name=current_user['full_name'],
        customer_email=current_user['email'],
        business_id=business_id,
        business_name=business['business_name']
    )
    
    await db.business_memberships.insert_one(membership.model_dump())
    await log_audit("business_join_requested", {"membership_id": membership.membership_id, "business_id": business_id}, user_id=current_user['user_id'])
    
    return {"message": "Join request sent", "membership_id": membership.membership_id, "status": "pending"}

@api_router.get("/businesses/join-requests")
async def get_business_join_requests(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view join requests")
    
    requests = await db.business_memberships.find(
        {"business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    return requests

@api_router.get("/businesses/subscribers")
async def get_business_subscribers(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view subscribers")
    
    # Get all approved members sorted by approval date descending
    subscribers = await db.business_memberships.find(
        {"business_id": current_user['business_id'], "status": "approved"},
        {"_id": 0}
    ).sort("approved_at", -1).to_list(1000)
    
    # Batch query for customer details (fix N+1)
    customer_ids = [s['customer_id'] for s in subscribers]
    if customer_ids:
        customers = await db.customers.find(
            {"user_id": {"$in": customer_ids}},
            {"_id": 0, "user_id": 1, "full_name": 1, "email": 1, "phone_number": 1}
        ).to_list(None)
        customer_map = {c['user_id']: c for c in customers}
        
        # Enrich subscribers with customer details
        for subscriber in subscribers:
            customer = customer_map.get(subscriber['customer_id'])
            if customer:
                subscriber['customer_phone'] = customer.get('phone_number', 'N/A')
    
    return subscribers

@api_router.post("/businesses/approve-join/{membership_id}")
async def approve_business_join(membership_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can approve join requests")
    
    membership = await db.business_memberships.find_one(
        {"membership_id": membership_id, "business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    )
    
    if not membership:
        raise HTTPException(status_code=404, detail="Join request not found")
    
    # Check if business is Premium (customer_approval_required = true)
    business = await db.businesses.find_one(
        {"business_id": current_user['business_id']},
        {"_id": 0, "customer_approval_required": 1, "business_name": 1}
    )
    
    is_premium = business and business.get('customer_approval_required', False)
    business_name = business.get('business_name', 'Unknown Business')
    
    # Update membership status for the approved customer
    await db.business_memberships.update_one(
        {"membership_id": membership_id},
        {"$set": {
            "status": "approved",
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "approved_by": current_user['business_id']
        }}
    )
    
    await log_audit(
        "business_join_approved",
        {"membership_id": membership_id, "customer_id": membership['customer_id']},
        user_id=current_user['business_id']
    )
    
    # If Premium Business, also approve the customer account if pending
    if is_premium:
        customer = await db.customers.find_one(
            {"user_id": membership['customer_id']},
            {"_id": 0, "approval_status": 1}
        )
        
        if customer and customer.get('approval_status') == 'pending':
            await db.customers.update_one(
                {"user_id": membership['customer_id']},
                {"$set": {
                    "approval_status": "approved",
                    "approved_by": business_name,
                    "approved_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            return {
                "message": "Join request approved. Premium Business: Customer account also approved",
                "customer_account_approved": True
            }
        
        return {"message": "Join request approved"}
    
    # Non-Premium Business: Only approve the membership, not the customer account
    return {"message": "Join request approved"}

@api_router.post("/businesses/reject-join/{membership_id}")
async def reject_business_join(membership_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can reject join requests")
    
    result = await db.business_memberships.update_one(
        {"membership_id": membership_id, "business_id": current_user['business_id'], "status": "pending"},
        {"$set": {"status": "rejected"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Join request not found")
    
    return {"message": "Join request rejected"}

@api_router.get("/businesses/{business_id}/membership-status")
async def get_business_membership_status(business_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can check membership status")
    
    membership = await db.business_memberships.find_one(
        {"customer_id": current_user['user_id'], "business_id": business_id},
        {"_id": 0}
    )
    
    if not membership:
        return {"status": "not_member"}
    
    return {"status": membership['status'], "membership": membership}

# Wishlist Routes
@api_router.post("/wishlist/add/{event_id}")
async def add_to_wishlist(event_id: str, current_user: dict = Depends(get_current_user)):
    """Add an event to customer's wishlist"""
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can add to wishlist")
    
    # Check if event exists
    event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Add to wishlist (using array in customer document)
    result = await db.customers.update_one(
        {"user_id": current_user['user_id']},
        {"$addToSet": {"wishlist": event_id}}  # $addToSet prevents duplicates
    )
    
    return {"message": "Event added to wishlist", "event_id": event_id}

@api_router.delete("/wishlist/remove/{event_id}")
async def remove_from_wishlist(event_id: str, current_user: dict = Depends(get_current_user)):
    """Remove an event from customer's wishlist"""
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can remove from wishlist")
    
    result = await db.customers.update_one(
        {"user_id": current_user['user_id']},
        {"$pull": {"wishlist": event_id}}
    )
    
    return {"message": "Event removed from wishlist", "event_id": event_id}

@api_router.get("/wishlist")
async def get_wishlist(current_user: dict = Depends(get_current_user)):
    """Get all events in customer's wishlist"""
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can access wishlist")
    
    # Get customer wishlist
    customer = await db.customers.find_one({"user_id": current_user['user_id']}, {"_id": 0, "wishlist": 1})
    wishlist_event_ids = customer.get('wishlist', []) if customer else []
    
    if not wishlist_event_ids:
        return []
    
    # Get full event details for wishlisted events
    events = await db.events.find(
        {"event_id": {"$in": wishlist_event_ids}},
        {"_id": 0}
    ).to_list(None)
    
    return events

# Notifications Routes
@api_router.get("/notifications")
async def get_customer_notifications(current_user: dict = Depends(get_current_user)):
    """Get all notifications for the current customer"""
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can access notifications")
    
    # Get notifications for this specific customer or all customers (customer_id is None)
    notifications = await db.notifications.find({
        "$or": [
            {"customer_id": current_user['user_id']},
            {"customer_id": None}
        ]
    }, {"_id": 0}).sort("created_at", -1).to_list(None)
    
    return notifications

@api_router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_user)):
    """Mark a notification as read"""
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can mark notifications")
    
    result = await db.notifications.update_one(
        {"notification_id": notification_id},
        {"$set": {"is_read": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {"message": "Notification marked as read"}

@api_router.get("/customers/my-businesses")
async def get_my_businesses(current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can view joined businesses")
    
    # Get all approved and pending memberships (sorted by join date)
    memberships = await db.business_memberships.find(
        {"customer_id": current_user['user_id'], "status": {"$in": ["approved", "pending"]}},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    # Fetch business details in one query - optimized to avoid N+1 queries
    business_ids = [membership['business_id'] for membership in memberships]
    businesses_list = await db.businesses.find(
        {"business_id": {"$in": business_ids}},
        {"_id": 0, "password": 0}
    ).to_list(None)
    
    # Create a mapping of business_id to business
    business_map = {b['business_id']: b for b in businesses_list}
    
    # Build result with membership details
    businesses = []
    for membership in memberships:
        business = business_map.get(membership['business_id'])
        if business:
            # Add membership status to business object
            business['membership_status'] = membership['status']
            business['requested_at'] = membership['requested_at']
            businesses.append(business)
    
    return businesses

# ============ EVENT MEMBERSHIP ENDPOINTS ============

@api_router.post("/events/join")
async def join_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can join events")
    
    # Check if customer is approved
    if current_user.get('approval_status') != 'approved':
        raise HTTPException(
            status_code=403, 
            detail="Your account must be approved by an admin before you can join events. Please wait for approval."
        )
    
    # Get event details first
    event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if customer is an approved member of the business that owns this event
    business_membership = await db.business_memberships.find_one({
        "customer_id": current_user['user_id'],
        "business_id": event['business_id']
    }, {"_id": 0})
    
    if not business_membership or business_membership.get('status') != 'approved':
        raise HTTPException(
            status_code=403, 
            detail=f"You must be an approved member of {event['business_name']} before you can join their events. Please join the business first."
        )
    
    # Check if already a member or pending
    existing = await db.event_memberships.find_one({
        "customer_id": current_user['user_id'],
        "event_id": event_id,
        "status": {"$in": ["pending", "approved"]}
    }, {"_id": 0})
    
    if existing:
        if existing['status'] == 'approved':
            raise HTTPException(status_code=400, detail="Already a member of this event")
        else:
            raise HTTPException(status_code=400, detail="Join request already pending")
    
    membership = EventMembership(
        customer_id=current_user['user_id'],
        customer_name=current_user['full_name'],
        customer_email=current_user['email'],
        event_id=event_id,
        event_name=event['event_name'],
        business_id=event['business_id'],
        business_name=event['business_name']
    )
    
    await db.event_memberships.insert_one(membership.model_dump())
    await log_audit("event_join_requested", {"membership_id": membership.membership_id, "event_id": event_id}, user_id=current_user['user_id'])
    
    return {"message": "Join request sent", "membership_id": membership.membership_id, "status": "pending"}

@api_router.get("/events/join-requests")
async def get_event_join_requests(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view join requests")
    
    requests = await db.event_memberships.find(
        {"business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    return requests

@api_router.post("/events/approve-join/{membership_id}")
async def approve_event_join(membership_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can approve join requests")
    
    membership = await db.event_memberships.find_one(
        {"membership_id": membership_id, "business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    )
    
    if not membership:
        raise HTTPException(status_code=404, detail="Join request not found")
    
    # Update membership status
    await db.event_memberships.update_one(
        {"membership_id": membership_id},
        {"$set": {
            "status": "approved",
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "approved_by": current_user['business_id']
        }}
    )
    
    await log_audit(
        "event_join_approved",
        {"membership_id": membership_id, "customer_id": membership['customer_id'], "event_id": membership['event_id']},
        user_id=current_user['business_id']
    )
    
    return {"message": "Join request approved"}

@api_router.post("/events/reject-join/{membership_id}")
async def reject_event_join(membership_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can reject join requests")
    
    result = await db.event_memberships.update_one(
        {"membership_id": membership_id, "business_id": current_user['business_id'], "status": "pending"},
        {"$set": {"status": "rejected"}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Join request not found")
    
    return {"message": "Join request rejected"}

@api_router.get("/events/{event_id}/membership-status")
async def get_event_membership_status(event_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can check membership status")
    
    membership = await db.event_memberships.find_one(
        {"customer_id": current_user['user_id'], "event_id": event_id},
        {"_id": 0}
    )
    
    if not membership:
        return {"status": "not_member"}
    
    return {"status": membership['status'], "membership": membership}

@api_router.get("/customers/my-events")
async def get_my_events(current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can view joined events")
    
    # Get all approved and pending memberships (sorted by join date)
    memberships = await db.event_memberships.find(
        {"customer_id": current_user['user_id'], "status": {"$in": ["approved", "pending"]}},
        {"_id": 0}
    ).sort("joined_at", -1).to_list(1000)
    
    # Fetch event details in one query - optimized to avoid N+1 queries
    event_ids = [membership['event_id'] for membership in memberships]
    events_list = await db.events.find(
        {"event_id": {"$in": event_ids}},
        {"_id": 0}
    ).to_list(None)
    
    # Create a mapping of event_id to event
    event_map = {e['event_id']: e for e in events_list}
    
    # Build result with membership details
    events = []
    for membership in memberships:
        event = event_map.get(membership['event_id'])
        if event:
            # Add membership status to event object
            event['membership_status'] = membership['status']
            event['requested_at'] = membership['requested_at']
            events.append(event)
    
    return events

@api_router.get("/events/active")
async def get_active_events(
    search: Optional[str] = None,
    business_id: Optional[str] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
):
    # First get all active businesses
    active_business_ids = []
    active_businesses = await db.businesses.find({"is_active": True}, {"_id": 0, "business_id": 1}).to_list(1000)
    active_business_ids = [b['business_id'] for b in active_businesses]
    
    # Query events that belong to active businesses (sorted by creation date)
    query = {"status": "active", "business_id": {"$in": active_business_ids}}
    
    # Filter by specific business if requested
    if business_id:
        query["business_id"] = business_id
    
    if search:
        query["$or"] = [
            {"event_name": {"$regex": search, "$options": "i"}},
            {"event_description": {"$regex": search, "$options": "i"}},
            {"event_id": {"$regex": search, "$options": "i"}},
            {"business_name": {"$regex": search, "$options": "i"}}
        ]
    
    events = await db.events.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    # If user is authenticated, add membership status to each event
    current_user = None
    if credentials:
        try:
            token = credentials.credentials
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = payload.get("sub")
            role = payload.get("role")
            
            if user_id and role == 'customer':
                current_user = await db.customers.find_one({"user_id": user_id}, {"_id": 0, "password": 0})
        except Exception:
            pass
    
    if current_user:
        event_ids = [event['event_id'] for event in events]
        memberships = await db.event_memberships.find(
            {"customer_id": current_user['user_id'], "event_id": {"$in": event_ids}},
            {"_id": 0, "event_id": 1, "status": 1}
        ).to_list(1000)
        
        membership_map = {m['event_id']: m['status'] for m in memberships}
        
        for event in events:
            event['membership_status'] = membership_map.get(event['event_id'], 'not_joined')
    
    return events

@api_router.get("/events/my")
async def get_my_events(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view their events")
    
    events = await db.events.find({"business_id": current_user['business_id']}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return events

@api_router.get("/events/{event_id}")
async def get_event(event_id: str):
    event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event

@api_router.post("/receipts/submit")
async def submit_receipt(receipt_data: ReceiptSubmit, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can submit receipts")
    
    event = await db.events.find_one({"event_id": receipt_data.event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Check if event is completed
    if event.get('status') == 'completed':
        raise HTTPException(status_code=400, detail="Draw complete for this event. Receipt submission is closed.")
    
    # Check if customer has approved event membership
    event_membership = await db.event_memberships.find_one({
        "customer_id": current_user['user_id'],
        "event_id": receipt_data.event_id,
        "status": "approved"
    }, {"_id": 0})
    
    if not event_membership:
        raise HTTPException(
            status_code=403, 
            detail="You must be an approved member of this event to submit receipts. Please join the event first."
        )
    
    receipt = Receipt(
        user_id=current_user['user_id'],
        customer_name=current_user['full_name'],
        event_id=receipt_data.event_id,
        business_id=event['business_id'],
        **receipt_data.model_dump(exclude={"event_id"})
    )
    
    await db.receipts.insert_one(receipt.model_dump())
    await log_audit("receipt_submitted", {"receipt_id": receipt.receipt_id}, user_id=current_user['user_id'], receipt_id=receipt.receipt_id)
    
    return receipt

@api_router.post("/receipts/upload/{event_id}")
async def upload_receipt_image(
    event_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can upload receipts")
    
    # Save file
    file_ext = file.filename.split('.')[-1]
    filename = f"{current_user['user_id']}_{uuid.uuid4().hex[:8]}.{file_ext}"
    file_path = UPLOAD_DIR / filename
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {"image_url": f"/uploads/receipts/{filename}"}

@api_router.get("/receipts/my")
async def get_my_receipts(current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can view receipts")
    
    receipts = await db.receipts.find({"user_id": current_user['user_id']}, {"_id": 0}).sort("transaction_date", -1).to_list(1000)
    return receipts

@api_router.get("/receipts/event/{event_id}")
async def get_event_receipts(event_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view event receipts")
    
    receipts = await db.receipts.find(
        {"event_id": event_id, "business_id": current_user['business_id'], "status": "approved"},
        {"_id": 0}
    ).sort("transaction_date", -1).to_list(1000)
    
    # Enrich with customer email - optimized to avoid N+1 queries
    user_ids = list(set([receipt['user_id'] for receipt in receipts]))
    customers = await db.customers.find(
        {"user_id": {"$in": user_ids}},
        {"_id": 0, "user_id": 1, "email": 1}
    ).to_list(None)
    
    # Create a mapping of user_id to email
    customer_email_map = {c['user_id']: c['email'] for c in customers}
    
    # Add customer email to each receipt
    for receipt in receipts:
        receipt['customer_email'] = customer_email_map.get(receipt['user_id'], 'N/A')
    
    return receipts

@api_router.get("/coupons/my")
async def get_my_coupons(current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can view coupons")
    
    coupons = await db.coupons.find({"user_id": current_user['user_id']}, {"_id": 0}).to_list(1000)
    
    # Fetch all event details in one query - optimized to avoid N+1 queries
    event_ids = list(set([coupon['event_id'] for coupon in coupons]))
    events = await db.events.find(
        {"event_id": {"$in": event_ids}},
        {"_id": 0}
    ).to_list(None)
    
    # Create a mapping of event_id to event
    event_map = {event['event_id']: event for event in events}
    
    # Group by event
    event_coupons = {}
    for coupon in coupons:
        event_id = coupon['event_id']
        if event_id not in event_coupons:
            event_coupons[event_id] = {
                "event": event_map.get(event_id),
                "coupons": []
            }
        event_coupons[event_id]['coupons'].append(coupon)
    
    return list(event_coupons.values())

@api_router.get("/coupons/event/{event_id}")
async def get_event_coupons(event_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can view event coupons")
    
    coupons = await db.coupons.find(
        {"event_id": event_id, "business_id": current_user['business_id']},
        {"_id": 0}
    ).to_list(10000)
    return coupons

@api_router.get("/coupons/receipt/{receipt_id}")
async def get_receipt_coupons(receipt_id: str, current_user: dict = Depends(get_current_user)):
    if "user_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only customers can view their coupons")
    
    coupons = await db.coupons.find(
        {"receipt_id": receipt_id, "user_id": current_user['user_id']},
        {"_id": 0}
    ).to_list(1000)
    return coupons

# ============ BUSINESS ENDPOINTS ============

@api_router.post("/events", response_model=Event)
async def create_event(event_data: EventCreate, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can create events")
    
    # Check if this business requires event approval
    business = await db.businesses.find_one({"business_id": current_user['business_id']}, {"_id": 0})
    approval_required = business.get('event_approval_required', True) if business else True
    
    event = Event(
        business_id=current_user['business_id'],
        business_name=current_user['business_name'],
        approval_status="approved" if not approval_required else "pending",
        approved_by="system" if not approval_required else None,
        status="active" if not approval_required else "draft",
        **event_data.model_dump()
    )
    
    await db.events.insert_one(event.model_dump())
    await log_audit("event_created", {"event_id": event.event_id, "event_name": event.event_name}, user_id=current_user['business_id'], event_id=event.event_id)
    
    # If event is auto-approved, send notifications to all business members
    if not approval_required:
        business_memberships = await db.business_memberships.find(
            {"business_id": event.business_id, "status": "approved"},
            {"_id": 0, "customer_id": 1}
        ).to_list(None)
        
        # Create a notification for each customer
        for membership in business_memberships:
            notification = {
                "notification_id": f"NOTIF-{uuid.uuid4().hex[:8].upper()}",
                "customer_id": membership['customer_id'],
                "event_id": event.event_id,
                "event_name": event.event_name,
                "business_name": event.business_name,
                "business_id": event.business_id,
                "event_status": "active",
                "start_date": event.start_date,
                "end_date": event.end_date,
                "message": f"New event '{event.event_name}' is now active at {event.business_name}!",
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
    
    return event

@api_router.patch("/events/{event_id}/status")
async def update_event_status(event_id: str, status: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can update events")
    
    # Check if event is approved before allowing activation
    if status == "active":
        event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        if event.get('approval_status') != 'approved':
            raise HTTPException(status_code=403, detail="Event must be approved by admin before activation")
    
    result = await db.events.update_one(
        {"event_id": event_id, "business_id": current_user['business_id']},
        {"$set": {"status": status}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    
    await log_audit("event_status_updated", {"event_id": event_id, "status": status}, user_id=current_user['business_id'], event_id=event_id)
    return {"message": "Event status updated"}

class EventUpdate(BaseModel):
    event_name: Optional[str] = None
    event_description: Optional[str] = None
    coupon_value: Optional[float] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    event_url: Optional[str] = None
    prizes: Optional[List[PrizeConfig]] = None

@api_router.patch("/events/{event_id}")
async def update_event(event_id: str, update_data: EventUpdate, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can update events")
    
    # Get current event
    event = await db.events.find_one(
        {"event_id": event_id, "business_id": current_user['business_id']},
        {"_id": 0}
    )
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Build update dict based on event status
    update_dict = {}
    
    if event['status'] == 'draft':
        # Draft events can be fully edited
        for field, value in update_data.model_dump(exclude_unset=True).items():
            if value is not None:
                update_dict[field] = value
    elif event['status'] == 'active':
        # Active (approved) events can edit name, description, prizes, and dates
        allowed_fields = ['event_name', 'event_description', 'prizes', 'start_date', 'end_date', 'draw_date']
        has_updates = False
        for field, value in update_data.model_dump(exclude_unset=True).items():
            if field in allowed_fields and value is not None:
                update_dict[field] = value
                has_updates = True
        
        if not has_updates:
            raise HTTPException(
                status_code=400, 
                detail="Only name, description, prizes, and dates can be edited for active events"
            )
    else:
        raise HTTPException(status_code=400, detail="Cannot edit completed events")
    
    if not update_dict:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    # Perform update
    result = await db.events.update_one(
        {"event_id": event_id},
        {"$set": update_dict}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Event not found or no changes made")
    
    await log_audit(
        "event_updated",
        {"event_id": event_id, "updated_fields": list(update_dict.keys())},
        user_id=current_user['business_id'],
        event_id=event_id
    )
    
    # Return updated event
    updated_event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    return updated_event

@api_router.get("/receipts/pending")
async def get_pending_receipts(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can review receipts")
    
    receipts = await db.receipts.find(
        {"business_id": current_user['business_id'], "status": "pending"},
        {"_id": 0}
    ).sort("transaction_date", -1).to_list(1000)
    
    # Enrich receipts with event names
    event_ids = list(set([r['event_id'] for r in receipts if r.get('event_id')]))
    if event_ids:
        events = await db.events.find(
            {"event_id": {"$in": event_ids}},
            {"_id": 0, "event_id": 1, "event_name": 1}
        ).to_list(1000)
        event_map = {e['event_id']: e['event_name'] for e in events}
        
        # Add event_name to each receipt
        for receipt in receipts:
            receipt['event_name'] = event_map.get(receipt.get('event_id'), 'Unknown Event')
    
    return receipts

@api_router.get("/receipts/pending-and-rejected")
async def get_pending_and_rejected_receipts(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can review receipts")
    
    receipts = await db.receipts.find(
        {
            "business_id": current_user['business_id'], 
            "status": {"$in": ["pending", "rejected"]}
        },
        {"_id": 0}
    ).sort("transaction_date", -1).to_list(1000)
    
    # Enrich receipts with event names
    event_ids = list(set([r['event_id'] for r in receipts if r.get('event_id')]))
    events = await db.events.find(
        {"event_id": {"$in": event_ids}},
        {"_id": 0, "event_id": 1, "event_name": 1}
    ).to_list(1000)
    event_map = {e['event_id']: e['event_name'] for e in events}
    
    # Add event_name to each receipt
    for receipt in receipts:
        receipt['event_name'] = event_map.get(receipt.get('event_id'), 'Unknown Event')
    
    return receipts


@api_router.post("/receipts/{receipt_id}/approve")
async def approve_receipt(receipt_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can approve receipts")
    
    receipt = await db.receipts.find_one(
        {"receipt_id": receipt_id, "business_id": current_user['business_id']},
        {"_id": 0}
    )
    
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    if receipt['status'] != 'pending':
        raise HTTPException(status_code=400, detail="Receipt already reviewed")
    
    # Update receipt status
    await db.receipts.update_one(
        {"receipt_id": receipt_id},
        {"$set": {
            "status": "approved",
            "reviewed_by": current_user['business_id'],
            "reviewed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Get event details
    event = await db.events.find_one({"event_id": receipt['event_id']}, {"_id": 0})
    
    # Generate coupons
    coupon_count = int(receipt['transaction_amount'] // event['coupon_value'])
    if receipt['transaction_amount'] % event['coupon_value'] > 0:
        coupon_count += 1
    
    coupons_generated = []
    for i in range(coupon_count):
        coupon = Coupon(
            coupon_id=generate_coupon_id(receipt['event_id']),
            user_id=receipt['user_id'],
            business_id=receipt['business_id'],
            event_id=receipt['event_id'],
            receipt_id=receipt_id
        )
        await db.coupons.insert_one(coupon.model_dump())
        coupons_generated.append(coupon.coupon_id)
    
    await log_audit(
        "receipt_approved_coupons_generated",
        {
            "receipt_id": receipt_id,
            "coupon_count": coupon_count,
            "coupons": coupons_generated
        },
        user_id=current_user['business_id'],
        receipt_id=receipt_id
    )
    
    return {"message": "Receipt approved", "coupons_generated": coupon_count, "coupon_ids": coupons_generated}

@api_router.post("/receipts/{receipt_id}/reject")
async def reject_receipt(receipt_id: str, reason: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can reject receipts")
    
    result = await db.receipts.update_one(
        {"receipt_id": receipt_id, "business_id": current_user['business_id'], "status": "pending"},
        {"$set": {
            "status": "rejected",
            "reviewed_by": current_user['business_id'],
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "rejection_reason": reason
        }}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Receipt not found or already reviewed")
    
    await log_audit(
        "receipt_rejected",
        {"receipt_id": receipt_id, "reason": reason},
        user_id=current_user['business_id'],
        receipt_id=receipt_id
    )
    
    return {"message": "Receipt rejected"}

@api_router.post("/events/{event_id}/draw")
async def execute_draw(event_id: str, current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can execute draws")
    
    event = await db.events.find_one(
        {"event_id": event_id, "business_id": current_user['business_id']},
        {"_id": 0}
    )
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    if event.get('draw_executed_at'):
        raise HTTPException(status_code=400, detail="Draw already executed")
    
    # Get all approved coupons for this event
    coupons = await db.coupons.find(
        {"event_id": event_id, "status": "approved"},
        {"_id": 0}
    ).to_list(10000)
    
    if len(coupons) == 0:
        raise HTTPException(status_code=400, detail="No approved coupons found")
    
    # Generate cryptographic random seed
    rng_seed = secrets.token_hex(32)
    rng_hash = hashlib.sha256(rng_seed.encode()).hexdigest()
    
    # Use secrets for secure random selection
    random.seed(rng_seed)
    
    winners = []
    remaining_coupons = coupons.copy()
    
    for prize in event['prizes']:
        if len(remaining_coupons) == 0:
            break
        
        winner_coupon = random.choice(remaining_coupons)
        remaining_coupons.remove(winner_coupon)
        
        winner = {
            "prize_name": prize['prize_name'],
            "prize_amount": prize['prize_amount'],
            "prize_description": prize['prize_description'],
            "coupon_id": winner_coupon['coupon_id'],
            "user_id": winner_coupon['user_id']
        }
        winners.append(winner)
        
        # Update coupon status
        await db.coupons.update_one(
            {"coupon_id": winner_coupon['coupon_id']},
            {"$set": {"status": "winner"}}
        )
    
    # Update event
    draw_timestamp = datetime.now(timezone.utc).isoformat()
    await db.events.update_one(
        {"event_id": event_id},
        {"$set": {
            "draw_executed_at": draw_timestamp,
            "status": "completed"
        }}
    )
    
    # Store winners
    await db.winners.insert_one({
        "event_id": event_id,
        "winners": winners,
        "total_coupons": len(coupons),
        "rng_hash": rng_hash,
        "executed_at": draw_timestamp
    })
    
    await log_audit(
        "draw_executed",
        {
            "event_id": event_id,
            "winners_count": len(winners),
            "total_coupons": len(coupons),
            "rng_hash": rng_hash
        },
        user_id=current_user['business_id'],
        event_id=event_id
    )
    
    return {"winners": winners, "total_coupons": len(coupons)}
    


# ===== QR CODE MANAGEMENT =====

@api_router.post("/business/regenerate-qr")
async def regenerate_business_qr(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can regenerate QR codes")
    
    business_id = current_user['business_id']
    
    # Generate new QR code data (using business_id)
    qr_code_data = business_id
    
    # Update business with new QR code data
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"qr_code_data": qr_code_data, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    return {"message": "QR code regenerated successfully", "qr_code_data": qr_code_data}

@api_router.get("/business/qr-code")
async def get_business_qr_code(current_user: dict = Depends(get_current_user)):
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can access QR codes")
    
    business = await db.businesses.find_one({"business_id": current_user['business_id']}, {"_id": 0})
    
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    # If no QR code data exists, generate it
    if not business.get('qr_code_data'):
        qr_code_data = business['business_id']
        await db.businesses.update_one(
            {"business_id": business['business_id']},
            {"$set": {"qr_code_data": qr_code_data}}
        )
        business['qr_code_data'] = qr_code_data
    
    return {"qr_code_data": business['qr_code_data'], "business_name": business['business_name']}

# ===== PUBLIC QR SCAN ENDPOINT =====

@api_router.get("/public/business/{business_id}")
async def get_business_for_join(business_id: str):
    """Public endpoint to get business info for QR code scanning"""
    business = await db.businesses.find_one(
        {"business_id": business_id, "is_active": True, "approval_status": "approved"},
        {"_id": 0, "password": 0}
    )
    
    if not business:
        raise HTTPException(status_code=404, detail="Business not found or not available")
    
    return business

@api_router.get("/public/event/{event_id}")
async def get_event_for_join(event_id: str):
    """Public endpoint to get event info for QR code scanning"""
    event = await db.events.find_one(
        {"event_id": event_id, "status": "active", "approval_status": "approved"},
        {"_id": 0}
    )
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found or not available")
    
    return event

# ===== ADMIN DELETE/DEACTIVATE ENDPOINTS =====

@api_router.delete("/admin/customer/{user_id}")
async def admin_delete_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete customer and all related data
    customer = await db.customers.find_one({"user_id": user_id}, {"_id": 0})
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    # Delete customer
    await db.customers.delete_one({"user_id": user_id})
    
    # Delete related data
    await db.business_memberships.delete_many({"customer_id": user_id})
    await db.event_memberships.delete_many({"customer_id": user_id})
    await db.receipts.delete_many({"user_id": user_id})
    await db.coupons.delete_many({"user_id": user_id})
    await db.notifications.delete_many({"customer_id": user_id})
    
    await log_audit("customer_deleted", {"user_id": user_id, "email": customer['email']}, user_id=current_user['admin_id'])
    
    return {"message": "Customer deleted successfully"}

@api_router.patch("/admin/customer/{user_id}/deactivate")
async def admin_deactivate_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.customers.update_one(
        {"user_id": user_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    await log_audit("customer_deactivated", {"user_id": user_id}, user_id=current_user['admin_id'])
    
    return {"message": "Customer deactivated successfully"}

@api_router.patch("/admin/customer/{user_id}/activate")
async def admin_activate_customer(user_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.customers.update_one(
        {"user_id": user_id},
        {"$set": {"is_active": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    await log_audit("customer_activated", {"user_id": user_id}, user_id=current_user['admin_id'])
    
    return {"message": "Customer activated successfully"}

@api_router.delete("/admin/business/{business_id}")
async def admin_delete_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete business and all related data
    business = await db.businesses.find_one({"business_id": business_id}, {"_id": 0})
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    
    # Delete business
    await db.businesses.delete_one({"business_id": business_id})
    
    # Delete related data
    await db.events.delete_many({"business_id": business_id})
    await db.business_memberships.delete_many({"business_id": business_id})
    await db.receipts.delete_many({"business_id": business_id})
    
    await log_audit("business_deleted", {"business_id": business_id, "business_name": business['business_name']}, user_id=current_user['admin_id'])
    
    return {"message": "Business deleted successfully"}

@api_router.patch("/admin/business/{business_id}/deactivate")
async def admin_deactivate_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    await log_audit("business_deactivated", {"business_id": business_id}, user_id=current_user['admin_id'])
    
    return {"message": "Business deactivated successfully"}

@api_router.patch("/admin/business/{business_id}/activate")
async def admin_activate_business(business_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"is_active": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    await log_audit("business_activated", {"business_id": business_id}, user_id=current_user['admin_id'])
    
    return {"message": "Business activated successfully"}

@api_router.delete("/admin/event/{event_id}")
async def admin_delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete event and all related data
    event = await db.events.find_one({"event_id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Delete event
    await db.events.delete_one({"event_id": event_id})
    
    # Delete related data
    await db.event_memberships.delete_many({"event_id": event_id})
    await db.receipts.delete_many({"event_id": event_id})
    await db.coupons.delete_many({"event_id": event_id})
    await db.draw_winners.delete_many({"event_id": event_id})
    await db.notifications.delete_many({"event_id": event_id})
    
    await log_audit("event_deleted", {"event_id": event_id, "event_name": event['event_name']}, user_id=current_user['admin_id'])
    
    return {"message": "Event deleted successfully"}

@api_router.patch("/admin/event/{event_id}/cancel")
async def admin_cancel_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.events.update_one(
        {"event_id": event_id},
        {"$set": {"status": "cancelled", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Event not found")
    
    await log_audit("event_cancelled", {"event_id": event_id}, user_id=current_user['admin_id'])
    
    return {"message": "Event cancelled successfully"}

@api_router.get("/events/{event_id}/winners")
async def get_event_winners(event_id: str):
    winners_doc = await db.winners.find_one({"event_id": event_id}, {"_id": 0})
    if not winners_doc:
        return {"winners": [], "draw_executed": False}
    
    # Batch query for customer details (fix N+1)
    user_ids = [w['user_id'] for w in winners_doc['winners']]
    if user_ids:
        customers = await db.customers.find(
            {"user_id": {"$in": user_ids}},
            {"_id": 0, "user_id": 1, "full_name": 1, "email": 1, "phone_number": 1}
        ).to_list(None)
        customer_map = {c['user_id']: c for c in customers}
        
        # Enrich winners with customer details
        for winner in winners_doc['winners']:
            customer = customer_map.get(winner['user_id'])
            if customer:
                winner['customer_name'] = customer['full_name']
                winner['customer_email'] = customer['email']
                winner['customer_phone'] = customer.get('phone_number', 'N/A')
    
    return {"winners": winners_doc['winners'], "draw_executed": True, "executed_at": winners_doc['executed_at']}

# Bulk Approval Endpoints
class BulkApprovalRequest(BaseModel):
    ids: List[str] = Field(..., max_length=50)

@api_router.post("/admin/bulk-approve/customers")
async def bulk_approve_customers(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be approved at once")
    
    result = await db.customers.update_many(
        {"user_id": {"$in": request.ids}},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id'],
            "approved_by_type": "admin"
        }}
    )
    
    await log_audit("bulk_customers_approved", {"count": result.modified_count, "ids": request.ids}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} customers approved", "count": result.modified_count}

@api_router.post("/admin/bulk-reject/customers")
async def bulk_reject_customers(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be rejected at once")
    
    result = await db.customers.update_many(
        {"user_id": {"$in": request.ids}},
        {"$set": {"approval_status": "rejected"}}
    )
    
    await log_audit("bulk_customers_rejected", {"count": result.modified_count, "ids": request.ids}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} customers rejected", "count": result.modified_count}

@api_router.post("/admin/bulk-approve/businesses")
async def bulk_approve_businesses(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be approved at once")
    
    result = await db.businesses.update_many(
        {"business_id": {"$in": request.ids}},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id']
        }}
    )
    
    await log_audit("bulk_businesses_approved", {"count": result.modified_count, "ids": request.ids}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} businesses approved", "count": result.modified_count}

@api_router.post("/admin/bulk-reject/businesses")
async def bulk_reject_businesses(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be rejected at once")
    
    result = await db.businesses.update_many(
        {"business_id": {"$in": request.ids}},
        {"$set": {"approval_status": "rejected"}}
    )
    
    await log_audit("bulk_businesses_rejected", {"count": result.modified_count, "ids": request.ids}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} businesses rejected", "count": result.modified_count}

@api_router.post("/admin/bulk-approve/events")
async def bulk_approve_events(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be approved at once")
    
    # Get all events to send notifications
    events = await db.events.find({"event_id": {"$in": request.ids}}, {"_id": 0}).to_list(None)
    
    result = await db.events.update_many(
        {"event_id": {"$in": request.ids}},
        {"$set": {
            "approval_status": "approved",
            "approved_by": current_user['admin_id'],
            "status": "active"
        }}
    )
    
    # Send notifications for each approved event
    notification_count = 0
    for event in events:
        business_memberships = await db.business_memberships.find(
            {"business_id": event['business_id'], "status": "approved"},
            {"_id": 0, "customer_id": 1}
        ).to_list(None)
        
        for membership in business_memberships:
            notification = {
                "notification_id": f"NOTIF-{uuid.uuid4().hex[:8].upper()}",
                "customer_id": membership['customer_id'],
                "event_id": event['event_id'],
                "event_name": event['event_name'],
                "business_name": event['business_name'],
                "business_id": event['business_id'],
                "event_status": "active",
                "start_date": event['start_date'],
                "end_date": event['end_date'],
                "message": f"New event '{event['event_name']}' is now active at {event['business_name']}!",
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
            notification_count += 1
    
    await log_audit("bulk_events_approved", {"count": result.modified_count, "ids": request.ids, "notifications_sent": notification_count}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} events approved", "count": result.modified_count, "notifications_sent": notification_count}

@api_router.post("/admin/bulk-reject/events")
async def bulk_reject_events(request: BulkApprovalRequest, current_user: dict = Depends(get_current_user)):
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if len(request.ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 items can be rejected at once")
    
    result = await db.events.update_many(
        {"event_id": {"$in": request.ids}},
        {"$set": {"approval_status": "rejected"}}
    )
    
    await log_audit("bulk_events_rejected", {"count": result.modified_count, "ids": request.ids}, user_id=current_user['admin_id'])
    return {"message": f"{result.modified_count} events rejected", "count": result.modified_count}

# ===== RECEIPT FILE MANAGEMENT =====

@api_router.put("/admin/business/{business_id}/receipt-deletion")
async def toggle_receipt_deletion(
    business_id: str,
    allow: bool,
    current_user: dict = Depends(get_current_user)
):
    """Admin endpoint to toggle receipt deletion permission for a business"""
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.businesses.update_one(
        {"business_id": business_id},
        {"$set": {"allow_receipt_deletion": allow}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Business not found")
    
    await log_audit(
        "receipt_deletion_toggled",
        {"business_id": business_id, "allow": allow},
        user_id=current_user['admin_id']
    )
    
    return {"message": f"Receipt deletion {'enabled' if allow else 'disabled'} for business", "allow_receipt_deletion": allow}

@api_router.delete("/business/event/{event_id}/receipts")
async def delete_event_receipt_files(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Business endpoint to manually delete all receipt files for their event"""
    if "business_id" not in current_user:
        raise HTTPException(status_code=403, detail="Only businesses can delete receipt files")
    
    # Check if business has permission
    business = await db.businesses.find_one(
        {"business_id": current_user['business_id']},
        {"_id": 0, "allow_receipt_deletion": 1}
    )
    
    if not business or not business.get('allow_receipt_deletion', False):
        raise HTTPException(
            status_code=403,
            detail="Receipt deletion not enabled for your business. Contact admin."
        )
    
    # Verify event belongs to this business
    event = await db.events.find_one(
        {"event_id": event_id, "business_id": current_user['business_id']},
        {"_id": 0}
    )
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found or access denied")
    
    # Get all receipts with image URLs for this event
    receipts = await db.receipts.find(
        {"event_id": event_id, "receipt_image_url": {"$ne": None}},
        {"_id": 0, "receipt_image_url": 1}
    ).to_list(None)
    
    deleted_count = 0
    failed_files = []
    
    for receipt in receipts:
        if receipt.get('receipt_image_url'):
            # Extract filename from URL like "/uploads/receipts/filename.png"
            filename = receipt['receipt_image_url'].split('/')[-1]
            file_path = UPLOAD_DIR / filename
            
            try:
                if file_path.exists():
                    file_path.unlink()
                    deleted_count += 1
            except Exception as e:
                failed_files.append(filename)
                logging.error(f"Failed to delete {filename}: {str(e)}")
    
    await log_audit(
        "receipt_files_deleted",
        {
            "event_id": event_id,
            "deleted_count": deleted_count,
            "failed_count": len(failed_files)
        },
        user_id=current_user['business_id'],
        event_id=event_id
    )
    
    return {
        "message": f"Deleted {deleted_count} receipt files",
        "deleted_count": deleted_count,
        "failed_count": len(failed_files)
    }

@api_router.post("/admin/cleanup-completed-events")
async def cleanup_completed_events_receipts(current_user: dict = Depends(get_current_user)):
    """Admin endpoint to manually trigger cleanup of receipt files from completed events"""
    if "admin_id" not in current_user:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Find all completed events
    completed_events = await db.events.find(
        {"status": "completed"},
        {"_id": 0, "event_id": 1}
    ).to_list(None)
    
    total_deleted = 0
    events_processed = 0
    
    for event in completed_events:
        event_id = event['event_id']
        
        # Get all receipts with images for this event
        receipts = await db.receipts.find(
            {"event_id": event_id, "receipt_image_url": {"$ne": None}},
            {"_id": 0, "receipt_image_url": 1}
        ).to_list(None)
        
        for receipt in receipts:
            if receipt.get('receipt_image_url'):
                filename = receipt['receipt_image_url'].split('/')[-1]
                file_path = UPLOAD_DIR / filename
                
                try:
                    if file_path.exists():
                        file_path.unlink()
                        total_deleted += 1
                except Exception as e:
                    logging.error(f"Failed to delete {filename}: {str(e)}")
        
        events_processed += 1
    
    await log_audit(
        "completed_events_cleanup",
        {
            "events_processed": events_processed,
            "files_deleted": total_deleted
        },
        user_id=current_user['admin_id']
    )
    
    return {
        "message": f"Cleanup complete",
        "events_processed": events_processed,
        "files_deleted": total_deleted
    }

# Mount uploads directory
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR.parent)), name="uploads")

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===== SCHEDULED TASKS =====

async def auto_cleanup_completed_events():
    """Background task to automatically delete receipt files from completed events"""
    try:
        logger.info("Starting auto-cleanup of completed events receipts")
        
        # Find all completed events
        completed_events = await db.events.find(
            {"status": "completed"},
            {"_id": 0, "event_id": 1}
        ).to_list(None)
        
        total_deleted = 0
        events_processed = 0
        
        for event in completed_events:
            event_id = event['event_id']
            
            # Get all receipts with images for this event
            receipts = await db.receipts.find(
                {"event_id": event_id, "receipt_image_url": {"$ne": None}},
                {"_id": 0, "receipt_image_url": 1}
            ).to_list(None)
            
            for receipt in receipts:
                if receipt.get('receipt_image_url'):
                    filename = receipt['receipt_image_url'].split('/')[-1]
                    file_path = UPLOAD_DIR / filename
                    
                    try:
                        if file_path.exists():
                            file_path.unlink()
                            total_deleted += 1
                    except Exception as e:
                        logger.error(f"Failed to delete {filename}: {str(e)}")
            
            events_processed += 1
        
        logger.info(f"Auto-cleanup complete: {events_processed} events processed, {total_deleted} files deleted")
        
        # Log to audit
        await log_audit(
            "auto_cleanup_receipts",
            {
                "events_processed": events_processed,
                "files_deleted": total_deleted
            }
        )
    except Exception as e:
        logger.error(f"Error in auto-cleanup task: {str(e)}")

@app.on_event("startup")
async def startup_scheduler():
    """Start the scheduler on app startup"""
    # Run cleanup daily at 2 AM
    scheduler.add_job(
        auto_cleanup_completed_events,
        CronTrigger(hour=2, minute=0),
        id="receipt_cleanup",
        replace_existing=True
    )
    scheduler.start()
    logger.info("Scheduler started - receipt cleanup will run daily at 2 AM")

@app.on_event("shutdown")
async def shutdown_db_client():
    scheduler.shutdown()
    client.close()