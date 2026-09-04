import { TradingViewChart } from "@/components/market/TradingViewChart";
import { appConfig } from "@/lib/config";

export default function Home() {
  return (
    <main className="shell">
      <header className="header">
        <div>
          <p className="eyebrow">BTC Analytics · P1 bootstrap</p>
          <h1>{appConfig.symbol}</h1>
          <p className="lede">
            Observer → détecter → contextualiser → mesurer l’après.
          </p>
        </div>
        <span className="badge">Binance Spot</span>
      </header>

      <section className="panel">
        <div className="panelHeader">
          <div>
            <h2>Market</h2>
            <p>TradingView Lightweight Charts™ est intégré. Les données réelles arrivent en P2/P3.</p>
          </div>
          <span className="badge muted">No trading</span>
        </div>
        <TradingViewChart />
      </section>

      <section className="grid">
        <article className="panel compact">
          <h3>Backend</h3>
          <code>GET /api/v1/health/live</code>
        </article>
        <article className="panel compact">
          <h3>Scope</h3>
          <p>Pas de stratégie, backtest, scanner ou ML.</p>
        </article>
      </section>

      <footer className="footer">
        Charts by{" "}
        <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">
          TradingView
        </a>
      </footer>
    </main>
  );
}
