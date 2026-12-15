import pytest

from app.extensions import db
from app.models.user import User


@pytest.mark.auth # Label for authentication-related tests
class TestRegistration:
    """Test user registration endpoint."""
    
    def test_register_success(self, client, company):
        """Test successful user registration."""
        # Arrange
        data = {
            'subdomain': company.subdomain,
            'email': 'newuser@testco.com',
            'password': 'password123',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'employee'
        }
        
        # Act
        response = client.post('/api/auth/register', json=data)
        
        # Assert
        assert response.status_code == 201
        assert 'user' in response.json
        assert response.json['user']['email'] == 'newuser@testco.com'
        assert response.json['user']['role'] == 'employee'
        
        # Verify user exists in database
        user = User.query.filter_by(email='newuser@testco.com').first()
        assert user is not None
        assert user.company_id == company.id
    
    def test_register_duplicate_email(self, client, company, employee_user):
        """Test registration with duplicate email fails."""
        data = {
            'subdomain': company.subdomain,
            'email': 'employee@testco.com',  # Already exists
            'password': 'password123',
            'first_name': 'Duplicate',
            'last_name': 'User'
        }
        
        response = client.post('/api/auth/register', json=data)
        
        assert response.status_code == 400
        assert 'error' in response.json
        assert 'already exists' in response.json['error'].lower()
    
    def test_register_missing_required_fields(self, client, company):
        """Test registration with missing fields fails."""
        # Missing email
        data = {
            'subdomain': company.subdomain,
            'password': 'password123',
            'first_name': 'Test',
            'last_name': 'User'
        }
        
        response = client.post('/api/auth/register', json=data)
        assert response.status_code == 400
    
    def test_register_weak_password(self, client, company):
        """Test registration with weak password fails."""
        data = {
            'subdomain': company.subdomain,
            'email': 'test@testco.com',
            'password': 'weak',  # Less than 8 characters
            'first_name': 'Test',
            'last_name': 'User'
        }
        
        response = client.post('/api/auth/register', json=data)
        
        assert response.status_code == 400
        assert 'password' in response.json['error'].lower()
    
    def test_register_invalid_company(self, client):
        """Test registration with non-existent company fails."""
        data = {
            'subdomain': 'missing-company',
            'email': 'test@test.com',
            'password': 'password123',
            'first_name': 'Test',
            'last_name': 'User'
        }
        
        response = client.post('/api/auth/register', json=data)
        
        assert response.status_code == 404
        assert 'company' in response.json['error'].lower()
    
    def test_register_invalid_role(self, client, company):
        """Test registration with invalid role fails."""
        data = {
            'subdomain': company.subdomain,
            'email': 'test@testco.com',
            'password': 'password123',
            'first_name': 'Test',
            'last_name': 'User',
            'role': 'superuser'  # Invalid role
        }
        
        response = client.post('/api/auth/register', json=data)
        
        assert response.status_code == 400
        assert 'role' in response.json['error'].lower()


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
class TestRegistrationRoleRestriction:
    """Privileged roles must not be creatable through public registration."""

    @pytest.mark.parametrize('role', ['manager', 'admin'])
    def test_register_privileged_role_is_forbidden(self, client, company, role):
        response = client.post('/api/auth/register', json={
            'subdomain': company.subdomain,
            'email': f'{role}@testco.com',
            'password': 'password123',
            'first_name': role.title(),
            'last_name': 'User',
            'role': role,
        })

        assert response.status_code == 403
        assert 'only employees' in response.json['error'].lower()
        assert User.query.filter_by(email=f'{role}@testco.com').first() is None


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
class TestJoinCodeRegistration:
    """Subdomain + join code protects public employee self-registration."""

    def _register_payload(self, company, **overrides):
        data = {
            'subdomain': company.subdomain,
            'email': 'joiner@testco.com',
            'password': 'password123',
            'first_name': 'Join',
            'last_name': 'Er',
        }
        data.update(overrides)
        return data

    def test_admin_can_rotate_join_code(self, client, admin_token, company):
        response = client.post('/api/auth/join-code', headers={
            'Authorization': f'Bearer {admin_token}'
        })

        assert response.status_code == 200
        assert response.json['self_registration_enabled'] is True
        assert response.json['join_code']
        assert len(response.json['join_code']) >= 10

        status = client.get('/api/auth/join-code', headers={
            'Authorization': f'Bearer {admin_token}'
        })
        assert status.status_code == 200
        assert status.json['has_join_code'] is True
        assert status.json['self_registration_enabled'] is True
        assert 'join_code' not in status.json

    def test_register_requires_join_code_when_configured(self, client, admin_token, company):
        client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'})

        response = client.post('/api/auth/register', json=self._register_payload(company))

        assert response.status_code == 400
        assert 'join code' in response.json['error'].lower()

    def test_register_rejects_wrong_join_code(self, client, admin_token, company):
        client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'})

        response = client.post('/api/auth/register', json=self._register_payload(
            company, join_code='WRONG-CODE-123'
        ))

        assert response.status_code == 403
        assert 'invalid' in response.json['error'].lower()

    def test_register_accepts_correct_join_code(self, client, admin_token, company):
        rotate = client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'})
        join_code = rotate.json['join_code']

        response = client.post('/api/auth/register', json=self._register_payload(
            company, join_code=join_code
        ))

        assert response.status_code == 201
        assert response.json['user']['email'] == 'joiner@testco.com'
        assert response.json['user']['company_id'] == company.id

    def test_disable_self_registration_blocks_signup(self, client, admin_token, company):
        rotate = client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'})
        join_code = rotate.json['join_code']

        disable = client.delete('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'})
        assert disable.status_code == 200
        assert disable.json['self_registration_enabled'] is False

        response = client.post('/api/auth/register', json=self._register_payload(
            company, join_code=join_code
        ))

        assert response.status_code == 403
        assert 'disabled' in response.json['error'].lower()

    def test_manager_cannot_manage_join_code(self, client, manager_token):
        response = client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {manager_token}'})
        assert response.status_code == 403

    def test_rotate_replaces_old_code(self, client, admin_token, company):
        first = client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'}).json['join_code']
        second = client.post('/api/auth/join-code', headers={'Authorization': f'Bearer {admin_token}'}).json['join_code']

        assert first != second

        old = client.post('/api/auth/register', json=self._register_payload(
            company, join_code=first, email='old@testco.com'
        ))
        assert old.status_code == 403

        new = client.post('/api/auth/register', json=self._register_payload(
            company, join_code=second, email='new@testco.com'
        ))
        assert new.status_code == 201


@pytest.mark.auth
class TestAdminUserCreation:
    """Privileged roles are created by admins, not public registration."""

    def test_admin_can_create_manager_in_own_company(
        self, client, admin_token, company
    ):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': company.id,
            'email': 'created-manager@testco.com',
            'password': 'manager123',
            'first_name': 'Created',
            'last_name': 'Manager',
            'role': 'manager',
        })

        assert response.status_code == 201
        assert response.json['user']['role'] == 'manager'
        assert response.json['user']['company_id'] == company.id
        created = User.query.filter_by(email='created-manager@testco.com').first()
        assert created is not None
        assert created.role == 'manager'

    def test_manager_cannot_create_users(self, client, manager_token, company):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {manager_token}'
        }, json={
            'company_id': company.id,
            'email': 'forbidden@testco.com',
            'password': 'password123',
            'first_name': 'Forbidden',
            'last_name': 'User',
        })

        assert response.status_code == 403
        assert User.query.filter_by(email='forbidden@testco.com').first() is None

    def test_admin_cannot_create_user_in_another_company(
        self, client, admin_token, another_company
    ):
        response = client.post('/api/auth/users', headers={
            'Authorization': f'Bearer {admin_token}'
        }, json={
            'company_id': another_company.id,
            'email': 'cross-company@testco.com',
            'password': 'password123',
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
            'password': 'password123',
            'first_name': 'Invalid',
            'last_name': 'Role',
            'role': 'superuser',
        })

        assert response.status_code == 400
        assert 'role' in response.json['error'].lower()
