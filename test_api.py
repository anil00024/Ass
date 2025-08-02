# test_api.py - Simple API testing script
import requests
import json

BASE_URL = 'http://localhost:5000'

def test_api():
    """Test all API endpoints"""
    
    print("🧪 Testing User Management API")
    print("=" * 50)
    
    # Test 1: Health Check
    print("\n1. Testing Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 2: Get All Users
    print("\n2. Testing Get All Users...")
    try:
        response = requests.get(f"{BASE_URL}/users")
        print(f"   Status: {response.status_code}")
        data = response.json()
        print(f"   Found {data['count']} users")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 3: Get Specific User
    print("\n3. Testing Get Specific User...")
    try:
        response = requests.get(f"{BASE_URL}/user/1")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            user = response.json()
            print(f"   User: {user['name']} ({user['email']})")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 4: Create New User
    print("\n4. Testing Create New User...")
    new_user = {
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpass123"
    }
    try:
        response = requests.post(
            f"{BASE_URL}/users",
            json=new_user,
            headers={'Content-Type': 'application/json'}
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 201:
            created_user = response.json()
            print(f"   Created: {created_user['user']['name']}")
            new_user_id = created_user['user']['id']
        else:
            print(f"   Error: {response.json()}")
            new_user_id = None
    except Exception as e:
        print(f"   Error: {e}")
        new_user_id = None
    
    # Test 5: Update User
    if new_user_id:
        print("\n5. Testing Update User...")
        update_data = {
            "name": "Updated Test User"
        }
        try:
            response = requests.put(
                f"{BASE_URL}/user/{new_user_id}",
                json=update_data,
                headers={'Content-Type': 'application/json'}
            )
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                updated_user = response.json()
                print(f"   Updated: {updated_user['user']['name']}")
        except Exception as e:
            print(f"   Error: {e}")
    
    # Test 6: Search Users
    print("\n6. Testing Search Users...")
    try:
        response = requests.get(f"{BASE_URL}/search?name=john")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Found {data['count']} users matching 'john'")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 7: Login
    print("\n7. Testing User Login...")
    login_data = {
        "email": "john@example.com",
        "password": "password123"
    }
    try:
        response = requests.post(
            f"{BASE_URL}/login",
            json=login_data,
            headers={'Content-Type': 'application/json'}
        )
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            login_response = response.json()
            print(f"   Login successful for: {login_response['user']['name']}")
        else:
            print(f"   Error: {response.json()}")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 8: Delete User (if created)
    if new_user_id:
        print("\n8. Testing Delete User...")
        try:
            response = requests.delete(f"{BASE_URL}/user/{new_user_id}")
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                print("   User deleted successfully")
        except Exception as e:
            print(f"   Error: {e}")
    
    # Test 9: Error Handling - Invalid User
    print("\n9. Testing Error Handling...")
    try:
        response = requests.get(f"{BASE_URL}/user/999")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n" + "=" * 50)
    print("✅ API Testing Complete!")

if __name__ == '__main__':
    test_api()