import pytest
import json
from app import create_app, db

class TestAPI:
    
    @pytest.fixture
    def client(self):
        
        app = create_app()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.test_client() as client:
            with app.app_context():
                db.create_all()
                yield client
                db.drop_all()
    
    def test_health_endpoint(self, client):
        
        response = client.get('/api/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'ok'
    
    def test_user_registration(self, client):
        
        response = client.post('/api/auth/register', 
            json={
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'testpass123'
            }
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['username'] == 'testuser'
    
    def test_user_login(self, client):
        
        # Сначала регистрация
        client.post('/api/auth/register', 
            json={'username': 'testuser', 'email': 'test@example.com', 'password': 'testpass123'}
        )
        
        # Затем вход
        response = client.post('/api/auth/login',
            json={'username': 'testuser', 'password': 'testpass123'}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'user' in data
    
    def test_create_game(self, client):
        
        client.post('/api/auth/register', 
            json={'username': 'testuser', 'email': 'test@example.com', 'password': 'testpass123'}
        )
        client.post('/api/auth/login',
            json={'username': 'testuser', 'password': 'testpass123'}
        )
        
        response = client.post('/api/game/create',
            json={'total': 8, 'live': 4}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'game_id' in data
        assert data['total'] == 8
        assert data['live'] == 4
    
    def test_shoot_sequence(self, client):
        
        # Регистрация и вход
        client.post('/api/auth/register', 
            json={'username': 'testuser', 'email': 'test@example.com', 'password': 'testpass123'}
        )
        client.post('/api/auth/login',
            json={'username': 'testuser', 'password': 'testpass123'}
        )
        
        # Создание игры
        game_response = client.post('/api/game/create',
            json={'total': 8, 'live': 4}
        )
        game_id = json.loads(game_response.data)['game_id']
        
        # Серия выстрелов
        for i in range(4):
            response = client.post(f'/api/game/{game_id}/shoot',
                json={'position': 0, 'result': 'live'}
            )
            assert response.status_code == 200