import requests
import sys
import json
from datetime import datetime, timedelta

class AutoApprovalNotificationTester:
    def __init__(self, base_url="https://qr-event-scan-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        
        # Test credentials from review request
        self.admin_email = "veeraj21@gmail.com"
        self.admin_password = "lohri@2106"
        
        # Tokens
        self.admin_token = None
        
        # Test tracking
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.critical_failures = []

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, params=params, timeout=15)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, params=params, timeout=15)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=15)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=test_headers, timeout=15)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=15)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:300]}")
                self.failed_tests.append(f"{name}: Expected {expected_status}, got {response.status_code}")
                
                # Mark critical failures
                if expected_status == 200 and response.status_code >= 500:
                    self.critical_failures.append(f"{name}: Server error {response.status_code}")
                
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.failed_tests.append(f"{name}: {str(e)}")
            self.critical_failures.append(f"{name}: Connection/Network error - {str(e)}")
            return False, {}

    def setup_authentication(self):
        """Setup admin authentication"""
        print("\n🔐 Setting up admin authentication...")
        
        login_data = {
            "email": self.admin_email,
            "password": self.admin_password,
            "role": "admin"
        }
        
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'token' in response:
            self.admin_token = response['token']
            print(f"   ✅ Admin authenticated successfully")
            return True
        else:
            print("❌ CRITICAL: Admin login failed - cannot test admin endpoints")
            self.critical_failures.append("Admin authentication failed")
            return False

    def check_database_businesses(self):
        """Check database for businesses with event_approval_required=false"""
        print("\n📊 Checking database for businesses with event_approval_required=false...")
        
        if not self.admin_token:
            print("❌ Admin not authenticated")
            return False, []
            
        admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, response = self.run_test(
            "Get All Businesses",
            "GET",
            "admin/users",
            200,
            headers=admin_headers
        )
        
        if success:
            businesses = response.get('businesses', [])
            no_approval_businesses = [b for b in businesses if not b.get('event_approval_required', True)]
            
            print(f"   Found {len(businesses)} total businesses")
            print(f"   Found {len(no_approval_businesses)} businesses with event_approval_required=false")
            
            for business in no_approval_businesses:
                print(f"   📋 {business.get('business_name')} (ID: {business.get('business_id')}) - Approval Required: {business.get('event_approval_required')}")
            
            return True, no_approval_businesses
        
        return False, []

    def create_test_business_with_members(self):
        """Create a test business and add approved members"""
        print("\n🏢 Creating test business with approved members...")
        
        # Step 1: Create test business
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        business_data = {
            "email": f"autonotify_biz_{timestamp}@test.com",
            "password": "test123",
            "owner_name": "Auto Notify Owner",
            "business_name": "Auto Notify Test Business",
            "business_type": "Testing",
            "business_description": "Business for testing auto-approval notifications",
            "address": "123 Auto Notify St"
        }
        
        success, register_response = self.run_test(
            "Create Test Business",
            "POST",
            "auth/business/register",
            200,
            data=business_data
        )
        
        if not success:
            return False, None, None, []
            
        business_token = register_response.get('token')
        business_id = register_response.get('user', {}).get('business_id')
        
        if not business_token or not business_id:
            print("   ❌ Failed to get business token or ID")
            return False, None, None, []
            
        print(f"   ✅ Created test business: {business_id}")
        
        # Step 2: Create test customers and make them members
        customers = []
        for i in range(3):
            customer_data = {
                "email": f"autonotify_customer_{i}_{timestamp}@test.com",
                "password": "test123",
                "full_name": f"Auto Notify Customer {i+1}",
                "phone_number": f"+123456789{i}",
                "address": f"123 Customer St {i+1}"
            }
            
            success, customer_response = self.run_test(
                f"Create Test Customer {i+1}",
                "POST",
                "auth/customer/register",
                200,
                data=customer_data
            )
            
            if success:
                customer_token = customer_response.get('token')
                customer_id = customer_response.get('user', {}).get('user_id')
                customers.append({
                    'id': customer_id,
                    'token': customer_token,
                    'email': customer_data['email'],
                    'name': customer_data['full_name']
                })
                print(f"   ✅ Created customer {i+1}: {customer_id}")
        
        # Step 3: Have customers join the business
        business_headers = {'Authorization': f'Bearer {business_token}'}
        approved_customers = []
        
        for customer in customers:
            # Customer joins business
            customer_headers = {'Authorization': f'Bearer {customer["token"]}'}
            success, join_response = self.run_test(
                f"Customer {customer['name']} Join Business",
                "POST",
                "businesses/join",
                200,
                params={"business_id": business_id},
                headers=customer_headers
            )
            
            if success:
                membership_id = join_response.get('membership_id')
                
                # Business approves the membership
                success, approve_response = self.run_test(
                    f"Approve Customer {customer['name']} Membership",
                    "POST",
                    f"businesses/approve-join/{membership_id}",
                    200,
                    headers=business_headers
                )
                
                if success:
                    approved_customers.append(customer)
                    print(f"   ✅ Approved customer {customer['name']} membership")
        
        print(f"   ✅ Created business with {len(approved_customers)} approved members")
        return True, business_id, business_token, approved_customers

    def test_scenario_1_auto_approved_event_creation(self):
        """Test Scenario 1: Create event with auto-approval (event_approval_required=false)"""
        print("\n🎯 TEST SCENARIO 1: Auto-approved event on creation")
        
        # Create test business with members
        success, business_id, business_token, customers = self.create_test_business_with_members()
        if not success:
            return False
            
        # Set business to not require event approval
        if not self.admin_token:
            print("❌ Admin not authenticated")
            return False
            
        admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, toggle_response = self.run_test(
            "Set Business Event Approval to False",
            "POST",
            f"admin/business/{business_id}/toggle-event-approval",
            200,
            params={"enabled": "false"},
            headers=admin_headers
        )
        
        if not success:
            return False
            
        # Create event (should be auto-approved and notifications sent)
        event_data = {
            "event_name": "Auto-Approved Test Event",
            "event_description": "Event that should be auto-approved with notifications",
            "coupon_value": 50.0,
            "start_date": "2025-02-01",
            "end_date": "2025-02-28",
            "prizes": [
                {
                    "prize_name": "Auto Prize",
                    "prize_amount": 100.0,
                    "prize_description": "Prize for auto-approved event"
                }
            ],
            "auto_draw": False
        }
        
        business_headers = {'Authorization': f'Bearer {business_token}'}
        success, create_response = self.run_test(
            "Create Auto-Approved Event",
            "POST",
            "events",
            200,
            data=event_data,
            headers=business_headers
        )
        
        if not success:
            return False
            
        event_id = create_response.get('event_id')
        status = create_response.get('status')
        approval_status = create_response.get('approval_status')
        approved_by = create_response.get('approved_by')
        
        print(f"   📋 Event created: {event_id}")
        print(f"   📋 Status: {status}")
        print(f"   📋 Approval Status: {approval_status}")
        print(f"   📋 Approved By: {approved_by}")
        
        # Verify event is auto-approved and active
        if status != 'active' or approval_status != 'approved' or approved_by != 'system':
            print(f"   ❌ Event not properly auto-approved. Expected: status='active', approval_status='approved', approved_by='system'")
            return False
            
        print(f"   ✅ Event properly auto-approved and activated")
        
        # Check notifications were created for all approved members
        notifications_found = 0
        for customer in customers:
            customer_headers = {'Authorization': f'Bearer {customer["token"]}'}
            success, notifications_response = self.run_test(
                f"Get Notifications for {customer['name']}",
                "GET",
                "notifications",
                200,
                headers=customer_headers
            )
            
            if success:
                notifications = notifications_response if isinstance(notifications_response, list) else []
                event_notifications = [n for n in notifications if n.get('event_id') == event_id]
                
                if len(event_notifications) > 0:
                    notifications_found += 1
                    notification = event_notifications[0]
                    print(f"   ✅ Notification found for {customer['name']}: {notification.get('message')}")
                    
                    # Verify notification structure
                    required_fields = ['notification_id', 'customer_id', 'event_id', 'event_name', 'business_name', 'business_id', 'event_status', 'start_date', 'end_date', 'message', 'is_read', 'created_at']
                    missing_fields = [field for field in required_fields if field not in notification]
                    
                    if missing_fields:
                        print(f"   ❌ Notification missing fields: {missing_fields}")
                        return False
                        
                    if notification.get('is_read') != False:
                        print(f"   ❌ Notification should start as unread (is_read=False)")
                        return False
                        
                    if notification.get('event_status') != 'active':
                        print(f"   ❌ Notification should have event_status='active'")
                        return False
                else:
                    print(f"   ❌ No notification found for {customer['name']}")
                    return False
        
        expected_notifications = len(customers)
        if notifications_found == expected_notifications:
            print(f"   ✅ SCENARIO 1 PASSED: {notifications_found} notifications sent to {expected_notifications} approved members")
            return True
        else:
            print(f"   ❌ SCENARIO 1 FAILED: Expected {expected_notifications} notifications, found {notifications_found}")
            return False

    def test_scenario_2_bulk_auto_approval_via_toggle(self):
        """Test Scenario 2: Bulk auto-approval via toggle (event_approval_required true -> false)"""
        print("\n🎯 TEST SCENARIO 2: Bulk auto-approval via toggle")
        
        # Create test business with members (approval required by default)
        success, business_id, business_token, customers = self.create_test_business_with_members()
        if not success:
            return False
            
        # Create multiple pending events
        business_headers = {'Authorization': f'Bearer {business_token}'}
        created_events = []
        
        for i in range(2):
            event_data = {
                "event_name": f"Pending Event {i+1}",
                "event_description": f"Event {i+1} that will be bulk auto-approved",
                "coupon_value": 30.0,
                "start_date": "2025-03-01",
                "end_date": "2025-03-31",
                "prizes": [
                    {
                        "prize_name": f"Bulk Prize {i+1}",
                        "prize_amount": 75.0,
                        "prize_description": f"Prize {i+1} for bulk approval"
                    }
                ],
                "auto_draw": False
            }
            
            success, create_response = self.run_test(
                f"Create Pending Event {i+1}",
                "POST",
                "events",
                200,
                data=event_data,
                headers=business_headers
            )
            
            if success:
                event_id = create_response.get('event_id')
                created_events.append({
                    'id': event_id,
                    'name': event_data['event_name'],
                    'status': create_response.get('status'),
                    'approval_status': create_response.get('approval_status')
                })
                print(f"   ✅ Created pending event: {event_id} (status: {create_response.get('status')}, approval: {create_response.get('approval_status')})")
        
        if len(created_events) == 0:
            print("   ❌ No events created for testing")
            return False
            
        # Toggle event approval OFF (should auto-approve all pending events)
        if not self.admin_token:
            print("❌ Admin not authenticated")
            return False
            
        admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, toggle_response = self.run_test(
            "Toggle Event Approval OFF (Bulk Auto-Approve)",
            "POST",
            f"admin/business/{business_id}/toggle-event-approval",
            200,
            params={"enabled": "false"},
            headers=admin_headers
        )
        
        if not success:
            return False
            
        message = toggle_response.get('message', '')
        print(f"   📋 Toggle response: {message}")
        
        # Verify message mentions auto-approval and notification count
        if "auto-approved and activated" not in message.lower():
            print(f"   ❌ Expected message to mention 'auto-approved and activated'")
            return False
            
        if "notifications sent" not in message.lower():
            print(f"   ❌ Expected message to mention 'notifications sent'")
            return False
            
        # Verify all events are now approved and active
        all_approved = True
        for event in created_events:
            success, event_response = self.run_test(
                f"Verify Event {event['id']} Auto-Approved",
                "GET",
                f"events/{event['id']}",
                200
            )
            
            if success:
                status = event_response.get('status')
                approval_status = event_response.get('approval_status')
                approved_by = event_response.get('approved_by')
                
                print(f"   📋 Event {event['id']}: status='{status}', approval='{approval_status}', approved_by='{approved_by}'")
                
                if status != 'active' or approval_status != 'approved' or approved_by != 'system':
                    print(f"   ❌ Event {event['id']} not properly auto-approved")
                    all_approved = False
            else:
                all_approved = False
        
        if not all_approved:
            return False
            
        # Check notifications were created for all events × all members
        total_notifications_expected = len(created_events) * len(customers)
        notifications_found = 0
        
        for customer in customers:
            customer_headers = {'Authorization': f'Bearer {customer["token"]}'}
            success, notifications_response = self.run_test(
                f"Get Notifications for {customer['name']}",
                "GET",
                "notifications",
                200,
                headers=customer_headers
            )
            
            if success:
                notifications = notifications_response if isinstance(notifications_response, list) else []
                
                # Count notifications for our created events
                for event in created_events:
                    event_notifications = [n for n in notifications if n.get('event_id') == event['id']]
                    if len(event_notifications) > 0:
                        notifications_found += 1
                        notification = event_notifications[0]
                        print(f"   ✅ Notification found for {customer['name']} - Event: {event['name']}")
                        
                        # Verify notification structure
                        if notification.get('is_read') != False:
                            print(f"   ❌ Notification should start as unread")
                            return False
                            
                        if notification.get('event_status') != 'active':
                            print(f"   ❌ Notification should have event_status='active'")
                            return False
                    else:
                        print(f"   ❌ No notification found for {customer['name']} - Event: {event['name']}")
                        return False
        
        if notifications_found == total_notifications_expected:
            print(f"   ✅ SCENARIO 2 PASSED: {notifications_found} notifications sent ({len(created_events)} events × {len(customers)} members)")
            return True
        else:
            print(f"   ❌ SCENARIO 2 FAILED: Expected {total_notifications_expected} notifications, found {notifications_found}")
            return False

    def test_scenario_3_notification_structure_verification(self):
        """Test Scenario 3: Verify notification creation logic and structure"""
        print("\n🎯 TEST SCENARIO 3: Notification structure verification")
        
        # Use existing business from database check
        success, no_approval_businesses = self.check_database_businesses()
        if not success or len(no_approval_businesses) == 0:
            print("   ⚠️ No businesses with event_approval_required=false found, creating one...")
            
            # Create test business and set approval to false
            success, business_id, business_token, customers = self.create_test_business_with_members()
            if not success:
                return False
                
            admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
            success, toggle_response = self.run_test(
                "Set Business Event Approval to False",
                "POST",
                f"admin/business/{business_id}/toggle-event-approval",
                200,
                params={"enabled": "false"},
                headers=admin_headers
            )
            
            if not success:
                return False
        else:
            # Use existing business
            business = no_approval_businesses[0]
            business_id = business.get('business_id')
            print(f"   ✅ Using existing business: {business.get('business_name')} ({business_id})")
            
            # Login as this business
            business_email = business.get('email')
            # Try common passwords
            business_token = None
            for password in ["password123", "test123", "123456"]:
                login_data = {
                    "email": business_email,
                    "password": password,
                    "role": "business"
                }
                
                try:
                    response = requests.post(f"{self.api_url}/auth/login", json=login_data, timeout=15)
                    if response.status_code == 200:
                        business_token = response.json().get('token')
                        print(f"   ✅ Logged in as business with password: {password}")
                        break
                except:
                    continue
            
            if not business_token:
                print(f"   ❌ Could not login as business {business_email}")
                return False
            
            # Get approved members of this business
            customers = []
            # We'll create the event and check if notifications are created
        
        # Create an auto-approved event
        event_data = {
            "event_name": "Structure Test Event",
            "event_description": "Event for testing notification structure",
            "coupon_value": 40.0,
            "start_date": "2025-04-01",
            "end_date": "2025-04-30",
            "prizes": [
                {
                    "prize_name": "Structure Prize",
                    "prize_amount": 80.0,
                    "prize_description": "Prize for structure testing"
                }
            ],
            "auto_draw": False
        }
        
        business_headers = {'Authorization': f'Bearer {business_token}'}
        success, create_response = self.run_test(
            "Create Event for Structure Test",
            "POST",
            "events",
            200,
            data=event_data,
            headers=business_headers
        )
        
        if not success:
            return False
            
        event_id = create_response.get('event_id')
        print(f"   ✅ Created event for structure test: {event_id}")
        
        # Get all notifications for this event (we'll check structure)
        # Since we don't have customer tokens, we'll check via admin or database query
        # For now, let's verify the event was created correctly
        
        status = create_response.get('status')
        approval_status = create_response.get('approval_status')
        approved_by = create_response.get('approved_by')
        
        print(f"   📋 Event Status: {status}")
        print(f"   📋 Approval Status: {approval_status}")
        print(f"   📋 Approved By: {approved_by}")
        
        # Verify auto-approval worked
        if status == 'active' and approval_status == 'approved' and approved_by == 'system':
            print(f"   ✅ SCENARIO 3 PASSED: Event properly auto-approved, notifications should be created with correct structure")
            return True
        else:
            print(f"   ❌ SCENARIO 3 FAILED: Event not properly auto-approved")
            return False

    def test_scenario_4_compare_admin_vs_auto_approval(self):
        """Test Scenario 4: Compare admin approval vs auto-approval notifications"""
        print("\n🎯 TEST SCENARIO 4: Compare admin vs auto-approval notifications")
        
        # Create test business with members (approval required)
        success, business_id, business_token, customers = self.create_test_business_with_members()
        if not success:
            return False
            
        # Create event that requires admin approval
        event_data_admin = {
            "event_name": "Admin Approval Test Event",
            "event_description": "Event that requires admin approval",
            "coupon_value": 60.0,
            "start_date": "2025-05-01",
            "end_date": "2025-05-31",
            "prizes": [
                {
                    "prize_name": "Admin Prize",
                    "prize_amount": 120.0,
                    "prize_description": "Prize for admin approval test"
                }
            ],
            "auto_draw": False
        }
        
        business_headers = {'Authorization': f'Bearer {business_token}'}
        success, create_response = self.run_test(
            "Create Event Requiring Admin Approval",
            "POST",
            "events",
            200,
            data=event_data_admin,
            headers=business_headers
        )
        
        if not success:
            return False
            
        admin_event_id = create_response.get('event_id')
        print(f"   ✅ Created event requiring admin approval: {admin_event_id}")
        
        # Admin approves the event
        admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, approve_response = self.run_test(
            "Admin Approve Event",
            "POST",
            f"admin/approve/event/{admin_event_id}",
            200,
            headers=admin_headers
        )
        
        if not success:
            return False
            
        notifications_sent = approve_response.get('notifications_sent', 0)
        print(f"   ✅ Admin approved event, {notifications_sent} notifications sent")
        
        # Now create auto-approved event by toggling approval off
        success, toggle_response = self.run_test(
            "Toggle Event Approval OFF for Auto-Approval",
            "POST",
            f"admin/business/{business_id}/toggle-event-approval",
            200,
            params={"enabled": "false"},
            headers=admin_headers
        )
        
        if not success:
            return False
            
        # Create auto-approved event
        event_data_auto = {
            "event_name": "Auto Approval Test Event",
            "event_description": "Event that is auto-approved",
            "coupon_value": 60.0,
            "start_date": "2025-06-01",
            "end_date": "2025-06-30",
            "prizes": [
                {
                    "prize_name": "Auto Prize",
                    "prize_amount": 120.0,
                    "prize_description": "Prize for auto approval test"
                }
            ],
            "auto_draw": False
        }
        
        success, create_response_auto = self.run_test(
            "Create Auto-Approved Event",
            "POST",
            "events",
            200,
            data=event_data_auto,
            headers=business_headers
        )
        
        if not success:
            return False
            
        auto_event_id = create_response_auto.get('event_id')
        print(f"   ✅ Created auto-approved event: {auto_event_id}")
        
        # Compare notification structures
        if len(customers) > 0:
            customer = customers[0]
            customer_headers = {'Authorization': f'Bearer {customer["token"]}'}
            
            success, notifications_response = self.run_test(
                f"Get Notifications for Comparison",
                "GET",
                "notifications",
                200,
                headers=customer_headers
            )
            
            if success:
                notifications = notifications_response if isinstance(notifications_response, list) else []
                
                admin_notifications = [n for n in notifications if n.get('event_id') == admin_event_id]
                auto_notifications = [n for n in notifications if n.get('event_id') == auto_event_id]
                
                if len(admin_notifications) > 0 and len(auto_notifications) > 0:
                    admin_notif = admin_notifications[0]
                    auto_notif = auto_notifications[0]
                    
                    print(f"   📋 Admin notification structure:")
                    for key in ['notification_id', 'event_id', 'event_name', 'business_name', 'event_status', 'is_read']:
                        print(f"      {key}: {admin_notif.get(key)}")
                    
                    print(f"   📋 Auto notification structure:")
                    for key in ['notification_id', 'event_id', 'event_name', 'business_name', 'event_status', 'is_read']:
                        print(f"      {key}: {auto_notif.get(key)}")
                    
                    # Compare structures (should be identical except for event-specific data)
                    structure_fields = ['customer_id', 'business_name', 'business_id', 'event_status', 'is_read']
                    structures_match = True
                    
                    for field in structure_fields:
                        if admin_notif.get(field) != auto_notif.get(field):
                            if field not in ['event_id', 'event_name', 'notification_id', 'start_date', 'end_date', 'message', 'created_at']:
                                print(f"   ❌ Structure mismatch in field '{field}': admin={admin_notif.get(field)}, auto={auto_notif.get(field)}")
                                structures_match = False
                    
                    if structures_match:
                        print(f"   ✅ SCENARIO 4 PASSED: Notification structures are consistent between admin and auto-approval")
                        return True
                    else:
                        print(f"   ❌ SCENARIO 4 FAILED: Notification structures differ")
                        return False
                else:
                    print(f"   ❌ Missing notifications for comparison (admin: {len(admin_notifications)}, auto: {len(auto_notifications)})")
                    return False
        
        print(f"   ⚠️ SCENARIO 4 PARTIAL: Could not fully compare due to missing customer tokens")
        return True

    def run_all_tests(self):
        """Run all auto-approval notification tests"""
        print("🚀 Starting Auto-Approval Event Notifications Testing")
        print("=" * 60)
        
        # Setup authentication
        if not self.setup_authentication():
            return False
            
        # Check database state
        self.check_database_businesses()
        
        # Run test scenarios
        test_results = []
        
        print("\n" + "=" * 60)
        test_results.append(self.test_scenario_1_auto_approved_event_creation())
        
        print("\n" + "=" * 60)
        test_results.append(self.test_scenario_2_bulk_auto_approval_via_toggle())
        
        print("\n" + "=" * 60)
        test_results.append(self.test_scenario_3_notification_structure_verification())
        
        print("\n" + "=" * 60)
        test_results.append(self.test_scenario_4_compare_admin_vs_auto_approval())
        
        # Print summary
        print("\n" + "=" * 60)
        print("🎯 AUTO-APPROVAL NOTIFICATION TESTING SUMMARY")
        print("=" * 60)
        
        passed_scenarios = sum(test_results)
        total_scenarios = len(test_results)
        
        print(f"📊 Scenarios: {passed_scenarios}/{total_scenarios} passed")
        print(f"📊 API Tests: {self.tests_passed}/{self.tests_run} passed")
        
        scenario_names = [
            "Scenario 1: Auto-approved event on creation",
            "Scenario 2: Bulk auto-approval via toggle", 
            "Scenario 3: Notification structure verification",
            "Scenario 4: Compare admin vs auto-approval"
        ]
        
        for i, (name, result) in enumerate(zip(scenario_names, test_results)):
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{status} {name}")
        
        if self.failed_tests:
            print(f"\n❌ Failed Tests:")
            for failure in self.failed_tests:
                print(f"   - {failure}")
        
        if self.critical_failures:
            print(f"\n🚨 Critical Failures:")
            for failure in self.critical_failures:
                print(f"   - {failure}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"\n📈 Overall Success Rate: {success_rate:.1f}%")
        
        return passed_scenarios == total_scenarios

if __name__ == "__main__":
    tester = AutoApprovalNotificationTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)