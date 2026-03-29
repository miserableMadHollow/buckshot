class BuckshotAssistant {


    constructor() {
        this.total = 8;      // всего патронов в стволе
        this.live = 4;       // боевых
        this.blanks = 4;     // холостых
        this.knownMask = []; // -1 = неизвестно, 0 = холостой, 1 = боевой
        this.history = [];
        this.sawActive = false; // активна ли пила
        
        this.init();
    }
    

    init() {

        // Привязка обработчиков
        document.getElementById('newGameBtn').addEventListener('click', () => this.newGame());
        document.getElementById('shootLiveBtn').addEventListener('click', () => this.registerShot('live'));
        document.getElementById('shootBlankBtn').addEventListener('click', () => this.registerShot('blank'));
        document.getElementById('phoneBtn').addEventListener('click', () => this.togglePhonePanel());
        document.getElementById('sawBtn').addEventListener('click', () => this.toggleSawPanel());
        document.getElementById('phoneLiveBtn').addEventListener('click', () => this.registerPhoneInfo('live'));
        document.getElementById('phoneBlankBtn').addEventListener('click', () => this.registerPhoneInfo('blank'));
        document.getElementById('sawIncreaseBtn').addEventListener('click', () => this.useSaw());
        document.getElementById('clearHistoryBtn').addEventListener('click', () => this.clearHistory());
        
        // Инициализация
        this.newGame();
    }
    

    newGame() {

        const total = parseInt(document.getElementById('total').value);
        const live = parseInt(document.getElementById('live').value);
        
        this.total = total;
        this.live = live;
        this.blanks = total - live;
        this.knownMask = new Array(total).fill(-1);
        this.history = [];
        this.sawActive = false;
        
        // Скрываем панели
        document.getElementById('phonePanel').classList.add('hidden');
        document.getElementById('sawPanel').classList.add('hidden');
        
        this.updateUI();
        this.addToHistory('🎮 Новая игра начата', 'system');
    }
    

    registerShot(type) {

        if (this.total === 0) {
            alert('Ствол пуст! Начните новую игру.');
            return;
        }
        
        // сохраняем вероятность перед выстрелом
        const prob = ((this.live / this.total) * 100).toFixed(1);
        
        if (type === 'live') {
            if (this.live === 0) {
                alert('Не может быть! Боевых патронов нет. Проверьте введенные данные.');
                return;
            }
            this.live--;
            this.addToHistory(`💥 ВЫСТРЕЛ: БОЕВОЙ (шанс был ${prob}%)`, 'live');
            
            // пила - нужно для логов
            if (this.sawActive) {
                this.addToHistory(`🔧 Пила активирована! Урон увеличен`, 'saw');
                this.sawActive = false;
            }
        } else {
            if (this.blanks === 0) {
                alert('Не может быть! Холостых патронов нет. Проверьте введенные данные.');
                return;
            }
            this.blanks--;
            this.addToHistory(`⚪ ВЫСТРЕЛ: ХОЛОСТОЙ (шанс был ${prob}%)`, 'blank');
        }
        
        this.total--;
        
        // удаляем первый патрон
        this.knownMask.shift();
        
        this.updateUI();
    }
    

    registerPhoneInfo(type) {

        const position = parseInt(document.getElementById('phonePosition').value);
        

        // проверка введенной позиции
        if (isNaN(position) || position < 0 || position >= this.total) {
            alert(`Введите корректную позицию от 0 до ${this.total - 1}`);
            return;
        }
        
        const isLive = (type === 'live');
        
        // проверка на противоречие
        if (this.knownMask[position] !== -1 && this.knownMask[position] !== (isLive ? 1 : 0)) {
            alert(`Внимание! Ранее на позиции ${position} был известен ${this.knownMask[position] === 1 ? 'боевой' : 'холостой'} патрон. Данные противоречат друг другу!`);
        }
        
        this.knownMask[position] = isLive ? 1 : 0;
        
        this.addToHistory(`📞 Телефон: патрон на позиции ${position} — ${isLive ? 'БОЕВОЙ' : 'ХОЛОСТОЙ'}`, 'phone');
        
        // обновление вероятности
        this.updateProbabilityFromKnown();
        
        this.updateUI();
        
        // Скрываем панель телефона
        document.getElementById('phonePanel').classList.add('hidden');
        document.getElementById('phonePosition').value = 0;
    }
    

    updateProbabilityFromKnown() {

        // подсчет патронов
        let knownLive = 0;
        let knownBlank = 0;
        let unknownCount = 0;
        
        for (let i = 0; i < this.knownMask.length; i++) {
            if (this.knownMask[i] === 1) knownLive++;
            else if (this.knownMask[i] === 0) knownBlank++;
            else unknownCount++;
        }
        
        // если все патроны известны, просто используем известные значения
        if (unknownCount === 0) {
            this.live = knownLive;
            this.blanks = knownBlank;
            this.total = this.live + this.blanks;
            return;
        }
        
        // Иначе сохраняем текущее количество известных и неизвестных
        // Но не меняем live/blanks автоматически, т.к. игрок мог ввести не всю информацию
    }
    

    useSaw() {

        if (this.sawActive) {
            alert('Пила уже активна!');
            return;
        }
        
        this.sawActive = true;
        this.addToHistory('🔧 ПИЛА: следующий боевой выстрел нанесет двойной урон', 'saw');
        this.updateUI();
        
        document.getElementById('sawPanel').classList.add('hidden');
    }
    

    togglePhonePanel() {

        const panel = document.getElementById('phonePanel');
        panel.classList.toggle('hidden');
        document.getElementById('sawPanel').classList.add('hidden');
    }
    

    toggleSawPanel() {

        const panel = document.getElementById('sawPanel');
        panel.classList.toggle('hidden');
        document.getElementById('phonePanel').classList.add('hidden');
    }
    

    addToHistory(text, type) {

        const timestamp = new Date().toLocaleTimeString();
        this.history.unshift({ text, type, timestamp });
        
        // Ограничиваем историю 30 записями - а зачем 
        if (this.history.length > 30) {
            this.history.pop();
        }
        
        this.renderHistory();
    }
    

    renderHistory() {

        const historyDiv = document.getElementById('historyList');
        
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
    

    updateUI() {

        // обновление количества патронов
        document.getElementById('liveCount').textContent = this.live;
        document.getElementById('blankCount').textContent = this.blanks;
        document.getElementById('totalCount').textContent = this.total;
        
        // обновление вероятности
        const prob = this.total > 0 ? (this.live / this.total * 100).toFixed(1) : 0;
        document.getElementById('probability').textContent = `${prob}%`;
        
        // обновление отображения патронов в стволе
        this.renderChamber();
        
        // смена цвета патрона при активной пиле
        const probElement = document.querySelector('.probability-value');
        if (this.sawActive) {
            probElement.style.textShadow = '0 0 20px rgba(245,158,11,0.8)';
            probElement.style.color = '#f59e0b';
        } else {
            probElement.style.textShadow = '0 0 20px rgba(255,170,68,0.5)';
            probElement.style.color = '#ffaa44';
        }
    }
    

    renderChamber() {
        
        const container = document.getElementById('ammoVisual');
        container.innerHTML = '';
        
        for (let i = 0; i < this.total; i++) {
            const slot = document.createElement('div');
            slot.className = 'ammo-slot';
            
            if (this.knownMask[i] === 1) {
                slot.innerHTML = '💀';
                slot.classList.add('live-known');
                slot.title = `Позиция ${i}: Боевой (известен)`;
            } else if (this.knownMask[i] === 0) {
                slot.innerHTML = '⚪';
                slot.classList.add('blank-known');
                slot.title = `Позиция ${i}: Холостой (известен)`;
            } else {
                slot.innerHTML = '❓';
                slot.classList.add('unknown');
                slot.title = `Позиция ${i}: Неизвестен`;
            }
            
            // визуальный индикатор первого патрона (следующий выстрел)
            if (i === 0) {
                slot.style.border = '2px solid #ffaa44';
                slot.style.transform = 'scale(1.05)';
                slot.title += ' ⬅️ СЛЕДУЮЩИЙ ВЫСТРЕЛ';
            }
            
            container.appendChild(slot);
        }
        
        // если ствол пуст
        if (this.total === 0) {
            container.innerHTML = '<div style="text-align:center; width:100%;">🔫 СТВОЛ ПУСТ</div>';
        }
    }
}

// Запуск приложения
const assistant = new BuckshotAssistant();