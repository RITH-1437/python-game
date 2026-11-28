"use strict";
// Trading Signals UI - TypeScript
class TradingSignalsApp {
    constructor() {
        this.currentSymbol = 'BTC/USDT';
        this.lastAlertKey = '';
        this.feedLines = [];
        this.feedPageIndex = 0;
        this.feedPageSize = 5;
        this.priceDisplay = document.getElementById('price-display');
        this.sourceDisplay = document.getElementById('source-display');
        this.signalType = document.getElementById('signal-type');
        this.entryPrice = document.getElementById('entry-price');
        this.tpPrice = document.getElementById('tp-price');
        this.slPrice = document.getElementById('sl-price');
        this.signalStrength = document.getElementById('signal-strength');
        this.btcButton = document.getElementById('symbol-btc');
        this.goldButton = document.getElementById('symbol-gold');
        this.statusDot = document.getElementById('status-dot');
        this.statusText = document.getElementById('status-text');
        this.terminalFeed = document.getElementById('terminal-feed');
        this.strengthFill = document.getElementById('strength-fill');
        this.rrDisplay = document.getElementById('rr-display');
        this.feedPrev = document.getElementById('feed-prev');
        this.feedNext = document.getElementById('feed-next');
        this.feedPage = document.getElementById('feed-page');
        this.init();
    }
    init() {
        this.bindSymbolButtons();
        this.bindFeedPagination();
        this.setActiveButton(this.currentSymbol);
        this.updateData();
        setInterval(() => this.updateData(), 1000);
    }
    bindFeedPagination() {
        this.feedPrev.addEventListener('click', () => {
            if (this.feedPageIndex > 0) {
                this.feedPageIndex -= 1;
                this.renderFeedPage();
            }
        });
        this.feedNext.addEventListener('click', () => {
            const totalPages = Math.max(1, Math.ceil(this.feedLines.length / this.feedPageSize));
            if (this.feedPageIndex < totalPages - 1) {
                this.feedPageIndex += 1;
                this.renderFeedPage();
            }
        });
    }
    bindSymbolButtons() {
        this.btcButton.addEventListener('click', async () => {
            await this.setSymbol('BTC/USDT');
        });
        this.goldButton.addEventListener('click', async () => {
            await this.setSymbol('XAU/USDT');
        });
    }
    async setSymbol(symbol) {
        if (this.currentSymbol === symbol) {
            return;
        }
        this.currentSymbol = symbol;
        this.setActiveButton(symbol);
        this.priceDisplay.textContent = `${symbol}: switching...`;
        this.signalType.textContent = 'Updating';
        this.signalType.className = 'text-3xl font-bold px-4 py-2 rounded bg-gray-100 text-gray-800';
        await this.updateData();
    }
    setActiveButton(symbol) {
        if (symbol === 'BTC/USDT') {
            this.btcButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-green-100 text-green-800';
            this.goldButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-gray-100 text-gray-800';
        }
        else {
            this.btcButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-gray-100 text-gray-800';
            this.goldButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-green-100 text-green-800';
        }
    }
    async fetchData(url) {
        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        }
        catch (error) {
            console.error('Fetch error:', error);
            return null;
        }
    }
    async updateData() {
        const symbolAtRequest = this.currentSymbol;
        this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
        this.statusText.textContent = 'Live';
        const [priceData, signalData] = await Promise.all([
            this.fetchData(`/api/price?symbol=${encodeURIComponent(symbolAtRequest)}`),
            this.fetchData(`/api/signal?symbol=${encodeURIComponent(symbolAtRequest)}`)
        ]);
        if (symbolAtRequest !== this.currentSymbol) {
            return;
        }
        if (priceData) {
            this.priceDisplay.textContent = `${priceData.symbol}: $${priceData.price}`;
            this.sourceDisplay.textContent = `Source: ${priceData.source}`;
            this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
            this.statusText.textContent = 'Live';
        }
        else {
            this.priceDisplay.textContent = 'Error loading price';
            this.sourceDisplay.textContent = 'Source: Error';
            this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-red-500';
            this.statusText.textContent = 'Connection issue';
        }
        if (signalData && signalData.signal !== 'NONE') {
            this.signalType.textContent = signalData.signal;
            this.signalType.className = `text-3xl font-bold px-4 py-2 rounded ${signalData.signal === 'BUY' ? 'bg-green-100 text-green-800' :
                signalData.signal === 'SELL' ? 'bg-red-100 text-red-800' :
                    'bg-gray-100 text-gray-800'}`;
            this.entryPrice.textContent = signalData.entry ? `$${signalData.entry}` : '$--';
            this.tpPrice.textContent = signalData.tp ? `$${signalData.tp}` : '$--';
            this.slPrice.textContent = signalData.sl ? `$${signalData.sl}` : '$--';
            this.signalStrength.textContent = `Strength ${signalData.strength}/5`;
            this.updateStrength(signalData.strength);
            this.updateRiskReward(signalData.entry, signalData.tp, signalData.sl);
            this.pushTerminalFeed(symbolAtRequest, priceData, signalData);
            this.maybeAlert(signalData, symbolAtRequest);
        }
        else {
            this.signalType.textContent = 'No Signal';
            this.signalType.className = 'text-3xl font-bold px-4 py-2 rounded bg-gray-100 text-gray-800';
            this.entryPrice.textContent = '$--';
            this.tpPrice.textContent = '$--';
            this.slPrice.textContent = '$--';
            this.signalStrength.textContent = 'Waiting for confirmation';
            this.updateStrength(0);
            this.rrDisplay.textContent = 'Risk/Reward: --';
            this.pushTerminalFeed(symbolAtRequest, priceData, signalData);
        }
    }
    pushTerminalFeed(symbol, priceData, signalData) {
        const now = new Date();
        const time = now.toLocaleTimeString();
        const priceText = priceData ? `${priceData.price}` : 'N/A';
        const signalText = signalData ? signalData.signal : 'N/A';
        const entryText = signalData && signalData.entry ? signalData.entry.toString() : '--';
        const tpText = signalData && signalData.tp ? signalData.tp.toString() : '--';
        const slText = signalData && signalData.sl ? signalData.sl.toString() : '--';
        const line = `[${time}] ${symbol} | Price: ${priceText} | Signal: ${signalText} | Entry: ${entryText} | TP: ${tpText} | SL: ${slText}`;
        this.feedLines.unshift(line);
        this.feedLines = this.feedLines.slice(0, 100);
        this.feedPageIndex = 0;
        this.renderFeedPage();
    }
    renderFeedPage() {
        const totalPages = Math.max(1, Math.ceil(this.feedLines.length / this.feedPageSize));
        if (this.feedPageIndex > totalPages - 1) {
            this.feedPageIndex = totalPages - 1;
        }
        const start = this.feedPageIndex * this.feedPageSize;
        const end = start + this.feedPageSize;
        const pageLines = this.feedLines.slice(start, end);
        this.terminalFeed.textContent = pageLines.length > 0 ? pageLines.join('\n') : 'Waiting for data...';
        this.feedPage.textContent = `Page ${this.feedPageIndex + 1}/${totalPages}`;
        this.feedPrev.disabled = this.feedPageIndex === 0;
        this.feedNext.disabled = this.feedPageIndex >= totalPages - 1;
    }
    maybeAlert(signalData, symbol) {
        if (!['BUY', 'SELL'].includes(signalData.signal)) {
            return;
        }
        const alertKey = `${symbol}-${signalData.signal}-${signalData.entry}-${signalData.tp}-${signalData.sl}`;
        if (alertKey === this.lastAlertKey) {
            return;
        }
        this.lastAlertKey = alertKey;
        const message = `${signalData.signal} signal on ${symbol}\nEntry: ${signalData.entry}\nTP: ${signalData.tp}\nSL: ${signalData.sl}`;
        window.alert(message);
        try {
            const audio = new Audio('data:audio/wav;base64,UklGRlQAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQAAAAA=');
            void audio.play();
        }
        catch {
            // ignore audio errors
        }
    }
    updateStrength(strength) {
        const safe = Math.max(0, Math.min(5, strength || 0));
        const percent = (safe / 5) * 100;
        this.strengthFill.style.width = `${percent}%`;
        if (safe >= 4) {
            this.strengthFill.className = 'h-2 rounded-full bg-emerald-400';
        }
        else if (safe >= 2) {
            this.strengthFill.className = 'h-2 rounded-full bg-amber-400';
        }
        else {
            this.strengthFill.className = 'h-2 rounded-full bg-slate-500';
        }
    }
    updateRiskReward(entry, tp, sl) {
        if (!entry || !tp || !sl) {
            this.rrDisplay.textContent = 'Risk/Reward: --';
            return;
        }
        const reward = Math.abs(tp - entry);
        const risk = Math.abs(entry - sl);
        if (risk <= 0) {
            this.rrDisplay.textContent = 'Risk/Reward: --';
            return;
        }
        const rr = (reward / risk).toFixed(2);
        this.rrDisplay.textContent = `Risk/Reward: 1:${rr}`;
    }
}
// Initialize the app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new TradingSignalsApp();
});
