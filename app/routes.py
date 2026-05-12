from flask import Blueprint, request, jsonify, session
from app import db, login_required
from app.auth import User
from datetime import datetime
from app.models import GameSession, GameAction
import uuid
import random

api_bp = Blueprint('api', __name__)

# ============= АУТЕНТИФИКАЦИЯ =============

@api_bp.route('/auth/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already exists'}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already exists'}), 400
    
    user = User(username=username, email=email)
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        'message': 'User created successfully',
        'user_id': user.id,
        'username': user.username
    }), 201

@api_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    two_factor_code = data.get('two_factor_code')
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401
    
    if user.two_factor_enabled:
        if not two_factor_code:
            return jsonify({
                'requires_2fa': True,
                'message': '2FA code required',
                'user_id': user.id
            }), 200
        
        if not user.verify_2fa(two_factor_code):
            return jsonify({'error': 'Invalid 2FA code'}), 401
    
    session['user_id'] = user.id
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'message': 'Login successful',
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'two_factor_enabled': user.two_factor_enabled
        }
    })

@api_bp.route('/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'})

@api_bp.route('/auth/user', methods=['GET'])
@login_required
def get_current_user():
    user = request.current_user
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'two_factor_enabled': user.two_factor_enabled,
        'created_at': user.created_at.isoformat(),
        'last_login': user.last_login.isoformat() if user.last_login else None
    })

@api_bp.route('/auth/enable-2fa', methods=['POST'])
@login_required
def enable_2fa():
    secret = request.current_user.enable_2fa()
    qr_code = request.current_user.get_2fa_qr_code()
    backup_codes = request.current_user.generate_backup_codes()
    return jsonify({
        'message': '2FA enabled successfully',
        'secret': secret,
        'qr_code': qr_code,
        'backup_codes': backup_codes
    })

@api_bp.route('/auth/verify-2fa', methods=['POST'])
@login_required
def verify_2fa():
    code = request.json.get('code')
    if request.current_user.verify_2fa(code):
        return jsonify({'valid': True})
    return jsonify({'valid': False}), 401

# ============= ИГРОВЫЕ МАРШРУТЫ =============


@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'Buckshot Assistant API is running'})

@api_bp.route('/game/create', methods=['POST'])
@login_required
def create_game():
    data = request.json
    total = data.get('total', 8)
    live = data.get('live', 4)
    
    if total < 1 or total > 12:
        return jsonify({'error': 'Total rounds must be between 1 and 12'}), 400
    if live < 0 or live > total:
        return jsonify({'error': f'Live rounds must be between 0 and {total}'}), 400
    
    game_id = str(uuid.uuid4())
    unknown_sequence = [-1] * total
    known_mask = [-1] * total
    
    game = GameSession(
        id=game_id,
        total_rounds=total,
        live_rounds=live,
        blanks_remaining=total - live,
        live_entered=0,
        blanks_entered=0,
        sequence_completed=False,
        status='awaiting_sequence'
    )
    game.sequence = unknown_sequence
    game.known_mask = known_mask
    
    db.session.add(game)
    db.session.commit()
    
    return jsonify({
        'game_id': game_id,
        'total': total,
        'live': live,
        'blanks': total - live,
        'status': 'awaiting_sequence'
    })

@api_bp.route('/game/<game_id>', methods=['GET'])
@login_required
def get_game(game_id):
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    return jsonify({
        'id': game.id,
        'status': game.status,
        'total_rounds': game.total_rounds,
        'remaining': game.remaining,
        'live_remaining': game.live_remaining,
        'blank_remaining': game.blank_remaining,
        'current_probability': game.current_probability,
        'known_mask': game.known_mask,
        'created_at': game.created_at.isoformat()
    })


#генерация случайной последовательности патронов
async def generate_game_sequence(total, live):
    sequence = [1] * live + [0] * (total - live)
    random.shuffle(sequence)
    return sequence


# проверка работоспособности API
'''@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'Buckshot Assistant API is running'})'''


# создание новой игровой сессии
'''@api_bp.route('/game/create', methods=['POST'])
#@login_required    # чтобы требовать аутентификацию при входе
def create_game():
    data = request.json
    total = data.get('total', 8)
    live = data.get('live', 4)
    
    # валидация
    if total < 1 or total > 12:
        return jsonify({'error': 'Total rounds must be between 1 and 12'}), 400
    if live < 0 or live > total:
        return jsonify({'error': f'Live rounds must be between 0 and {total}'}), 400
    
    game_id = str(uuid.uuid4())
    
    # создаем пустую последовательность (все -1 = неизвестно)
    unknown_sequence = [-1] * total
    known_mask = [-1] * total  # все позиции неизвестны
    
    game = GameSession(
        id=game_id,
        total_rounds=total,
        live_rounds=live,
        blanks_remaining=total - live,
        live_entered=0,
        blanks_entered=0,
        sequence_completed=False,
        status='awaiting_sequence'
    )
    game.sequence = unknown_sequence
    game.known_mask = known_mask
    
    db.session.add(game)
    db.session.commit()
    
    return jsonify({
        'game_id': game_id,
        'total': total,
        'live': live,
        'blanks': total - live,
        'status': 'awaiting_sequence',
        'message': 'Game created successfully. Enter round sequence as you play.'
    })
'''    
    

# получение состояния игры
'''@api_bp.route('/game/<game_id>', methods=['GET'])
def get_game(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    return jsonify({
        'id': game.id,
        'status': game.status,
        'total_rounds': game.total_rounds,
        'remaining': game.remaining,
        'live_remaining': game.live_remaining,
        'blank_remaining': game.blank_remaining,
        'current_probability': game.current_probability,
        'known_mask': game.known_mask,
        'created_at': game.created_at.isoformat()
    })
    '''


@api_bp.route('/game/<game_id>/analyze', methods=['GET'])
@login_required
def analyze_with_cpp(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    # C++ аналитика
    cpp_analysis = {
        # простая вероятность (уже используется)
        'simple_probability': game.current_probability,
        
        # Монте-Карло симуляция следующего выстрела
        'monte_carlo_single': cpp_prob.simulate_shot(
            game.live_remaining, 
            game.blank_remaining
        ),
        
        # предсказание следующих 5 выстрелов
        'next_shots_prediction': cpp_prob.simulate_burst(
            game.live_remaining,
            game.blank_remaining,
            min(5, game.remaining)
        ),
        
        # статистика по 10000 симуляций
        'statistics': cpp_prob.get_statistics(
            game.live_remaining,
            game.blank_remaining,
            10000
        ),
        
        # 5. Информация о производительности
        'info': {
            'module': 'C++ (libprobability.so)',
            'calculation_method': 'Native code with Monte Carlo'
        }
    }
    
    return jsonify(cpp_analysis)


# выстрел
@api_bp.route('/game/<game_id>/shoot', methods=['POST'])
def shoot(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    if game.status not in ['active', 'awaiting_sequence']:
        return jsonify({
            'error': 'Game is not active', 
            'current_status': game.status
        }), 400
    
    data = request.json
    position = data.get('position')
    
    if position is None:
        return jsonify({'error': 'Position is required'}), 400
    
    sequence = game.sequence
    
    try:
        position = int(position)
    except (ValueError, TypeError):
        return jsonify({'error': 'Position must be an integer'}), 400
    
    if position < 0 or position >= len(sequence):
        return jsonify({
            'error': f'Invalid position. Must be 0-{len(sequence)-1}'
        }), 400
    
    prob_before = game.current_probability
    live_before = game.live_remaining
    blank_before = game.blank_remaining
    
    # Если позиция неизвестна (-1), запрашиваем результат у пользователя
    if sequence[position] == -1:
        # результат выстрела
        shot_result = data.get('result')  # Пользователь должен передать 'live' или 'blank'
        
        if not shot_result or shot_result not in ['live', 'blank']:
            return jsonify({
                'error': 'Position is unknown. Please provide the result of the shot',
                'message': 'Include "result": "live" or "result": "blank" in your request',
                'position': position,
                'example': {'position': position, 'result': 'live'}
            }), 400
        
        # Записываем результат в последовательность
        result = shot_result
        sequence[position] = 1 if result == 'live' else 0
        game.sequence = sequence
        
        # Обновляем маску
        known_mask = game.known_mask
        known_mask[position] = 1 if result == 'live' else 0
        game.known_mask = known_mask
        
        # Обновляем счетчики
        if result == 'live':
            game.live_entered = (game.live_entered or 0) + 1
        else:
            game.blanks_entered = (game.blanks_entered or 0) + 1
    else:
        # Позиция уже известна
        result = 'live' if sequence[position] == 1 else 'blank'
    
    # Удаляем использованный патрон из последовательности
    new_sequence = sequence[:position] + sequence[position+1:]
    game.sequence = new_sequence
    
    # Обновляем маску
    known_mask = game.known_mask
    if position < len(known_mask):
        new_mask = known_mask[:position] + known_mask[position+1:]
        game.known_mask = new_mask
    
    # Обновляем счетчики оставшихся патронов
    if result == 'live':
        game.live_rounds = max(0, game.live_rounds - 1)
        game.live_entered = max(0, (game.live_entered or 0) - 1)
    else:
        game.blanks_remaining = max(0, (game.blanks_remaining or 0) - 1)
        game.blanks_entered = max(0, (game.blanks_entered or 0) - 1)
    
    # Проверяем, все ли позиции теперь известны
    if -1 not in new_sequence and game.status == 'awaiting_sequence':
        game.status = 'active'
        game.sequence_completed = True
    
    # Если последовательность закончилась
    if len(new_sequence) == 0:
        game.status = 'finished'
        game.finished_at = datetime.utcnow()
    
    # Сохраняем действие
    action = GameAction(
        game_id=game_id,
        action_type='shoot',
        position=position,
        result=result,
        probability_before=prob_before,
        live_before=live_before,
        blank_before=blank_before
    )
    db.session.add(action)
    db.session.commit()
    
    return jsonify({
        'result': result,
        'position': position,
        'remaining': len(new_sequence),
        'probability': game.current_probability,
        'game_finished': game.status == 'finished',
        'status': game.status,
        'unknown_remaining': sum(1 for x in new_sequence if x == -1)
    })


    # использование телефона
@api_bp.route('/game/<game_id>/phone', methods=['POST'])
def use_phone(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    if game.status not in ['active', 'awaiting_sequence']:
        return jsonify({'error': 'Game is not active'}), 400
    
    data = request.json
    position = data.get('position')
    
    sequence = game.sequence
    if position is None or position >= len(sequence):
        return jsonify({'error': 'Invalid position'}), 400
    
    # Если позиция уже известна
    if sequence[position] != -1:
        result = 'live' if sequence[position] == 1 else 'blank'
        
        # Сохраняем действие
        action = GameAction(
            game_id=game_id,
            action_type='phone',
            position=position,
            result=f'revealed_{result}'
        )
        db.session.add(action)
        db.session.commit()
        
        return jsonify({
            'position': position,
            'result': result,
            'known_mask': game.known_mask,
            'message': f'Position {position} already known: {result}'
        })
    
    # Если позиция неизвестна, пользователь должен сообщить, что показал телефон
    revealed_result = data.get('result')
    
    if not revealed_result or revealed_result not in ['live', 'blank']:
        return jsonify({
            'error': 'Position is unknown. What did the phone show?',
            'message': 'Include "result": "live" or "result": "blank" in your request',
            'position': position,
            'example': {'position': position, 'result': 'live'}
        }), 400
    
    # Записываем результат в последовательность
    sequence[position] = 1 if revealed_result == 'live' else 0
    game.sequence = sequence
    
    # Обновляем маску
    known_mask = game.known_mask
    known_mask[position] = 1 if revealed_result == 'live' else 0
    game.known_mask = known_mask
    
    # Обновляем счетчики
    if revealed_result == 'live':
        game.live_entered = (game.live_entered or 0) + 1
    else:
        game.blanks_entered = (game.blanks_entered or 0) + 1
    
    # Сохраняем действие
    action = GameAction(
        game_id=game_id,
        action_type='phone',
        position=position,
        result=f'revealed_{revealed_result}'
    )
    db.session.add(action)
    db.session.commit()
    
    return jsonify({
        'position': position,
        'result': revealed_result,
        'known_mask': game.known_mask,
        'message': f'Phone revealed position {position}: {revealed_result}'
    })


# использование пилы (для лога)
@api_bp.route('/game/<game_id>/saw', methods=['POST'])
def use_saw(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    # Разрешаем использование пилы в любом активном статусе
    if game.status not in ['active', 'awaiting_sequence']:
        return jsonify({'error': 'Game is not active'}), 400
    
    # Сохраняем действие
    action = GameAction(
        game_id=game_id,
        action_type='saw',
        result='activated'
    )
    db.session.add(action)
    db.session.commit()
    
    return jsonify({
        'message': 'Saw usage recorded',
        'probability': game.current_probability,
        'note': 'Saw doubles damage but does not affect probability'
    })


# история действий в игре
@api_bp.route('/game/<game_id>/history', methods=['GET'])
def get_game_history(game_id):
    
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    actions = GameAction.query.filter_by(game_id=game_id).order_by(GameAction.created_at).all()
    
    return jsonify({
        'game_id': game_id,
        'actions': [{
            'id': a.id,
            'type': a.action_type,
            'position': a.position,
            'result': a.result,
            'probability_before': a.probability_before,
            'created_at': a.created_at.isoformat()
        } for a in actions]
    })


# получение всех игровых сессий
@api_bp.route('/games', methods=['GET'])
def get_all_games():
    
    games = GameSession.query.order_by(GameSession.created_at.desc()).limit(20).all()
    
    return jsonify({
        'games': [{
            'id': g.id,
            'status': g.status,
            'remaining': g.remaining,
            'current_probability': g.current_probability,
            'created_at': g.created_at.isoformat()
        } for g in games]
    })
    
@api_bp.route('/game/<game_id>/enter_round', methods=['POST'])
def enter_round_result(game_id):
    """Пользователь вводит результат после каждого раунда"""
    game = GameSession.query.get(game_id)
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    if game.status != 'awaiting_sequence' and game.status != 'active':
        return jsonify({'error': 'Game is not accepting round entries'}), 400
    
    data = request.json
    position = data.get('position')
    result = data.get('result')  # 'live' или 'blank'
    
    if position is None or result is None:
        return jsonify({'error': 'Position and result are required'}), 400
    
    if result not in ['live', 'blank']:
        return jsonify({'error': 'Result must be "live" or "blank"'}), 400
    
    sequence = game.sequence
    if position < 0 or position >= len(sequence):
        return jsonify({'error': 'Invalid position'}), 400
    
    # Проверяем, не заполнена ли уже эта позиция
    if sequence[position] != -1:
        return jsonify({'error': 'Position already filled'}), 400
    
    # Обновляем последовательность
    sequence[position] = 1 if result == 'live' else 0
    game.sequence = sequence
    
    # Обновляем маску известных позиций
    known_mask = game.known_mask
    known_mask[position] = 1 if result == 'live' else 0
    game.known_mask = known_mask
    
    # Обновляем счетчики введенных патронов
    if result == 'live':
        game.live_entered = (game.live_entered or 0) + 1
    else:
        game.blanks_entered = (game.blanks_entered or 0) + 1
    
    # Проверяем, все ли позиции заполнены
    if -1 not in sequence:
        game.status = 'active'  # Теперь можно использовать для стратегии
        game.sequence_completed = True
    
    # Сохраняем действие
    action = GameAction(
        game_id=game_id,
        action_type='enter_round',
        position=position,
        result=result
    )
    db.session.add(action)
    db.session.commit()
    
    return jsonify({
        'position': position,
        'result': result,
        'sequence': game.sequence,
        'known_mask': game.known_mask,
        'all_entered': game.sequence_completed,
        'remaining_to_enter': sum(1 for x in sequence if x == -1),
        'live_entered': game.live_entered,
        'blanks_entered': game.blanks_entered,
        'status': game.status
    })