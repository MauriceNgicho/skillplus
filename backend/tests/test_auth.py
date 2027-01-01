import pytest

from app.extensions import db
from app.models.user import User


@pytest.mark.auth # Label for authentication-related tests
class TestRegistration:
    """Public employee self-registration is disabled."""

    def test_register_is_disabled(self, client, company):
        data = {
            'subdomain': company.subdomain,
            'email': 'newuser@testco.com',
            'password': 'password123',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'employee'
        }

        response = client.post('/api/auth/register', json=data)

        assert response.status_code == 403
        assert response.json['code'] == 'self_registration_disabled'
        assert 'disabled' in response.json['error'].lower()

        user = User.query.filter_by(email='newuser@testco.com').first()
        assert user is None


@pytest.mark.auth
class TestLogin:
    """Test user login endpoint."""
    
    def test_login_success(self, client, employee_user):
        """Test successful login."""
        data = {
            'email': 'employee@testco.com',
            'password': 'employee123'
        }
        
        response = client.post('/api/auth/login', json=data)
        
        assert response.status_code == 200
        assert 'access_token' in response.json
        assert 'refresh_token' in response.json
        assert 'user' in response.json
        assert response.json['user']['email'] == 'employee@testco.com'
    
    def test_login_invalid_email(self, client):
        """Test login with non-existent email fails."""
        data = {
            'email': 'nonexistent@test.com',
            'password': 'password123'
        }
        
        response = client.post('/api/auth/login', json=data)
        
        assert response.status_code == 401
        assert 'error' in response.json
    
    def test_login_wrong_password(self, client, employee_user):
        """Test login with wrong password fails."""
        data = {
            'email': 'employee@testco.com',
            'password': 'wrongpassword'
        }
        
        response = client.post('/api/auth/login', json=data)
        
        assert response.status_code == 401
    
    def test_login_inactive_user(self, client, inactive_user):
        """Test login with inactive user fails."""
        data = {
            'email': 'inactive@testco.com',
            'password': 'inactive123'
        }
        
        response = client.post('/api/auth/login', json=data)
        
        assert response.status_code == 403
        assert 'inactive' in response.json['error'].lower()
    
    def test_login_missing_credentials(self, client):
        """Test login with missing credentials fails."""
        response = client.post('/api/auth/login', json={})
        
        assert response.status_code == 400


@pytest.mark.auth
class TestProtectedRoutes:
    """Test JWT authentication on protected routes."""
    
    def test_access_without_token(self, client):
        """Test accessing protected route without token fails."""
        response = client.get('/api/courses')
        
        assert response.status_code == 401
    
    def test_access_with_valid_token(self, client, employee_token):
        """Test accessing protected route with valid token succeeds."""
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.get('/api/courses', headers=headers)
        
        assert response.status_code == 200
    
    def test_access_with_invalid_token(self, client):
        """Test accessing protected route with invalid token fails."""
        headers = {'Authorization': 'Bearer invalid_token_here'}
        response = client.get('/api/courses', headers=headers)
        
        assert response.status_code == 422
    
    def test_me_endpoint(self, client, employee_token, employee_user):
        """Test /me endpoint returns current user."""
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.get('/api/auth/me', headers=headers)
        
        assert response.status_code == 200
        assert response.json['email'] == 'employee@testco.com'
        assert response.json['role'] == 'employee'


@pytest.mark.auth
class TestTokenRefresh:
    """Test token refresh functionality."""
    
    def test_refresh_token_success(self, client, employee_user):
        """Test refreshing access token with valid refresh token."""
        # First login to get refresh token
        login_response = client.post(
            '/api/auth/login',
            json={'email': 'employee@testco.com', 'password': 'employee123'}
        )
        refresh_token = login_response.json['refresh_token']
        
        # Use refresh token to get new access token
        headers = {'Authorization': f'Bearer {refresh_token}'}
        response = client.post('/api/auth/refresh', headers=headers)
        
        assert response.status_code == 200
        assert 'access_token' in response.json
    
    def test_refresh_with_access_token_fails(self, client, employee_token):
        """Test that access token cannot be used for refresh."""
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.post('/api/auth/refresh', headers=headers)
        
        # Should fail because we're using access token not refresh token
        assert response.status_code == 422


@pytest.mark.auth
class TestPasswordManagement:
    """Test the change-password endpoint."""

    def test_change_password_and_login_with_new_password(self, client, employee_token):
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.post('/api/auth/change-password', headers=headers, json={
            'current_password': 'employee123',
            'new_password': 'newemployee123',
        })

        assert response.status_code == 200

        login = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'newemployee123',
        })
        assert login.status_code == 200

    def test_change_password_with_wrong_current_password(self, client, employee_token):
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.post('/api/auth/change-password', headers=headers, json={
            'current_password': 'wrongpassword',
            'new_password': 'newemployee123',
        })

        assert response.status_code == 401
        assert 'incorrect' in response.json['error'].lower()

    def test_new_password_must_differ(self, client, employee_token):
        headers = {'Authorization': f'Bearer {employee_token}'}
        response = client.post('/api/auth/change-password', headers=headers, json={
            'current_password': 'employee123',
            'new_password': 'employee123',
        })

        assert response.status_code == 400
        assert 'new_password' in response.json['error'].lower()


@pytest.mark.auth
class TestCheckEmail:
    """Test company-scoped email availability checks."""

    def test_existing_email(self, client, company, employee_user):
        response = client.post('/api/auth/check-email', json={
            'subdomain': company.subdomain,
            'email': employee_user.email,
        })

        assert response.status_code == 200
        assert response.json['exists'] is True
        assert response.json['company_found'] is True

    def test_email_in_another_company_is_available(self, client, another_company, employee_user):
        response = client.post('/api/auth/check-email', json={
            'subdomain': another_company.subdomain,
            'email': employee_user.email,
        })

        assert response.status_code == 200
        assert response.json['exists'] is False

    def test_unknown_subdomain_reports_not_found(self, client):
        response = client.post('/api/auth/check-email', json={
            'subdomain': 'missing',
            'email': 'nobody@example.com',
        })

        assert response.status_code == 200
        assert response.json['exists'] is False
        assert response.json['company_found'] is False


@pytest.mark.auth
class TestHybridLoginScoping:
    """Email-only login works until an email is shared across companies."""

    @staticmethod
    def create_duplicate_user(company, email, password):
        user = User(
            company_id=company.id,
            email=email,
            first_name='Duplicate',
            last_name='Email',
            role='employee',
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def test_duplicate_email_requires_company_identifier(
        self, client, company, another_company, employee_user
    ):
        self.create_duplicate_user(
            another_company, 'employee@testco.com', 'otherpass123'
        )

        response = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
        })

        assert response.status_code == 400
        assert response.json['code'] == 'ambiguous_email'
        assert 'company identifier' in response.json['error'].lower()

    def test_company_id_scope_resolves_duplicate_email(
        self, client, company, another_company, employee_user
    ):
        self.create_duplicate_user(
            another_company, 'employee@testco.com', 'otherpass123'
        )

        response = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
            'company_id': company.id,
        })

        assert response.status_code == 200
        assert response.json['user']['company_id'] == company.id

    def test_subdomain_scope_resolves_duplicate_email(
        self, client, company, another_company, employee_user
    ):
        self.create_duplicate_user(
            another_company, 'employee@testco.com', 'otherpass123'
        )

        response = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
            'subdomain': company.subdomain.upper(),
        })

        assert response.status_code == 200
        assert response.json['user']['company_id'] == company.id

    def test_wrong_company_scope_fails(
        self, client, company, another_company, employee_user
    ):
        self.create_duplicate_user(
            another_company, 'employee@testco.com', 'otherpass123'
        )

        response = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
            'company_id': another_company.id,
        })

        assert response.status_code == 401
        assert 'invalid' in response.json['error'].lower()


@pytest.mark.auth
class TestTokenRevocation:
    """Logout invalidates every token issued before it."""

    @staticmethod
    def login(client):
        return client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
        }).json

    def test_logout_revokes_access_and_refresh_tokens(self, client, employee_user):
        tokens = self.login(client)
        access_headers = {'Authorization': f"Bearer {tokens['access_token']}"}
        refresh_headers = {'Authorization': f"Bearer {tokens['refresh_token']}"}

        logout = client.post('/api/auth/logout', headers=access_headers)
        assert logout.status_code == 200

        me = client.get('/api/auth/me', headers=access_headers)
        assert me.status_code == 401
        assert me.json['code'] == 'token_revoked'

        refresh = client.post('/api/auth/refresh', headers=refresh_headers)
        assert refresh.status_code == 401
        assert refresh.json['code'] == 'token_revoked'

    def test_fresh_login_after_logout_still_works(self, client, employee_user):
        tokens = self.login(client)
        access_headers = {'Authorization': f"Bearer {tokens['access_token']}"}
        client.post('/api/auth/logout', headers=access_headers)

        new_tokens = self.login(client)
        new_headers = {'Authorization': f"Bearer {new_tokens['access_token']}"}
        me = client.get('/api/auth/me', headers=new_headers)

        assert me.status_code == 200
        assert me.json['email'] == employee_user.email


@pytest.mark.auth
class TestCompanyRegistration:
    """Public company signup creates a tenant and its first admin."""

    def test_register_company_success(self, client):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Acme Inc',
            'subdomain': 'acme',
            'admin_email': 'owner@acme.com',
            'admin_password': 'password123',
            'admin_first_name': 'Acme',
            'admin_last_name': 'Owner',
        })

        assert response.status_code == 201
        assert response.json['company']['subdomain'] == 'acme'
        assert response.json['user']['role'] == 'admin'
        assert response.json['user']['email'] == 'owner@acme.com'
        assert response.json['active_tenant_id'] == response.json['company']['id']
        assert response.json['must_change_password'] is False
        assert 'access_token' in response.json
        assert 'refresh_token' in response.json

        me = client.get('/api/auth/me', headers={
            'Authorization': f"Bearer {response.json['access_token']}"
        })
        assert me.status_code == 200
        assert me.json['role'] == 'admin'
        assert me.json['company_id'] == response.json['company']['id']

    def test_register_company_duplicate_subdomain(self, client, company):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Other',
            'subdomain': company.subdomain,
            'admin_email': 'owner@other.com',
            'admin_password': 'password123',
            'admin_first_name': 'Other',
            'admin_last_name': 'Owner',
        })

        assert response.status_code == 400
        assert 'subdomain' in response.json['error'].lower()

    def test_register_company_missing_fields(self, client):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Acme Inc',
            'subdomain': 'acme',
        })
        assert response.status_code == 400

    def test_register_company_with_selected_plan(self, client):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Growth Co',
            'subdomain': 'growthco',
            'admin_email': 'owner@growthco.com',
            'admin_password': 'password123',
            'admin_first_name': 'Growth',
            'admin_last_name': 'Owner',
            'subscription_plan': 'pro',
        })

        assert response.status_code == 201
        assert response.json['company']['subscription_plan'] == 'pro'
        assert response.json['company']['max_users'] == 100

    def test_register_company_defaults_to_basic_plan(self, client):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Starter Co',
            'subdomain': 'starterco',
            'admin_email': 'owner@starterco.com',
            'admin_password': 'password123',
            'admin_first_name': 'Starter',
            'admin_last_name': 'Owner',
        })

        assert response.status_code == 201
        assert response.json['company']['subscription_plan'] == 'basic'
        assert response.json['company']['max_users'] == 20

    def test_register_company_rejects_invalid_plan(self, client):
        response = client.post('/api/auth/register-company', json={
            'company_name': 'Invalid Co',
            'subdomain': 'invalidco',
            'admin_email': 'owner@invalidco.com',
            'admin_password': 'password123',
            'admin_first_name': 'Invalid',
            'admin_last_name': 'Owner',
            'subscription_plan': 'gold',
        })

        assert response.status_code == 400
        assert 'subscription_plan' in response.json['error'].lower()

    def test_plans_endpoint_is_public(self, client):
        response = client.get('/api/auth/plans')

        assert response.status_code == 200
        assert response.json['currency'] == 'USD'
        assert response.json['billing_period'] == 'month'
        keys = [plan['key'] for plan in response.json['plans']]
        assert keys == ['basic', 'pro', 'business']
        assert all(plan['price_monthly_usd'] > 0 for plan in response.json['plans'])
        assert response.json['plans'][0]['price_monthly_usd'] == 9


@pytest.mark.auth
class TestAdminUserCreation:
    """Privileged roles are created by admins, not public registration."""

    def test_admin_can_create_manager_in_own_company(self, client, admin_token, company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': company.id,
            'email': 'created-manager@testco.com',
            'password': 'manager12345',
            'first_name': 'Created',
            'last_name': 'Manager',
            'role': 'manager',
        })

        assert response.status_code == 201
        assert response.json['user']['role'] == 'manager'
        assert response.json['user']['company_id'] == company.id
        assert response.json['must_change_password'] is True
        assert response.json['temporary_password'] == 'manager12345'
        created = User.query.filter_by(email='created-manager@testco.com').first()
        assert created is not None
        assert created.role == 'manager'
        assert created.must_change_password is True

    def test_admin_created_employee_gets_generated_temp_password(self, client, admin_token, company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': company.id,
            'email': 'temp@testco.com',
            'first_name': 'Temp',
            'last_name': 'User',
            'role': 'employee',
        })

        assert response.status_code == 201
        temp_password = response.json['temporary_password']
        assert isinstance(temp_password, str)
        assert len(temp_password) >= 8
        assert response.json['user']['must_change_password'] is True

        login = client.post('/api/auth/login', json={
            'email': 'temp@testco.com',
            'password': temp_password,
        })
        assert login.status_code == 200
        assert login.json['must_change_password'] is True
        assert login.json['active_tenant_id'] == company.id

    def test_manager_cannot_create_users(self, client, manager_token, company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {manager_token}'
        }, json={
            'company_id': company.id,
            'email': 'forbidden@testco.com',
            'first_name': 'Forbidden',
            'last_name': 'User',
        })

        assert response.status_code == 403
        assert User.query.filter_by(email='forbidden@testco.com').first() is None

    def test_admin_cannot_create_user_in_another_company(self, client, admin_token, another_company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': another_company.id,
            'email': 'cross-company@testco.com',
            'first_name': 'Cross',
            'last_name': 'Company',
            'role': 'employee',
        })

        assert response.status_code == 403
        assert 'own company' in response.json['error'].lower()
        assert User.query.filter_by(email='cross-company@testco.com').first() is None

    def test_invalid_role_is_rejected(self, client, admin_token, company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': company.id,
            'email': 'invalid-role@testco.com',
            'first_name': 'Invalid',
            'last_name': 'Role',
            'role': 'superuser',
        })

        assert response.status_code == 400
        assert 'role' in response.json['error'].lower()


@pytest.mark.auth
class TestForcedPasswordChange:
    """Users with must_change_password=true are blocked until they change it."""

    def _create_temp_user(self, client, admin_token, company, email='temp2@testco.com'):
        resp = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': company.id,
            'email': email,
            'first_name': 'Temp',
            'last_name': 'User',
            'role': 'employee',
        })
        assert resp.status_code == 201
        return resp.json['temporary_password']

    def test_must_change_password_blocks_normal_routes(self, client, admin_token, company):
        temp_password = self._create_temp_user(client, admin_token, company)
        login = client.post('/api/auth/login', json={
            'email': 'temp2@testco.com',
            'password': temp_password,
        })
        assert login.status_code == 200
        headers = {'Authorization': f"Bearer {login.json['access_token']}"}

        blocked = client.get('/api/courses', headers=headers)
        assert blocked.status_code == 403
        assert blocked.json['code'] == 'password_change_required'

        me = client.get('/api/auth/me', headers=headers)
        assert me.status_code == 200
        assert me.json['must_change_password'] is True

    def test_change_password_clears_flag_and_rotates_tokens(self, client, admin_token, company):
        temp_password = self._create_temp_user(client, admin_token, company, email='temp3@testco.com')
        login = client.post('/api/auth/login', json={
            'email': 'temp3@testco.com',
            'password': temp_password,
        })
        old_access = login.json['access_token']
        headers = {'Authorization': f'Bearer {old_access}'}

        changed = client.post('/api/auth/change-password', headers=headers, json={
            'current_password': temp_password,
            'new_password': 'newpassword123',
        })
        assert changed.status_code == 200
        assert changed.json['must_change_password'] is False
        assert 'access_token' in changed.json
        assert changed.json['active_tenant_id'] == company.id

        old_me = client.get('/api/auth/me', headers=headers)
        assert old_me.status_code == 401

        new_headers = {'Authorization': f"Bearer {changed.json['access_token']}"}
        me = client.get('/api/auth/me', headers=new_headers)
        assert me.status_code == 200
        assert me.json['must_change_password'] is False

        courses = client.get('/api/courses', headers=new_headers)
        assert courses.status_code == 200

    def test_login_response_includes_tenant_and_reset_flag(self, client, employee_user):
        response = client.post('/api/auth/login', json={
            'email': 'employee@testco.com',
            'password': 'employee123',
        })
        assert response.status_code == 200
        assert response.json['active_tenant_id'] == employee_user.company_id
        assert response.json['role'] == 'employee'
        assert response.json['must_change_password'] is False
