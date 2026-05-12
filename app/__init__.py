from flask import Flask, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from functools import wraps
from flask import jsonify, request

db = SQLAlchemy()
cors = CORS()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        from app.auth import User
        user = User.query.get(user_id)
        if not user:
            session.clear()
            return jsonify({'error': 'User not found'}), 401
        request.current_user = user
        return f(*args, **kwargs)
    return decorated_function

def create_app():
    app = Flask(__name__, static_folder='../static', static_url_path='')
    
    app.config.from_object('config.Config')
    

    app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
    app.config['SESSION_COOKIE_SECURE'] = False  # True для HTTPS
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    
    db.init_app(app)
    cors.init_app(app)
    
    from app.routes import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    @app.route('/')
    def index():
        return send_from_directory(app.static_folder, 'index.html')
    
    @app.route('/<path:path>')
    def static_files(path):
        return send_from_directory(app.static_folder, path)
    
    with app.app_context():
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        
        # Проверяем, существуют ли таблицы
        if not inspector.has_table('users'):
            db.create_all()
            print("база данных инициализирована")
        else:
            print("База данных уже существует")
    
    return app