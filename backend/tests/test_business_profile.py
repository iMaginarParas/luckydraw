"""
Backend tests for Business Profile Edit Feature
Tests: Profile fields (address, phone, support_email, social media URLs)
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Module-level session to reuse auth
_session_data = {}

def get_business_session():
    """Get or create business session"""
    if 'token' not in _session_data:
        timestamp = int(time.time())
        register_response = requests.post(
            f"{BASE_URL}/api/auth/business/register",
            json={
                "email": f"test_profile_{timestamp}@test.com",
                "password": "Test123!",
                "owner_name": f"Test Owner {timestamp}",
                "business_name": f"Test Business {timestamp}",
                "business_type": "Retail"
            }
        )
        if register_response.status_code == 200:
            data = register_response.json()
            _session_data['token'] = data.get('token')
            _session_data['business_id'] = data.get('user', {}).get('business_id')
    return _session_data

class TestBusinessProfileFeature:
    """Test suite for Business Profile Edit feature"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get auth headers"""
        session = get_business_session()
        if 'token' not in session:
            pytest.skip("Failed to create test session")
        self.token = session['token']
        self.business_id = session['business_id']
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def test_initial_profile_has_null_fields(self):
        """Test that new business profile has null values for new fields"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers=self.headers
        )
        assert response.status_code == 200, f"GET /api/auth/me failed: {response.text}"
        
        data = response.json()
        # Verify new fields exist and are null initially
        assert data.get('business_address') is None, "business_address should be null initially"
        assert data.get('support_email') is None, "support_email should be null initially"
        assert data.get('facebook_url') is None, "facebook_url should be null initially"
        assert data.get('instagram_url') is None, "instagram_url should be null initially"
        assert data.get('linkedin_url') is None, "linkedin_url should be null initially"
        assert data.get('youtube_url') is None, "youtube_url should be null initially"
        print("PASS: Initial profile has null values for all new fields")
    
    def test_update_business_address(self):
        """Test updating business address field"""
        update_data = {"business_address": "123 Test St, Suite 100, TestCity, TS 12345"}
        
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200, f"PUT /api/business/profile failed: {response.text}"
        
        # Verify via GET
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        assert verify_response.status_code == 200
        
        data = verify_response.json()
        assert data.get('business_address') == update_data['business_address']
        print("PASS: Business address updated and persisted correctly")
    
    def test_update_phone_number_with_country_code(self):
        """Test updating phone number with country code"""
        update_data = {"phone_number": "+1 555-123-4567"}
        
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200, f"PUT /api/business/profile failed: {response.text}"
        
        # Verify via GET
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        data = verify_response.json()
        assert data.get('phone_number') == update_data['phone_number']
        print("PASS: Phone number with country code updated correctly")
    
    def test_update_support_email(self):
        """Test updating support email field"""
        update_data = {"support_email": "support@testbiz.com"}
        
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200
        
        # Verify via GET
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        data = verify_response.json()
        assert data.get('support_email') == update_data['support_email']
        print("PASS: Support email updated correctly")
    
    def test_update_all_social_media_urls(self):
        """Test updating all social media URLs at once"""
        update_data = {
            "facebook_url": "https://facebook.com/mybusiness",
            "instagram_url": "https://instagram.com/mybusiness",
            "linkedin_url": "https://linkedin.com/company/mybusiness",
            "youtube_url": "https://youtube.com/@mybusiness"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200
        
        # Verify via GET
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        data = verify_response.json()
        
        assert data.get('facebook_url') == update_data['facebook_url']
        assert data.get('instagram_url') == update_data['instagram_url']
        assert data.get('linkedin_url') == update_data['linkedin_url']
        assert data.get('youtube_url') == update_data['youtube_url']
        print("PASS: All social media URLs updated correctly")
    
    def test_update_all_profile_fields_together(self):
        """Test updating all 7 new fields in a single request"""
        update_data = {
            "business_address": "456 Complete St, Floor 5, AllCity, AC 67890",
            "phone_number": "+44 20 7123 4567",
            "support_email": "help@complete.com",
            "facebook_url": "https://facebook.com/complete",
            "instagram_url": "https://instagram.com/complete",
            "linkedin_url": "https://linkedin.com/company/complete",
            "youtube_url": "https://youtube.com/@complete"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=update_data
        )
        assert response.status_code == 200
        
        # Verify all fields via GET
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        data = verify_response.json()
        
        for field, value in update_data.items():
            assert data.get(field) == value, f"{field} mismatch: expected {value}, got {data.get(field)}"
        
        print("PASS: All 7 profile fields updated and verified in single request")
    
    def test_clear_fields_with_empty_values(self):
        """Test that fields can be cleared by sending empty strings"""
        # First set values
        requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json={"support_email": "test@test.com", "facebook_url": "https://fb.com/test"}
        )
        
        # Now clear them
        clear_data = {"support_email": "", "facebook_url": ""}
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json=clear_data
        )
        assert response.status_code == 200
        
        # Verify
        verify_response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        data = verify_response.json()
        assert data.get('support_email') == ""
        assert data.get('facebook_url') == ""
        print("PASS: Fields can be cleared with empty strings")
    
    def test_unauthorized_access_fails(self):
        """Test that profile update without auth fails"""
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers={"Content-Type": "application/json"},
            json={"business_address": "Test"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Unauthorized access correctly rejected")
    
    def test_customer_cannot_update_business_profile(self):
        """Test that customer users cannot update business profile"""
        # Register a customer
        timestamp = int(time.time())
        customer_response = requests.post(
            f"{BASE_URL}/api/auth/customer/register",
            json={
                "email": f"test_customer_{timestamp}@test.com",
                "password": "Test123!",
                "full_name": "Test Customer",
                "phone_number": f"+1555{timestamp % 10000000:07d}"
            }
        )
        
        if customer_response.status_code == 200:
            customer_token = customer_response.json().get('token')
            customer_headers = {
                "Authorization": f"Bearer {customer_token}",
                "Content-Type": "application/json"
            }
            
            response = requests.put(
                f"{BASE_URL}/api/business/profile",
                headers=customer_headers,
                json={"business_address": "Test"}
            )
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            print("PASS: Customer correctly rejected from business profile update")
        else:
            pytest.skip("Could not create customer for test")
    
    def test_empty_request_body_fails(self):
        """Test that empty request body returns 400"""
        response = requests.put(
            f"{BASE_URL}/api/business/profile",
            headers=self.headers,
            json={}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        print("PASS: Empty request body correctly rejected with 400")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
