import pytest
from app import create_app, db
from app.auth import User

class TestAuthentication:
    
    @pytest.fixture
    def app_context(self):
        
        app = create_app()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            db.create_all()
            yield app
            db.drop_all()
    
    def test_user_creation(self, app_context):
        
        user = User(
            username="testuser",
            email="test@example.com"
        )
        user.set_password("testpass123")
        
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.check_password("testpass123") == True
        assert user.check_password("wrongpass") == False
    
    def test_2fa_enable(self, app_context):
        
        user = User(
            username="testuser2",
            email="test2@example.com"
        )
        user.set_password("pass123")
        
        db.session.add(user)
        db.session.commit()
        
        secret = user.enable_2fa()
        assert user.two_factor_enabled == True
        assert user.two_factor_secret is not None
        
        codes = user.generate_backup_codes()
        assert len(codes) == 10
    
    def test_2fa_verification(self, app_context):
        
        user = User(
            username="testuser3",
            email="test3@example.com"
        )
        user.set_password("pass123")
        
        db.session.add(user)
        db.session.commit()
        
        user.enable_2fa()
        
        # Неверный код
        assert user.verify_2fa("000000") == False