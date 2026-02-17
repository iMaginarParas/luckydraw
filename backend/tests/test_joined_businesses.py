"""
Test suite for Joined Businesses feature - Customer Dashboard
Tests:
1. GET /api/customers/my-businesses - List joined businesses with details
2. GET /api/events/active - Active events with business_id filter and membership status
3. POST /api/events/join?event_id=xxx - Join event endpoint
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
BUSINESS_EMAIL = "biztest_1771350637@test.com"
BUSINESS_PASSWORD = "TestPass123!"
TEST_CUSTOMER_EMAIL = f"test_customer_{int(time.time())}@test.com"
TEST_CUSTOMER_PASSWORD = "TestPass123!"


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def business_token(api_client):
    """Get business authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": BUSINESS_EMAIL,
        "password": BUSINESS_PASSWORD,
        "role": "business"
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip(f"Business authentication failed: {response.status_code}")


@pytest.fixture(scope="module")
def business_data(api_client, business_token):
    """Get business details"""
    response = api_client.get(f"{BASE_URL}/api/auth/me", headers={
        "Authorization": f"Bearer {business_token}"
    })
    if response.status_code == 200:
        return response.json()
    pytest.skip("Could not get business details")


@pytest.fixture(scope="module")
def registered_customer(api_client):
    """Register a test customer"""
    response = api_client.post(f"{BASE_URL}/api/auth/customer/register", json={
        "email": TEST_CUSTOMER_EMAIL,
        "password": TEST_CUSTOMER_PASSWORD,
        "full_name": "Test Customer JoinedBusiness",
        "phone_number": f"+1555{int(time.time()) % 10000000:07d}",
        "address": "123 Test Street"
    })
    if response.status_code == 200:
        data = response.json()
        return {
            "user_id": data["user"]["user_id"],
            "token": data["token"],
            "email": TEST_CUSTOMER_EMAIL
        }
    # If customer exists, try to login
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_CUSTOMER_EMAIL,
        "password": TEST_CUSTOMER_PASSWORD,
        "role": "customer"
    })
    if response.status_code == 200:
        data = response.json()
        return {
            "user_id": data["user"]["user_id"],
            "token": data["token"],
            "email": TEST_CUSTOMER_EMAIL
        }
    pytest.skip(f"Could not register or login test customer: {response.status_code} - {response.text}")


class TestActiveEventsAPI:
    """Test /api/events/active endpoint"""
    
    def test_get_active_events_public(self, api_client):
        """Test getting active events without authentication (public access)"""
        response = api_client.get(f"{BASE_URL}/api/events/active")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        events = response.json()
        assert isinstance(events, list), "Response should be a list"
        print(f"Found {len(events)} active public events")
        
        # Check event structure if events exist
        if events:
            event = events[0]
            assert "event_id" in event, "Event should have event_id"
            assert "event_name" in event, "Event should have event_name"
            assert "business_id" in event, "Event should have business_id"
            assert "status" in event, "Event should have status"
    
    def test_get_active_events_with_business_filter(self, api_client, business_data):
        """Test filtering active events by business_id"""
        business_id = business_data.get("business_id")
        if not business_id:
            pytest.skip("No business_id available")
        
        response = api_client.get(f"{BASE_URL}/api/events/active", params={"business_id": business_id})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        events = response.json()
        assert isinstance(events, list), "Response should be a list"
        print(f"Found {len(events)} events for business {business_id}")
        
        # All events should belong to this business
        for event in events:
            assert event.get("business_id") == business_id, f"Event {event['event_id']} should belong to business {business_id}"
    
    def test_get_active_events_with_auth_includes_membership_status(self, api_client, registered_customer):
        """Test that authenticated users get membership_status in response"""
        customer_token = registered_customer["token"]
        
        response = api_client.get(f"{BASE_URL}/api/events/active", headers={
            "Authorization": f"Bearer {customer_token}"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        events = response.json()
        print(f"Found {len(events)} events for authenticated user")
        
        # All events should have membership_status
        for event in events:
            assert "membership_status" in event, f"Event {event['event_id']} should have membership_status"
            assert event["membership_status"] in ["not_joined", "pending", "approved", "joined"], \
                f"Unexpected membership_status: {event['membership_status']}"


class TestCustomerMyBusinessesAPI:
    """Test /api/customers/my-businesses endpoint"""
    
    def test_get_my_businesses_requires_auth(self, api_client):
        """Test that endpoint requires authentication"""
        response = api_client.get(f"{BASE_URL}/api/customers/my-businesses")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
    
    def test_get_my_businesses_returns_list(self, api_client, registered_customer):
        """Test getting joined businesses returns a list"""
        customer_token = registered_customer["token"]
        
        response = api_client.get(f"{BASE_URL}/api/customers/my-businesses", headers={
            "Authorization": f"Bearer {customer_token}"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        businesses = response.json()
        assert isinstance(businesses, list), "Response should be a list"
        print(f"Customer has joined {len(businesses)} businesses")
        
        # Check structure if businesses exist
        for business in businesses:
            assert "business_id" in business, "Business should have business_id"
            assert "business_name" in business, "Business should have business_name"
            assert "membership_status" in business, "Business should have membership_status"
            assert business["membership_status"] in ["approved", "pending"], \
                f"Unexpected status: {business['membership_status']}"


class TestJoinEventAPI:
    """Test /api/events/join endpoint"""
    
    def test_join_event_requires_auth(self, api_client):
        """Test that endpoint requires authentication"""
        response = api_client.post(f"{BASE_URL}/api/events/join", params={"event_id": "TEST-123"})
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
    
    def test_join_event_validates_event_id(self, api_client, registered_customer):
        """Test that invalid event_id returns 404"""
        customer_token = registered_customer["token"]
        
        response = api_client.post(f"{BASE_URL}/api/events/join", 
            params={"event_id": "INVALID-EVENT-123"},
            headers={"Authorization": f"Bearer {customer_token}"}
        )
        # Could be 404 (event not found) or 403 (customer not approved)
        assert response.status_code in [404, 403], f"Expected 404/403, got {response.status_code}"


class TestEndToEndFlow:
    """End-to-end test: Customer joins business, views details, sees events"""
    
    def test_customer_join_business_flow(self, api_client, business_data, registered_customer):
        """Test full flow: join business -> view joined businesses -> see details"""
        customer_token = registered_customer["token"]
        business_id = business_data.get("business_id")
        
        # Step 1: Try to join the business
        response = api_client.post(f"{BASE_URL}/api/businesses/join", 
            params={"business_id": business_id},
            headers={"Authorization": f"Bearer {customer_token}"}
        )
        # Can be 200 (success), 400 (already member/pending), or 403 (not approved customer)
        print(f"Join business response: {response.status_code} - {response.text}")
        
        # Step 2: Check joined businesses list
        response = api_client.get(f"{BASE_URL}/api/customers/my-businesses", headers={
            "Authorization": f"Bearer {customer_token}"
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        businesses = response.json()
        print(f"Customer has joined {len(businesses)} businesses")
        
        # Step 3: Check active events for the business
        response = api_client.get(f"{BASE_URL}/api/events/active", 
            params={"business_id": business_id},
            headers={"Authorization": f"Bearer {customer_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        events = response.json()
        print(f"Business {business_id} has {len(events)} active events")
        
        # Check that membership_status is included
        for event in events:
            assert "membership_status" in event, "Events should include membership_status for authenticated users"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
