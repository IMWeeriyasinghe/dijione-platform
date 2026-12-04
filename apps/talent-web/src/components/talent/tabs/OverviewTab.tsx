import type { TalentRequestOut } from "@dijione/contracts";
import { Card, CardContent } from "@dijione/design-system";
import { formatDate } from "@dijione/design-system";

function Fact({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-2">
      <dt className="text-dt-text-secondary">{label}</dt>
      <dd className="text-right font-medium text-dt-text-primary">{value}</dd>
    </div>
  );
}

/** Description, skills and notes beside a compact key-facts panel. The
 * stage-by-stage progress now lives in the request header stepper. */
export function OverviewTab({ request }: { request: TalentRequestOut }) {
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <CardContent className="pt-5">
          <h3 className="mb-2 text-sm font-semibold text-dt-text-primary">Description</h3>
          <p className="whitespace-pre-line text-sm text-dt-text-primary">
            {request.description || <span className="text-dt-text-secondary">No description provided.</span>}
          </p>

          {request.required_skills.length > 0 && (
            <div className="mt-5">
              <h3 className="mb-2 text-sm font-semibold text-dt-text-primary">Required skills</h3>
              <div className="flex flex-wrap gap-2">
                {request.required_skills.map((s) => (
                  <span
                    key={s}
                    className="rounded-full bg-dt-surface-warm px-2.5 py-1 text-xs font-medium text-dt-text-primary"
                  >
                    {s}
                  </span>
                ))}
              </div>
            </div>
          )}

          {request.notes && (
            <div className="mt-5">
              <h3 className="mb-2 text-sm font-semibold text-dt-text-primary">Notes</h3>
              <p className="whitespace-pre-line text-sm text-dt-text-primary">{request.notes}</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="self-start">
        <CardContent className="pt-4">
          <h3 className="mb-1 text-sm font-semibold text-dt-text-primary">Key facts</h3>
          <dl className="divide-y divide-dt-border text-sm">
            <Fact label="Seniority" value={request.seniority || "—"} />
            <Fact label="Location" value={request.location || "—"} />
            <Fact label="Engagement" value={request.engagement_type.replace("_", " ")} />
            <Fact
              label="Target start"
              value={request.target_start_date ? formatDate(request.target_start_date) : "—"}
            />
            <Fact label="Priority" value={request.priority || "—"} />
            <Fact label="Progress" value={`${Math.round(request.progress_percent)}%`} />
            <Fact label="Active candidates" value={request.active_application_count} />
          </dl>
        </CardContent>
      </Card>
    </div>
  );
}
