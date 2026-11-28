// Trading Signals UI - TypeScript

interface SignalData {
  signal: string;
  entry: number | null;
  tp: number | null;
  sl: number | null;
  strength: number;
  symbol?: string;
  position_size?: number;
  risk_amount?: number;
  potential_profit?: number;
  source: string;
}

interface PriceData {
  price: number;
  symbol: string;
  source: string;
}

class TradingSignalsApp {
  private priceDisplay: HTMLElement;
  private sourceDisplay: HTMLElement;
  private signalType: HTMLElement;
  private entryPrice: HTMLElement;
  private tpPrice: HTMLElement;
  private slPrice: HTMLElement;
  private signalStrength: HTMLElement;
  private currentSymbol: 'BTC/USDT' | 'XAU/USDT' = 'BTC/USDT';
  private btcButton: HTMLButtonElement;
  private goldButton: HTMLButtonElement;
  private statusDot: HTMLElement;
  private statusText: HTMLElement;
  private terminalFeed: HTMLElement;
  private strengthFill: HTMLElement;
  private rrDisplay: HTMLElement;
  private feedPrev: HTMLButtonElement;
  private feedNext: HTMLButtonElement;
  private feedPage: HTMLElement;
  private lastAlertKey = '';
  private feedLines: string[] = [];
  private feedPageIndex = 0;
  private readonly feedPageSize = 5;

  constructor() {
    this.priceDisplay = document.getElementById('price-display') as HTMLElement;
    this.sourceDisplay = document.getElementById('source-display') as HTMLElement;
    this.signalType = document.getElementById('signal-type') as HTMLElement;
    this.entryPrice = document.getElementById('entry-price') as HTMLElement;
    this.tpPrice = document.getElementById('tp-price') as HTMLElement;
    this.slPrice = document.getElementById('sl-price') as HTMLElement;
    this.signalStrength = document.getElementById('signal-strength') as HTMLElement;
    this.btcButton = document.getElementById('symbol-btc') as HTMLButtonElement;
    this.goldButton = document.getElementById('symbol-gold') as HTMLButtonElement;
    this.statusDot = document.getElementById('status-dot') as HTMLElement;
    this.statusText = document.getElementById('status-text') as HTMLElement;
    this.terminalFeed = document.getElementById('terminal-feed') as HTMLElement;
    this.strengthFill = document.getElementById('strength-fill') as HTMLElement;
    this.rrDisplay = document.getElementById('rr-display') as HTMLElement;
    this.feedPrev = document.getElementById('feed-prev') as HTMLButtonElement;
    this.feedNext = document.getElementById('feed-next') as HTMLButtonElement;
    this.feedPage = document.getElementById('feed-page') as HTMLElement;

    this.init();
  }

  private init(): void {
    this.bindSymbolButtons();
    this.bindFeedPagination();
    this.setActiveButton(this.currentSymbol);
    this.updateData();
    setInterval(() => this.updateData(), 1000);
  }

  private bindFeedPagination(): void {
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

  private bindSymbolButtons(): void {
    this.btcButton.addEventListener('click', async () => {
      await this.setSymbol('BTC/USDT');
    });

    this.goldButton.addEventListener('click', async () => {
      await this.setSymbol('XAU/USDT');
    });
  }

  private async setSymbol(symbol: 'BTC/USDT' | 'XAU/USDT'): Promise<void> {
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

  private setActiveButton(symbol: 'BTC/USDT' | 'XAU/USDT'): void {
    if (symbol === 'BTC/USDT') {
      this.btcButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-green-100 text-green-800';
      this.goldButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-gray-100 text-gray-800';
    } else {
      this.btcButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-gray-100 text-gray-800';
      this.goldButton.className = 'text-xl font-semibold px-4 py-2 rounded bg-green-100 text-green-800';
    }
  }

  private async fetchData<T>(url: string): Promise<T | null> {
    try {
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('Fetch error:', error);
      return null;
    }
  }

  private async updateData(): Promise<void> {
    const symbolAtRequest = this.currentSymbol;
    this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
    this.statusText.textContent = 'Live';

    const [priceData, signalData] = await Promise.all([
      this.fetchData<PriceData>(`/api/price?symbol=${encodeURIComponent(symbolAtRequest)}`),
      this.fetchData<SignalData>(`/api/signal?symbol=${encodeURIComponent(symbolAtRequest)}`)
    ]);

    if (symbolAtRequest !== this.currentSymbol) {
      return;
    }

    if (priceData) {
      this.priceDisplay.textContent = `${priceData.symbol}: $${priceData.price}`;
      this.sourceDisplay.textContent = `Source: ${priceData.source}`;
      this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
      this.statusText.textContent = 'Live';
    } else {
      this.priceDisplay.textContent = 'Error loading price';
      this.sourceDisplay.textContent = 'Source: Error';
      this.statusDot.className = 'w-2.5 h-2.5 rounded-full bg-red-500';
      this.statusText.textContent = 'Connection issue';
    }

    if (signalData && signalData.signal !== 'NONE') {
      this.signalType.textContent = signalData.signal;
      this.signalType.className = `text-3xl font-bold px-4 py-2 rounded ${
        signalData.signal === 'BUY' ? 'bg-green-100 text-green-800' :
        signalData.signal === 'SELL' ? 'bg-red-100 text-red-800' :
        'bg-gray-100 text-gray-800'
      }`;

      this.entryPrice.textContent = signalData.entry ? `$${signalData.entry}` : '$--';
      this.tpPrice.textContent = signalData.tp ? `$${signalData.tp}` : '$--';
      this.slPrice.textContent = signalData.sl ? `$${signalData.sl}` : '$--';
      this.signalStrength.textContent = `Strength ${signalData.strength}/5`;
      this.updateStrength(signalData.strength);
      this.updateRiskReward(signalData.entry, signalData.tp, signalData.sl);
      this.pushTerminalFeed(symbolAtRequest, priceData, signalData);
      this.maybeAlert(signalData, symbolAtRequest);
    } else {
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

  private pushTerminalFeed(symbol: string, priceData: PriceData | null, signalData: SignalData | null): void {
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

  private renderFeedPage(): void {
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

  private maybeAlert(signalData: SignalData, symbol: string): void {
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
    } catch {
      // ignore audio errors
    }
  }

  private updateStrength(strength: number): void {
    const safe = Math.max(0, Math.min(5, strength || 0));
    const percent = (safe / 5) * 100;
    this.strengthFill.style.width = `${percent}%`;
    if (safe >= 4) {
      this.strengthFill.className = 'h-2 rounded-full bg-emerald-400';
    } else if (safe >= 2) {
      this.strengthFill.className = 'h-2 rounded-full bg-amber-400';
    } else {
      this.strengthFill.className = 'h-2 rounded-full bg-slate-500';
    }
  }

  private updateRiskReward(entry: number | null, tp: number | null, sl: number | null): void {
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
