import pytest
from app.models import GameSession, GameAction
from datetime import datetime

class TestGameActions:
    
    def test_shoot(self):
        
        action = GameAction(
            game_id="test-id",
            action_type="shoot",
            position=0,
            result="live",
            probability_before=50.0
        )
        
        assert action.action_type == "shoot"
        assert action.result == "live"
        assert action.probability_before == 50.0
    
    def test_phone(self):
        
        action = GameAction(
            game_id="test-id",
            action_type="phone",
            position=2,
            result="revealed_blank"
        )
        
        assert action.action_type == "phone"
        assert action.position == 2
        assert action.result == "revealed_blank"
    
    def test_saw(self):
        
        action = GameAction(
            game_id="test-id",
            action_type="saw",
            result="activated"
        )
        
        assert "saw" in action.action_type