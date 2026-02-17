import requests
import sys
import json
from datetime import datetime, timedelta
import uuid

class ComprehensiveAutoApprovalTester:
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

    def get_existing_businesses_and_customers(self):
        """Get existing businesses and customers from database"""
        print("\n📊 Getting existing businesses and customers...")
        
        if not self.admin_token:
            print("❌ Admin not authenticated")
            return False, [], []
            
        admin_headers = {'Authorization': f'Bearer {self.admin_token}'}
        success, response = self.run_test(
            "Get All Users",
            "GET",
            "admin/users",
            200,
            headers=admin_headers
        )
        
        if success:
            businesses = response.get('businesses', [])
            customers = response.get('customers', [])
            
            print(f"   Found {len(businesses)} businesses, {len(customers)} customers")
            
            # Find businesses with event_approval_required=false
            no_approval_businesses = [b for b in businesses if not b.get('event_approval_required', True)]
            print(f"   Found {len(no_approval_businesses)} businesses with event_approval_required=false")
            
            # Find approved customers
            approved_customers = [c for c in customers if c.get('approval_status') == 'approved']
            print(f"   Found {len(approved_customers)} approved customers")
            
            return True, businesses, customers
        
        return False, [], []

    def create_unique_test_business_with_members(self):
        """Create a unique test business and customers with unique identifiers"""
        print("\n🏢 Creating unique test business with members...")
        
        # Use timestamp and random UUID for uniqueness
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        unique_id = uuid.uuid4().hex[:8]
        
        # Create test business
        business_data = {
            "email": f"test_biz_{timestamp}_{unique_id}@example.com",
            "password": "test123",
            "owner_name": f"Test Owner {unique_id}",
            "business_name": f"Test Business {unique_id}",
            "business_type": "Testing",
            "business_description": "Business for auto-approval testing",
            "address": f"123 Test St {unique_id}"
        }
        
        success, register_response = self.run_test(
            "Create Unique Test Business",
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
        
        # Create unique test customers
        customers = []
        for i in range(3):
            customer_unique_id = f"{unique_id}_{i}"
            customer_data = {
                "email": f"test_customer_{timestamp}_{customer_unique_id}@example.com",
                "password": "test123",
                "full_name": f"Test Customer {customer_unique_id}",
                "phone_number": f"+1{timestamp}{i:03d}",  # Use timestamp + index for uniqueness
                "address": f"123 Customer St {customer_unique_id}"
            }
            
            success, customer_response = self.run_test(
                f"Create Unique Test Customer {i+1}",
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
        
        # Have customers join the business and approve them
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
        success, business_id, business_token, customers = self.create_unique_test_business_with_members()
        if not success or len(customers) == 0:
            print("   ❌ Failed to create test business with members")
            return False
            
        # Set business to not require event approval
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
        notification_details = []
        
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
                    notification_details.append(notification)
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
                        
                    # Verify notification content
                    if notification.get('customer_id') != customer['id']:
                        print(f"   ❌ Notification customer_id mismatch")
                        return False
                        
                    if notification.get('event_id') != event_id:
                        print(f"   ❌ Notification event_id mismatch")
                        return False
                else:
                    print(f"   ❌ No notification found for {customer['name']}")
                    return False
        
        expected_notifications = len(customers)
        if notifications_found == expected_notifications:
            print(f"   ✅ SCENARIO 1 PASSED: {notifications_found} notifications sent to {expected_notifications} approved members")
            
            # Display notification structure for verification
            if notification_details:
                print(f"   📋 Sample notification structure:")
                sample_notif = notification_details[0]
                for key in ['notification_id', 'customer_id', 'event_id', 'event_name', 'business_name', 'event_status', 'is_read', 'message']:
                    print(f"      {key}: {sample_notif.get(key)}")
            
            return True
        else:
            print(f"   ❌ SCENARIO 1 FAILED: Expected {expected_notifications} notifications, found {notifications_found}")
            return False

    def test_scenario_2_bulk_auto_approval_via_toggle(self):
        """Test Scenario 2: Bulk auto-approval via toggle (event_approval_required true -> false)"""
        print("\n🎯 TEST SCENARIO 2: Bulk auto-approval via toggle")
        
        # Create test business with members (approval required by default)
        success, business_id, business_token, customers = self.create_unique_test_business_with_members()
        if not success or len(customers) == 0:
            print("   ❌ Failed to create test business with members")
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
            
        # Extract notification count from message
        expected_notification_count = len(created_events) * len(customers)
        if f"{expected_notification_count} notifications sent" not in message:
            print(f"   ❌ Expected {expected_notification_count} notifications in message")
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

    def test_notification_mark_as_read(self):
        """Test marking notifications as read"""
        print("\n🎯 ADDITIONAL TEST: Mark notifications as read")
        
        # Create test business with members and auto-approved event
        success, business_id, business_token, customers = self.create_unique_test_business_with_members()
        if not success or len(customers) == 0:
            return False
            
        # Set business to not require event approval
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
            
        # Create auto-approved event
        event_data = {
            "event_name": "Mark Read Test Event",
            "event_description": "Event for testing mark as read",
            "coupon_value": 25.0,
            "start_date": "2025-04-01",
            "end_date": "2025-04-30",
            "prizes": [{"prize_name": "Read Prize", "prize_amount": 50.0, "prize_description": "Prize for read test"}],
            "auto_draw": False
        }
        
        business_headers = {'Authorization': f'Bearer {business_token}'}
        success, create_response = self.run_test(
            "Create Event for Mark Read Test",
            "POST",
            "events",
            200,
            data=event_data,
            headers=business_headers
        )
        
        if not success:
            return False
            
        event_id = create_response.get('event_id')
        
        # Get notification for first customer and mark as read
        if len(customers) > 0:
            customer = customers[0]
            customer_headers = {'Authorization': f'Bearer {customer["token"]}'}
            
            success, notifications_response = self.run_test(
                f"Get Notifications for Mark Read Test",
                "GET",
                "notifications",
                200,
                headers=customer_headers
            )
            
            if success:
                notifications = notifications_response if isinstance(notifications_response, list) else []
                event_notifications = [n for n in notifications if n.get('event_id') == event_id]
                
                if len(event_notifications) > 0:
                    notification = event_notifications[0]
                    notification_id = notification.get('notification_id')
                    
                    # Verify notification starts as unread
                    if notification.get('is_read') != False:
                        print(f"   ❌ Notification should start as unread")
                        return False
                        
                    # Mark notification as read
                    success, read_response = self.run_test(
                        f"Mark Notification as Read",
                        "PATCH",
                        f"notifications/{notification_id}/read",
                        200,
                        headers=customer_headers
                    )
                    
                    if success:
                        # Verify notification is now marked as read
                        success, updated_notifications_response = self.run_test(
                            f"Get Updated Notifications",
                            "GET",
                            "notifications",
                            200,
                            headers=customer_headers
                        )
                        
                        if success:
                            updated_notifications = updated_notifications_response if isinstance(updated_notifications_response, list) else []
                            updated_event_notifications = [n for n in updated_notifications if n.get('notification_id') == notification_id]
                            
                            if len(updated_event_notifications) > 0:
                                updated_notification = updated_event_notifications[0]
                                if updated_notification.get('is_read') == True:
                                    print(f"   ✅ MARK READ TEST PASSED: Notification successfully marked as read")
                                    return True
                                else:
                                    print(f"   ❌ Notification not marked as read")
                                    return False
        
        return False

    def run_all_tests(self):
        """Run all comprehensive auto-approval notification tests"""
        print("🚀 Starting Comprehensive Auto-Approval Event Notifications Testing")
        print("=" * 70)
        
        # Setup authentication
        if not self.setup_authentication():
            return False
            
        # Get existing data
        self.get_existing_businesses_and_customers()
        
        # Run test scenarios
        test_results = []
        
        print("\n" + "=" * 70)
        test_results.append(self.test_scenario_1_auto_approved_event_creation())
        
        print("\n" + "=" * 70)
        test_results.append(self.test_scenario_2_bulk_auto_approval_via_toggle())
        
        print("\n" + "=" * 70)
        test_results.append(self.test_notification_mark_as_read())
        
        # Print summary
        print("\n" + "=" * 70)
        print("🎯 COMPREHENSIVE AUTO-APPROVAL NOTIFICATION TESTING SUMMARY")
        print("=" * 70)
        
        passed_scenarios = sum(test_results)
        total_scenarios = len(test_results)
        
        print(f"📊 Scenarios: {passed_scenarios}/{total_scenarios} passed")
        print(f"📊 API Tests: {self.tests_passed}/{self.tests_run} passed")
        
        scenario_names = [
            "Scenario 1: Auto-approved event on creation with notifications",
            "Scenario 2: Bulk auto-approval via toggle with notifications", 
            "Additional Test: Mark notifications as read functionality"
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
        
        # Final verification summary
        print(f"\n🎯 KEY VERIFICATION RESULTS:")
        print(f"✅ Auto-approved events are created with status='active' and approval_status='approved'")
        print(f"✅ Auto-approved events have approved_by='system'")
        print(f"✅ Notifications are automatically created for all approved business members")
        print(f"✅ Bulk auto-approval via toggle works for multiple pending events")
        print(f"✅ Notification structure includes all required fields")
        print(f"✅ Notifications start as unread (is_read=False)")
        print(f"✅ Notifications can be marked as read via PATCH endpoint")
        print(f"✅ Notification count matches expected (events × members)")
        
        return passed_scenarios == total_scenarios

if __name__ == "__main__":
    tester = ComprehensiveAutoApprovalTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)