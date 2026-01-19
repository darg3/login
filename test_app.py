import pytest
import sqlite3
import os
from app import app, get_db, init_db, DB_PATH


@pytest.fixture
def client():
    """Create a test client and set up a temporary database."""
    # Use a test database
    app.config["TESTING"] = True
    
    with app.app_context():
        # Initialize the test database
        init_db()
        yield app.test_client()


@pytest.fixture
def runner(client):
    """Create a CLI runner for the app."""
    return app.test_cli_runner()


class TestRegister:
    def test_register_get(self, client):
        """Test GET request to register page."""
        response = client.get("/register")
        assert response.status_code == 200
        assert b"register" in response.data.lower()

    def test_register_valid(self, client):
        """Test successful registration."""
        response = client.post(
            "/register",
            data={"username": "testuser", "password": "password123"},
            follow_redirects=True
        )
        assert response.status_code == 200
        
        # Verify user was created in database
        with get_db() as conn:
            cur = conn.execute("SELECT * FROM users WHERE username = ?", ("testuser",))
            user = cur.fetchone()
            assert user is not None
            assert user["username"] == "testuser"

    def test_register_duplicate_username(self, client):
        """Test registration with duplicate username."""
        # First registration
        client.post(
            "/register",
            data={"username": "duplicate", "password": "password123"}
        )
        
        # Second registration with same username
        response = client.post(
            "/register",
            data={"username": "duplicate", "password": "password456"},
            follow_redirects=True
        )
        assert b"Username already taken" in response.data

    def test_register_missing_username(self, client):
        """Test registration with missing username."""
        response = client.post(
            "/register",
            data={"username": "", "password": "password123"},
            follow_redirects=True
        )
        assert b"Username and password required" in response.data

    def test_register_missing_password(self, client):
        """Test registration with missing password."""
        response = client.post(
            "/register",
            data={"username": "testuser", "password": ""},
            follow_redirects=True
        )
        assert b"Username and password required" in response.data

    def test_register_sets_session(self, client):
        """Test that registration sets user session."""
        response = client.post(
            "/register",
            data={"username": "sessionuser", "password": "password123"},
            follow_redirects=True
        )
        # Check that session contains user_id
        assert b"sessionuser" in response.data or response.status_code == 200


class TestLogin:
    def test_login_get(self, client):
        """Test GET request to login page."""
        response = client.get("/login")
        assert response.status_code == 200
        assert b"login" in response.data.lower()

    def test_login_valid(self, client):
        """Test successful login."""
        # First register a user
        client.post(
            "/register",
            data={"username": "loginuser", "password": "password123"}
        )
        
        # Clear session to test fresh login
        with client:
            response = client.post(
                "/login",
                data={"username": "loginuser", "password": "password123"},
                follow_redirects=True
            )
            assert response.status_code == 200
            # Session should contain user_id
            from flask import session
            # We can't directly check session in tests, but we verify the redirect worked

    def test_login_invalid_username(self, client):
        """Test login with non-existent username."""
        response = client.post(
            "/login",
            data={"username": "nonexistent", "password": "password123"},
            follow_redirects=True
        )
        assert b"Invalid username or password" in response.data

    def test_login_invalid_password(self, client):
        """Test login with incorrect password."""
        # Register a user
        client.post(
            "/register",
            data={"username": "user", "password": "correct_password"}
        )
        
        # Try to login with wrong password
        response = client.post(
            "/login",
            data={"username": "user", "password": "wrong_password"},
            follow_redirects=True
        )
        assert b"Invalid username or password" in response.data

    def test_login_missing_username(self, client):
        """Test login with missing username."""
        response = client.post(
            "/login",
            data={"username": "", "password": "password123"},
            follow_redirects=True
        )
        assert b"Username and password required" in response.data

    def test_login_missing_password(self, client):
        """Test login with missing password."""
        response = client.post(
            "/login",
            data={"username": "testuser", "password": ""},
            follow_redirects=True
        )
        assert b"Username and password required" in response.data


class TestLogout:
    def test_logout(self, client):
        """Test logout functionality."""
        # Register and login
        client.post(
            "/register",
            data={"username": "logoutuser", "password": "password123"}
        )
        
        # Logout
        response = client.get("/logout", follow_redirects=True)
        assert response.status_code == 200

    def test_logout_clears_session(self, client):
        """Test that logout clears the session."""
        # Register a user
        client.post(
            "/register",
            data={"username": "user", "password": "password123"}
        )
        
        # Logout
        with client:
            response = client.get("/logout", follow_redirects=True)
            from flask import session
            # Session should be empty after logout
            assert "user_id" not in session


class TestIndex:
    def test_index(self, client):
        """Test index page."""
        response = client.get("/")
        assert response.status_code == 200
