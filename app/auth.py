from app import db
from datetime import datetime
import pyotp
import qrcode
from io import BytesIO
import base64
import json
import secrets
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    
    two_factor_secret = db.Column(db.String(32), nullable=True)
    two_factor_enabled = db.Column(db.Boolean, default=False)
    backup_codes = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def enable_2fa(self):
        if not self.two_factor_secret:
            self.two_factor_secret = pyotp.random_base32()
        self.two_factor_enabled = True
        db.session.commit()
        return self.two_factor_secret
    
    def disable_2fa(self):
        self.two_factor_enabled = False
        db.session.commit()
    
    def verify_2fa(self, code):
        if not self.two_factor_enabled or not self.two_factor_secret:
            return False
        totp = pyotp.TOTP(self.two_factor_secret)
        if totp.verify(code):
            return True
        if self.backup_codes:
            codes = json.loads(self.backup_codes)
            if code in codes:
                codes.remove(code)
                self.backup_codes = json.dumps(codes)
                db.session.commit()
                return True
        return False
    
    def get_2fa_qr_code(self):
        if not self.two_factor_secret:
            self.two_factor_secret = pyotp.random_base32()
            db.session.commit()
        totp = pyotp.TOTP(self.two_factor_secret)
        uri = totp.provisioning_uri(
            name=self.email,
            issuer_name="Buckshot Roulette"
        )
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return f"data:image/png;base64,{img_str}"
    
    def generate_backup_codes(self):
        codes = [secrets.token_hex(4).upper() for _ in range(10)]
        self.backup_codes = json.dumps(codes)
        db.session.commit()
        return codes
    
    def get_id(self):
        return str(self.id)
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_active(self):
        return True
    
    @property
    def is_anonymous(self):
        return False
    


