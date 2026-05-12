import pytest
from app.models import GameSession
from app.cpp_probability import cpp_prob



class TestProbabilityCalculation:
    
    @pytest.fixture
    def app_context(self):
        from app import create_app, db
        app = create_app()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            db.create_all()
            yield app
            db.drop_all()
    
    def test_simple_probability(self):
        
        from app.cpp_probability import cpp_prob
        
        # 4 боевых, 4 холостых = 50%
        prob = cpp_prob.calculate_probability(4, 4)
        assert prob == 50.0
        
        # 6 боевых, 2 холостых = 75%
        prob = cpp_prob.calculate_probability(6, 2)
        assert prob == 75.0
        
        # 0 боевых, 8 холостых = 0%
        prob = cpp_prob.calculate_probability(0, 8)
        assert prob == 0.0
    
    def test_edge_cases(self):
        
        from app.cpp_probability import cpp_prob
        
        # Пустой ствол
        prob = cpp_prob.calculate_probability(0, 0)
        assert prob == 0.0
        
        # Только боевые
        prob = cpp_prob.calculate_probability(8, 0)
        assert prob == 100.0
    
    def test_game_session_probability(self, app_context):
        
        from app.models import GameSession
        
        game = GameSession(
            id='test-id',
            total_rounds=8,
            live_rounds=4,
            blanks_remaining=4
        )
        # здесь вно устанавливаем последовательность
        game.sequence = [-1] * 8
        game.known_mask = [-1] * 8
        
        assert game.current_probability == 50.0

class TestGameSequence:
    
    @pytest.fixture
    def app_context(self):
        from app import create_app, db
        app = create_app()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            db.create_all()
            yield app
            db.drop_all()
    
    def test_sequence_initialization(self, app_context):
        
        from app.models import GameSession
        
        total = 8
        game = GameSession(
            id='test-id',
            total_rounds=total,
            live_rounds=4,
            blanks_remaining=4
        )
        game.sequence = [-1] * total
        
        assert len(game.sequence) == 8
        assert all(x == -1 for x in game.sequence)
    
    def test_sequence_update(self, app_context):
        """Проверка обновления последовательности"""
        from app.models import GameSession
        
        game = GameSession(
            id='test-id',
            total_rounds=8,
            live_rounds=4,
            blanks_remaining=4,
            live_entered=0,  # Явно указываем
            blanks_entered=0   # Явно указываем
        )
        game.sequence = [-1] * 8
        
        seq = game.sequence
        seq[0] = 1
        game.sequence = seq
        
        assert game.sequence[0] == 1
        assert game.live_entered == 0
    
    def test_remaining_calculation(self, app_context):
        
        from app.models import GameSession
        
        game = GameSession(
            id='test-id',
            total_rounds=8,
            live_rounds=4,
            blanks_remaining=4
        )
        game.sequence = [1, -1, 0, -1, 1, -1, 0, -1]
        
        remaining = sum(1 for x in game.sequence if x == -1)
        assert remaining == 4