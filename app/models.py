
from app import db
from datetime import datetime
import json
from app.cpp_probability import cpp_prob


class GameSession(db.Model):
    __tablename__ = 'game_sessions'
    
    id = db.Column(db.String(36), primary_key=True)
    total_rounds = db.Column(db.Integer, nullable=False)
    live_rounds = db.Column(db.Integer, nullable=False)
    blanks_remaining = db.Column(db.Integer, default=0)
    live_entered = db.Column(db.Integer, default=0)
    blanks_entered = db.Column(db.Integer, default=0)
    sequence_completed = db.Column(db.Boolean, default=False)
    
    _sequence = db.Column('sequence', db.Text, nullable=False, default='[]')
    _known_mask = db.Column('known_mask', db.Text, nullable=False, default='[]')
    
    status = db.Column(db.String(20), default='awaiting_sequence')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    finished_at = db.Column(db.DateTime)
    
    @property
    def sequence(self):
        if self._sequence is None:
            return []
        try:
            return json.loads(self._sequence)
        except (json.JSONDecodeError, TypeError):
            return []
    
    @sequence.setter
    def sequence(self, value):
        if value is None:
            value = []
        self._sequence = json.dumps(value)
    
    @property
    def known_mask(self):
        if self._known_mask is None:
            return []
        try:
            return json.loads(self._known_mask)
        except (json.JSONDecodeError, TypeError):
            return []
    
    @known_mask.setter
    def known_mask(self, value):
        if value is None:
            value = []
        self._known_mask = json.dumps(value)
    
    @property
    def remaining(self):
        return sum(1 for x in self.sequence if x == -1)
    
    @property
    def live_remaining(self):
        return self.live_rounds - (self.live_entered or 0)
    
    @property
    def blank_remaining(self):
        return (self.blanks_remaining or 0) - (self.blanks_entered or 0)
    
    @property
    def current_probability(self):
        
        if self.remaining == 0:
            return 0.0
        
        return cpp_prob.calculate_probability(
            self.live_remaining, 
            self.blank_remaining
        )
    
    @property
    def cpp_monte_carlo(self):
        
        if self.remaining == 0:
            return {'live': 0, 'blank': 0}
        
        return cpp_prob.simulate_burst(
            self.live_remaining,
            self.blank_remaining,
            min(10, self.remaining)  # максимум 10 выстрелов
        )


class GameAction(db.Model):
    """Действие в игре"""
    __tablename__ = 'game_actions'
    
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.String(36), db.ForeignKey('game_sessions.id'), nullable=False)
    
    action_type = db.Column(db.String(20), nullable=False)
    position = db.Column(db.Integer)
    result = db.Column(db.String(20))
    
    probability_before = db.Column(db.Float)
    live_before = db.Column(db.Integer)
    blank_before = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)