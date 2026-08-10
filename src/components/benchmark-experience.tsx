"use client";

import { ConnectButton } from "@rainbow-me/rainbowkit";
import {
  ArrowDown,
  ArrowUpRight,
  AudioWaveform,
  BookOpen,
  CandlestickChart,
  Check,
  CircleDot,
  Clock3,
  ExternalLink,
  KeyRound,
  LoaderCircle,
  Radio,
  Satellite,
  Search,
  Shield,
  TicketCheck,
  WalletCards,
  Waves,
} from "lucide-react";
import { appSpec } from "@/lib/domain-spec";
import { contractAddress, contractExplorerUrl } from "@/lib/deployment";
import { ContractField, useDomainRuntime } from "@/lib/domain-runtime";

export function BestFXBenchmark() {
  const desk = useDomainRuntime();
  return (
    <main
      className="benchmark-site"
      id="top"
      data-landing="quiet-execution-benchmark"
      data-palette="18-bestfx-colorhunt-combination"
      data-design-reference={appSpec.reference}
    >
      <header className="benchmark-nav">
        <a className="benchmark-brand" href="../">
          <CandlestickChart size={20} />
          <b>{appSpec.brand}</b>
          <span>EXECUTION QUALITY</span>
        </a>
        <div className="benchmark-wallet">
          <ConnectButton showBalance={false} />
        </div>
      </header>
      <section className="benchmark-hero">
        <div className="benchmark-hero-copy">
          <p className="benchmark-kicker">
            <CircleDot size={14} /> {appSpec.kicker}
          </p>
          <h1>{appSpec.brand}</h1>
          <h2>{appSpec.headline}</h2>
          <p className="benchmark-lede">{appSpec.description}</p>
          <div className="benchmark-hero-actions">
            <a href="./">
              {appSpec.primary} <ArrowDown size={16} />
            </a>
            <a href={contractExplorerUrl} target="_blank" rel="noreferrer">
              Verified contract <ArrowUpRight size={16} />
            </a>
          </div>
        </div>
        <aside className="benchmark-signal">
          <span>
            <Radio size={14} /> Studionet live
          </span>
          <b>
            {contractAddress.slice(0, 8)}...{contractAddress.slice(-6)}
          </b>
          <small>Source-verified deployment</small>
        </aside>
        <figure className="benchmark-dashboard">
          <div className="benchmark-media">
            <video src={appSpec.media} autoPlay muted loop playsInline />
            <span className="benchmark-media-grid" />
          </div>
          <figcaption>
            <span>EUR / USD</span>
            <b>Venue-sourced band</b>
            <CandlestickChart size={24} />
          </figcaption>
        </figure>
      </section>
      <section className="benchmark-workflow" id="workflow">
        <header>
          <span>Execution method</span>
          <h2>Measure the fill, not the promise.</h2>
          <p>{appSpec.workspaceCopy}</p>
        </header>
        <div className="benchmark-steps">
          {appSpec.steps.map(([number, title, copy]) => (
            <article key={number}>
              <span>{number}</span>
              <h3>{title}</h3>
              <p>{copy}</p>
              <i />
            </article>
          ))}
        </div>
        <dl className="benchmark-stats">
          {appSpec.stats.map(([value, label]) => (
            <div key={label}>
              <dt>{value}</dt>
              <dd>{label}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section className="benchmark-studio" id="studio">
        <header className="benchmark-studio-head">
          <div>
            <span>Execution desk</span>
            <h2>{appSpec.workspace}</h2>
          </div>
          <a href={contractExplorerUrl}>
            Audit trail <ExternalLink size={14} />
          </a>
        </header>
        <div
          className="benchmark-workarea"
          data-contract-surface="benchmark-quiet-financial-benchmark"
        >
          <aside className="benchmark-operations">
            <label htmlFor="benchmark-command">Mandate</label>
            <select
              id="benchmark-command"
              value={desk.activeWrite}
              onChange={(event) => desk.chooseWrite(event.target.value)}
            >
              {desk.writes.map((action, index) => (
                <option key={action.name} value={action.name}>
                  {String(index + 1).padStart(2, "0")} / {action.label}
                </option>
              ))}
            </select>
            <p>Choose one execution instruction for the live statement.</p>
          </aside>
          <article className="benchmark-composer">
            <table className="benchmark-ladder">
              <thead>
                <tr>
                  <th>Venue</th>
                  <th>Bid</th>
                  <th>Ask</th>
                  <th>Age</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Awaiting mandate</td>
                  <td>--</td>
                  <td>--</td>
                  <td>--</td>
                </tr>
                <tr>
                  <td>Benchmark band</td>
                  <td colSpan={3}>Not computed</td>
                </tr>
              </tbody>
            </table>
            <form onSubmit={desk.submitWrite}>
              <header>
                <h3>{desk.writeAction.label}</h3>
                <p>{desk.writeAction.description}</p>
              </header>
              <div className="benchmark-fields">
                {desk.writeAction.fields.map((field) => (
                  <ContractField
                    key={field.name}
                    prefix="benchmark"
                    field={field}
                    value={desk.writeValues[field.name] ?? ""}
                    onChange={(value) => desk.setWriteField(field.name, value)}
                  />
                ))}
              </div>
              <button
                className="benchmark-sign"
                type="submit"
                disabled={!desk.connected || desk.status.stage === "finalizing"}
              >
                {desk.status.stage === "finalizing" ? (
                  <LoaderCircle className="spin" size={17} />
                ) : desk.status.stage === "finalized" ? (
                  <Check size={17} />
                ) : (
                  <WalletCards size={17} />
                )}{" "}
                {desk.status.stage === "finalizing"
                  ? "Awaiting consensus"
                  : desk.connected
                    ? "Sign on Studionet"
                    : "Connect wallet to sign"}
              </button>
              {desk.status.error ? (
                <p className="benchmark-error" role="alert">
                  {desk.status.error}
                </p>
              ) : null}
              {desk.status.hash ? (
                <a
                  className="benchmark-tx"
                  href={
                    "https://explorer-studio.genlayer.com/transactions/" +
                    desk.status.hash
                  }
                  target="_blank"
                  rel="noreferrer"
                >
                  Transaction {desk.status.hash.slice(0, 12)}...{" "}
                  <ArrowUpRight size={14} />
                </a>
              ) : null}
            </form>
          </article>
          <aside className="benchmark-inspector">
            <header>
              <Search size={18} />
              <span>Statement lenses</span>
            </header>
            <label className="benchmark-lens">
              Read model
              <select
                value={desk.activeRead}
                onChange={(event) => desk.chooseRead(event.target.value)}
              >
                {desk.reads.map((action) => (
                  <option key={action.name} value={action.name}>
                    {action.label}
                  </option>
                ))}
              </select>
            </label>
            <form onSubmit={desk.inspect}>
              {desk.readAction.fields.map((field) => (
                <ContractField
                  key={field.name}
                  prefix="benchmark"
                  field={field}
                  value={desk.readValues[field.name] ?? ""}
                  onChange={(value) => desk.setReadField(field.name, value)}
                />
              ))}
              <button className="benchmark-inspect">Inspect statement</button>
            </form>
            <div className="benchmark-result" aria-live="polite">
              {desk.readState.error ? (
                <p className="benchmark-error">{desk.readState.error}</p>
              ) : desk.readState.data !== undefined ? (
                <pre>{JSON.stringify(desk.readState.data, null, 2)}</pre>
              ) : (
                <p>
                  Select a lens, provide its identifier, and inspect verified
                  on-chain state.
                </p>
              )}
            </div>
          </aside>
        </div>
      </section>
      <footer className="benchmark-footer">
        <div>
          <b>{appSpec.brand}</b>
          <span>Built on GenLayer Studionet</span>
        </div>
        <p>Design direction: {appSpec.reference}</p>
        <a href="../">
          Landing page <ArrowUpRight size={14} />
        </a>
      </footer>
    </main>
  );
}
