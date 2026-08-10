"use client";

import { ConnectButton } from "@rainbow-me/rainbowkit";
import { ArrowRight, CandlestickChart, Scale, ShieldCheck } from "lucide-react";
import { appSpec } from "@/lib/domain-spec";
import { contractAddress } from "@/lib/deployment";

const quotes = [["LON-01","1.08421","1.08429","18ms"],["FRA-03","1.08419","1.08431","24ms"],["NYC-02","1.08423","1.08434","31ms"]];

export function BestFXLanding() {
  return (
    <main className="fx-landing" data-landing="bestfx-benchmark-blotter" data-palette="18-bestfx-colorhunt-combination">
      <header className="fx-header">
        <a href="./" className="fx-brand"><CandlestickChart/><b>BestFX</b><span>EXECUTION QUALITY</span></a>
        <ConnectButton showBalance={false}/>
      </header>
      <section className="fx-hero">
        <article className="fx-copy">
          <p>{appSpec.kicker}</p><h1>Price the fill against<br/>the <span>whole market.</span></h1>
          <p className="fx-lede">{appSpec.description}</p>
          <small><ShieldCheck size={14}/> Contract {contractAddress.slice(0,8)}...{contractAddress.slice(-6)}</small>
        </article>
        <div className="fx-terminal" aria-label="Venue benchmark preview">
          <header><span>EUR / USD</span><b>BENCHMARK WINDOW 09:42:18 UTC</b><i>LIVE</i></header>
          <div className="fx-band"><span>1.08438</span><div><i/><b>Customer fill 1.08427</b><i/></div><span>1.08416</span></div>
          <table><thead><tr><th>Venue</th><th>Bid</th><th>Ask</th><th>Age</th></tr></thead><tbody>{quotes.map(row=><tr key={row[0]}>{row.map(value=><td key={value}>{value}</td>)}</tr>)}</tbody></table>
          <footer><Scale size={17}/><span>DEVIATION</span><b>+0.7 BPS</b><strong>WITHIN POLICY</strong></footer>
          <a className="fx-command" href="./app/"><span>EXEC / OPEN</span><b>Open the benchmark book</b><ArrowRight size={17}/></a>
        </div>
      </section>
      <section className="fx-method" id="method"><header><span>THREE-PART EXECUTION PROOF</span><h2>A sourced band, not a convenient quote.</h2></header><ol>{appSpec.steps.map(([number,title,copy])=><li key={number}><b>{number}</b><h3>{title}</h3><p>{copy}</p></li>)}</ol></section>
    </main>
  );
}
