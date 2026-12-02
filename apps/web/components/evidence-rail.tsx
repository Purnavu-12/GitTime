import { StatusPill } from "@/components/status-pill";

export function EvidenceRail({ selectedSha, parentCount = 0 }: { selectedSha?: string; parentCount?: number }) {
  return (
    <div className="xl:sticky xl:top-28">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-[11px] font-medium uppercase tracking-wider text-text-tertiary">Repository facts</h2>
        <StatusPill>Git only</StatusPill>
      </div>
      {selectedSha ? (
        <div className="mt-5 space-y-5">
          <div><p className="text-[12px] text-text-tertiary">Selected commit</p><code className="mt-1 block break-all text-[13px] text-accent">{selectedSha}</code></div>
          <div><p className="text-[12px] text-text-tertiary">Ancestry</p><p className="mt-1 text-[13px] text-text-secondary">{parentCount === 0 ? "Root commit" : `${parentCount} parent ${parentCount === 1 ? "link" : "links"}`}</p></div>
          <div className="rounded-card border border-border-subtle bg-surface-1 p-4">
            <p className="text-[13px] font-medium">No generated rationale</p>
            <p className="mt-1 text-[12px] leading-[18px] text-text-tertiary">This slice shows facts read directly from git. It does not accept model keys or invent an explanation.</p>
          </div>
        </div>
      ) : (
        <p className="mt-4 max-w-sm text-[13px] leading-[20px] text-text-tertiary">Select a commit to inspect its stable identifier and parent links. Press J or K to move through the table.</p>
      )}
    </div>
  );
}
