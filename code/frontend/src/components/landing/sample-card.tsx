interface SampleCardProps {
  name: string;
  category: string;
  whyForYou: string;
  trust: number;
  productivity: number;
  ease: number;
}

/**
 * Static preview of a recommendation card on the landing page.
 *
 * Shape mirrors the real authenticated dashboard card (SC-007) but with
 * editorial copy and no interactivity — visitors aren't logged in, so
 * the card is illustrative. Clicking a real card would require auth.
 */
export function SampleCard({
  name,
  category,
  whyForYou,
  trust,
  productivity,
  ease,
}: SampleCardProps) {
  return (
    <article className="rounded-lg border bg-card p-5 text-card-foreground shadow-sm">
      <header className="flex items-baseline justify-between">
        <h3 className="text-base font-semibold">{name}</h3>
        <span className="text-xs uppercase tracking-wide text-muted-foreground">{category}</span>
      </header>
      <p className="mt-3 border-l-2 border-primary/40 pl-3 text-sm italic text-primary">
        {whyForYou}
      </p>
      <dl className="mt-4 grid grid-cols-3 gap-3 text-xs">
        <ScoreCell label="Trust" value={trust} />
        <ScoreCell label="Productivity" value={productivity} />
        <ScoreCell label="Ease" value={ease} />
      </dl>
    </article>
  );
}

function ScoreCell({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <dt className="uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd
        className="mt-1 font-mono"
        role="meter"
        aria-valuenow={value}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`${label} score`}
      >
        {value}
      </dd>
    </div>
  );
}
