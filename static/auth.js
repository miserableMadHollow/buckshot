class AuthManager {
    constructor() {
        this.isAuthenticated = false;
        this.currentUser = null;
        this.pending2faUserId = null;
    }

    async checkAuth() {
        try {
            const response = await fetch('/api/auth/user', {
                credentials: 'include'
            });
            
            if (response.ok) {
                const user = await response.json();
                this.isAuthenticated = true;
                this.currentUser = user;
                this.showUserPanel(user);
                this.showGameContent();
                return true;
            }
        } catch (error) {
            console.log('Not authenticated');
        }
        
        this.showAuthModal();
        this.hideGameContent();
        return false;
    }

    async register() {
        const username = document.getElementById('regUsername').value;
        const email = document.getElementById('regEmail').value;
        const password = document.getElementById('regPassword').value;
        
        try {
            const response = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password })
            });
            
            if (response.ok) {
                alert('Регистрация успешна! Теперь войдите.');
                switchTab('login');
                document.getElementById('regError').textContent = '';
                // Очищаем поля
                document.getElementById('regUsername').value = '';
                document.getElementById('regEmail').value = '';
                document.getElementById('regPassword').value = '';
            } else {
                const error = await response.json();
                document.getElementById('regError').textContent = error.error;
            }
        } catch (error) {
            document.getElementById('regError').textContent = 'Ошибка соединения';
        }
    }

    async login() {
        const username = document.getElementById('loginUsername').value;
        const password = document.getElementById('loginPassword').value;
        const twoFactorCode = document.getElementById('login2faCode').value;
        
        try {
            const response = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({ username, password, two_factor_code: twoFactorCode })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                if (data.requires_2fa) {
                    this.pending2faUserId = data.user_id;
                    document.getElementById('login2faSection').style.display = 'block';
                    document.getElementById('loginError').textContent = 'Введите код двухфакторной аутентификации';
                    return;
                }
                
                // Успешный вход
                this.isAuthenticated = true;
                this.currentUser = data.user;
                this.hideAuthModal();
                this.showUserPanel(data.user);
                this.showGameContent();
                
                // Очищаем поля входа
                document.getElementById('loginUsername').value = '';
                document.getElementById('loginPassword').value = '';
                document.getElementById('login2faCode').value = '';
                document.getElementById('login2faSection').style.display = 'none';
                document.getElementById('loginError').textContent = '';
                
                // Инициализируем игру
                if (window.assistant) {
                    await window.assistant.newGame();
                }
            } else {
                document.getElementById('loginError').textContent = data.error || 'Ошибка входа';
            }
        } catch (error) {
            document.getElementById('loginError').textContent = 'Ошибка соединения';
        }
    }

    async logout() {
        try {
            await fetch('/api/auth/logout', {
                method: 'POST',
                credentials: 'include'
            });
            
            this.isAuthenticated = false;
            this.currentUser = null;
            this.hideGameContent();
            this.hideUserPanel();
            this.showAuthModal();
            
            if (window.assistant) {
                window.assistant.currentGameId = null;
                window.assistant.history = [];
                window.assistant.renderHistory();
            }
            
            // Очищаем поля
            document.getElementById('loginUsername').value = '';
            document.getElementById('loginPassword').value = '';
            document.getElementById('login2faCode').value = '';
        } catch (error) {
            console.error('Logout error:', error);
        }
    }

    showUserPanel(user) {
        const panel = document.getElementById('userPanel');
        const usernameSpan = document.getElementById('username');
        const twofaStatus = document.getElementById('twofaStatus');
        const setupBtn = document.getElementById('setup2faBtn');
        
        if (usernameSpan) usernameSpan.textContent = user.username;
        
        if (user.two_factor_enabled) {
            if (twofaStatus) twofaStatus.innerHTML = '2FA включена';
            if (setupBtn) setupBtn.style.display = 'none';
        } else {
            if (twofaStatus) twofaStatus.innerHTML = '2FA не настроена';
            if (setupBtn) setupBtn.style.display = 'inline-block';
        }
        
        if (panel) panel.style.display = 'block';
    }
    
    hideUserPanel() {
        const panel = document.getElementById('userPanel');
        if (panel) panel.style.display = 'none';
    }
    
    showGameContent() {
        const gameContent = document.getElementById('gameContent');
        if (gameContent) gameContent.style.display = 'block';
    }
    
    hideGameContent() {
        const gameContent = document.getElementById('gameContent');
        if (gameContent) gameContent.style.display = 'none';
    }

    showAuthModal() {
        const modal = document.getElementById('authModal');
        if (modal) modal.style.display = 'flex';
    }

    hideAuthModal() {
        const modal = document.getElementById('authModal');
        if (modal) modal.style.display = 'none';
    }
}

// Модуль 2FA
class TwoFAManager {
    async setup() {
        try {
            const response = await fetch('/api/auth/enable-2fa', {
                method: 'POST',
                credentials: 'include'
            });
            
            const data = await response.json();
            
            if (response.ok) {
                document.getElementById('qrCode').innerHTML = `<img src="${data.qr_code}" alt="QR Code" style="max-width: 200px;">`;
                document.getElementById('secretKey').textContent = data.secret;
                document.getElementById('twofaModal').style.display = 'flex';
                this.backupCodes = data.backup_codes;
            } else {
                alert('Ошибка настройки 2FA: ' + (data.error || 'Неизвестная ошибка'));
            }
        } catch (error) {
            alert('Ошибка настройки 2FA: ' + error.message);
        }
    }

    async verify() {
        const code = document.getElementById('verifyCode').value;
        
        if (!code) {
            alert('Введите код из приложения');
            return;
        }
        
        try {
            const response = await fetch('/api/auth/verify-2fa', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'include',
                body: JSON.stringify({ code })
            });
            
            if (response.ok) {
                const codesList = document.getElementById('codesList');
                if (codesList) codesList.textContent = this.backupCodes.join('\n');
                document.getElementById('backupCodes').style.display = 'block';
                document.getElementById('twofaSetupContent').style.opacity = '0.5';
                alert('2FA успешно настроена! Сохраните резервные коды.');
            } else {
                alert('Неверный код');
            }
        } catch (error) {
            alert('Ошибка верификации: ' + error.message);
        }
    }

    async complete() {
        document.getElementById('twofaModal').style.display = 'none';
        // Обновляем информацию о пользователе
        setTimeout(() => {
            location.reload();
        }, 500);
    }
}

// Глобальные экземпляры
const auth = new AuthManager();
const twofa = new TwoFAManager();

// Функция переключения вкладок
function switchTab(tab) {
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    const tabs = document.querySelectorAll('.tab-btn');
    
    if (!loginForm || !registerForm) return;
    
    tabs.forEach(btn => btn.classList.remove('active'));
    
    if (tab === 'login') {
        loginForm.classList.add('active');
        registerForm.classList.remove('active');
        if (tabs[0]) tabs[0].classList.add('active');
    } else {
        loginForm.classList.remove('active');
        registerForm.classList.add('active');
        if (tabs[1]) tabs[1].classList.add('active');
    }
    
    // Очищаем ошибки и поля 2FA
    const loginError = document.getElementById('loginError');
    const regError = document.getElementById('regError');
    const login2faSection = document.getElementById('login2faSection');
    const login2faCode = document.getElementById('login2faCode');
    
    if (loginError) loginError.textContent = '';
    if (regError) regError.textContent = '';
    if (login2faSection) login2faSection.style.display = 'none';
    if (login2faCode) login2faCode.value = '';
}

// Закрытие модального окна при клике вне его
window.onclick = function(event) {
    const authModal = document.getElementById('authModal');
    const twofaModal = document.getElementById('twofaModal');
    
    if (event.target === authModal && authModal) {
        authModal.style.display = 'none';
    }
    if (event.target === twofaModal && twofaModal) {
        twofaModal.style.display = 'none';
    }
}

// Запуск проверки авторизации при загрузке
document.addEventListener('DOMContentLoaded', () => {
    // Скрываем игровой контент изначально
    const gameContent = document.getElementById('gameContent');
    if (gameContent) gameContent.style.display = 'none';
    
    // Проверяем авторизацию
    auth.checkAuth();
});