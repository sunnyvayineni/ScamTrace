/** A message bubble holding a fingerprint: every scam script leaves a trace we can match. */
export function Symbol({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true" className="symbol">
      <path className="bubble" d="M24 2.5a20.5 20.5 0 1 1-9.4 38.7L4.6 44.6l3.1-9.4A20.5 20.5 0 0 1 24 2.5Z" />
      <g fill="none" strokeWidth="3.1" strokeLinecap="round">
        <path className="ridge" d="M11.6 27.5v-3.6a12.4 12.4 0 0 1 24.8 0v3.6" />
        <path className="ridge" d="M17.8 32.4v-8.3a6.2 6.2 0 0 1 12.4 0v8.3" />
        <path className="core" d="M24 24.6v10.2" />
      </g>
    </svg>
  );
}

export function Logo() {
  return <span className="logo"><Symbol /><span className="wordmark">Scam<b>Trace</b></span></span>;
}
