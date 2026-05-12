class BuckshotAssistant {
    constructor() {
        this.currentGameId = null;
        this.apiBaseUrl = '/api';
        this.history = [];
        
        this.init();
    }
    
    async init() {
        this.bindGameEvents();
        await this.checkApiConnection();
    }
    
    bindGameEvents() {
        const newGameBtn = document.getElementById('newGameBtn');
        const shootLiveBtn = document.getElementById('shootLiveBtn');
        const shootBlankBtn = document.getElementById('shootBlankBtn');
        const phoneBtn = document.getElementById('phoneBtn');
        const sawBtn = document.getElementById('sawBtn');
        const phoneLiveBtn = document.getElementById('phoneLiveBtn');
        const phoneBlankBtn = document.getElementById('phoneBlankBtn');
        const clearHistoryBtn = document.getElementById('clearHistoryBtn');
        
        if (newGameBtn) newGameBtn.addEventListener('click', () => this.newGame());
        if (shootLiveBtn) shootLiveBtn.addEventListener('click', () => this.registerShot('live'));
        if (shootBlankBtn) shootBlankBtn.addEventListener('click', () => this.registerShot('blank'));
        if (phoneBtn) phoneBtn.addEventListener('click', () => this.togglePhonePanel());
        if (sawBtn) sawBtn.addEventListener('click', () => this.useSaw());
        if (phoneLiveBtn) phoneLiveBtn.addEventListener('click', () => this.registerPhoneInfo('live'));
        if (phoneBlankBtn) phoneBlankBtn.addEventListener('click', () => this.registerPhoneInfo('blank'));
        if (clearHistoryBtn) clearHistoryBtn.addEventListener('click', () => this.clearHistory());
    }
    
    async apiRequest(endpoint, options = {}) {
        const response = await fetch(`${this.apiBaseUrl}${endpoint}`, {
            ...options,
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        });
        
        if (response.status === 401) {
            auth.showAuthModal();
            throw new Error('Unauthorized');
        }
        
        return response;
    }
    
    async checkApiConnection() {
        try {
            const response = await this.apiRequest('/health');
            if (response.ok) {
                const statusEl = document.getElementById('apiStatus');
                if (statusEl) {
                    statusEl.innerHTML = 'Подключено к API | Вы авторизованы';
                    statusEl.className = 'api-status online';
                }
                console.log('API connected');
            }
        } catch (error) {
            const statusEl = document.getElementById('apiStatus');
            if (statusEl) {
                statusEl.innerHTML = 'API недоступен. Запустите бэкенд: python run.py';
                statusEl.className = 'api-status offline';
            }
            console.error('API connection failed:', error);
        }
    }
    
    async newGame() {
        const totalInput = document.getElementById('total');
        const liveInput = document.getElementById('live');
        
        if (!totalInput || !liveInput) return;
        
        const total = parseInt(totalInput.value);
        const live = parseInt(liveInput.value);
        
        if (isNaN(total) || isNaN(live)) {
            alert('Введите корректные значения');
            return;
        }
        
        try {
            const response = await this.apiRequest('/game/create', {
                method: 'POST',
                body: JSON.stringify({ total, live })
            });
            
            if (!response.ok) throw new Error('Failed to create game');
            
            const data = await response.json();
            this.currentGameId = data.game_id;
            
            const gameIdSpan = document.getElementById('gameId');
            const gameInfoDiv = document.getElementById('gameInfo');
            
            if (gameIdSpan) gameIdSpan.textContent = this.currentGameId.substring(0, 8) + '...';
            if (gameInfoDiv) gameInfoDiv.style.display = 'block';
            
            await this.refreshGameState();
            
            this.history = [];
            this.renderHistory();
            
            this.addToHistory(`Новая игра начата (${total} патронов, ${live} боевых)`, 'system');
            
        } catch (error) {
            console.error('Error creating game:', error);
            if (error.message !== 'Unauthorized') {
                alert('Ошибка создания игры. Убедитесь, что бэкенд запущен.');
            }
        }
    }
    
    

    
    async refreshGameState() {
        if (!this.currentGameId) return;
        
        try {
            const response = await this.apiRequest(`/game/${this.currentGameId}`);
            if (!response.ok) throw new Error('Failed to get game state');
            
            const game = await response.json();
            
            const liveCount = document.getElementById('liveCount');
            const blankCount = document.getElementById('blankCount');
            const totalCount = document.getElementById('totalCount');
            const probabilityEl = document.getElementById('probability');
            
            if (liveCount) liveCount.textContent = game.live_remaining;
            if (blankCount) blankCount.textContent = game.blank_remaining;
            if (totalCount) totalCount.textContent = game.remaining;
            
            if (probabilityEl) {
                if (game.remaining > 0) {
                    const prob = game.current_probability.toFixed(1);
                    probabilityEl.textContent = `${prob}%`;
                } else {
                    probabilityEl.textContent = '0.0%';
                }
            }
            
            this.renderChamber(game.known_mask, game.remaining);
            
            if (game.status === 'finished') {
                this.addToHistory('Игра окончена! Магазин пуст.', 'system');
            }
            
        } catch (error) {
            console.error('Error refreshing game state:', error);
        }
    }
    
    async registerShot(type) {
        if (!this.currentGameId) {
            alert('Сначала начните новую игру');
            return;
        }
        
        try {
            const response = await this.apiRequest(`/game/${this.currentGameId}/shoot`, {
                method: 'POST',
                body: JSON.stringify({ position: 0, result: type })
            });
            
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Failed to register shot');
            }
            
            const result = await response.json();
            
            const resultText = result.result === 'live' ? 'БОЕВОЙ' : 'ХОЛОСТОЙ';
            this.addToHistory(`Выстрел: ${resultText} (шанс был ${result.probability.toFixed(1)}%)`, 
                            result.result);
            
            await this.refreshGameState();
            
        } catch (error) {
            console.error('Error registering shot:', error);
            alert(`Ошибка при регистрации выстрела: ${error.message}`);
        }
    }
    
    async registerPhoneInfo(type) {
        const positionInput = document.getElementById('phonePosition');
        const position = positionInput ? parseInt(positionInput.value) : 0;
        
        if (!this.currentGameId) {
            alert('Сначала начните новую игру');
            return;
        }
        
        if (isNaN(position)) {
            alert('Введите корректную позицию');
            return;
        }
        
        try {
            const response = await this.apiRequest(`/game/${this.currentGameId}/phone`, {
                method: 'POST',
                body: JSON.stringify({ position: position, result: type })
            });
            
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Failed to register phone info');
            }
            
            const result = await response.json();
            
            this.addToHistory(
                `📱 Телефон: патрон на позиции ${position} — ${result.result === 'live' ? 'БОЕВОЙ 💀' : 'ХОЛОСТОЙ ⚪'}`, 
                'phone'
            );
            
            const phonePanel = document.getElementById('phonePanel');
            if (phonePanel) phonePanel.classList.add('hidden');
            
            await this.refreshGameState();
            
        } catch (error) {
            console.error('Error registering phone info:', error);
            alert(`Ошибка: ${error.message}`);
        }
    }
    
    async useSaw() {
        if (!this.currentGameId) {
            alert('Сначала начните новую игру');
            return;
        }
        
        try {
            const response = await this.apiRequest(`/game/${this.currentGameId}/saw`, {
                method: 'POST'
            });
            
            if (!response.ok) throw new Error('Failed to register saw');
            
            this.addToHistory(`Использована пила`, 'saw');
            
        } catch (error) {
            console.error('Error registering saw:', error);
            alert('Ошибка при регистрации пилы');
        }
    }
    
    togglePhonePanel() {
        const panel = document.getElementById('phonePanel');
        if (panel) panel.classList.toggle('hidden');
    }
    
    addToHistory(text, type) {
        const timestamp = new Date().toLocaleTimeString();
        this.history.unshift({ text, type, timestamp });
        
        if (this.history.length > 30) {
            this.history.pop();
        }
        
        this.renderHistory();
    }
    
    renderHistory() {
        const historyDiv = document.getElementById('historyList');
        
        if (!historyDiv) return;
        
        if (this.history.length === 0) {
            historyDiv.innerHTML = '<div class="history-empty">Пока ничего не произошло. Начните игру!</div>';
            return;
        }
        
        historyDiv.innerHTML = this.history.map(item => `
            <div class="history-item ${item.type}">
                <span>${item.text}</span>
                <span class="history-time">${item.timestamp}</span>
            </div>
        `).join('');
    }
    
    clearHistory() {
        this.history = [];
        this.renderHistory();
    }
    
    renderChamber(knownMask, remaining) {
        const container = document.getElementById('ammoVisual');
        if (!container) return;
        
        container.innerHTML = '';
        
        if (remaining === 0) {
            container.innerHTML = '<div style="text-align:center; width:100%;">СТВОЛ ПУСТ</div>';
            return;
        }
        
        for (let i = 0; i < remaining; i++) {
            const slot = document.createElement('div');
            slot.className = 'ammo-slot';
            
            if (i === 0) {
                slot.classList.add('first');
            }
            
            if (knownMask && i < knownMask.length && knownMask[i] === 1) {
                slot.innerHTML = '💀';
                slot.classList.add('live-known');
                slot.title = `Позиция ${i}: Боевой (известен)`;
            } else if (knownMask && i < knownMask.length && knownMask[i] === 0) {
                slot.innerHTML = '⚪';
                slot.classList.add('blank-known');
                slot.title = `Позиция ${i}: Холостой (известен)`;
            } else {
                slot.innerHTML = '❓';
                slot.classList.add('unknown');
                slot.title = `Позиция ${i}: Неизвестен`;
            }
            
            container.appendChild(slot);
        }
    }
}

// Запуск приложения
const assistant = new BuckshotAssistant();