/**
 * Renders the AI risk assessment card. Colour-coded header by risk level, with
 * every reasoning dimension surfaced for the QA reviewer.
 */
function Item({ label, children }) {
  if (!children) return null;
  return (
    <div className="risk-item">
      <div className="k">{label}</div>
      <div className="v">{children}</div>
    </div>
  );
}

export default function RiskAssessment({ risk }) {
  if (!risk) return null;

  const level = risk.risk_level || 'Medium';
  const confidence =
    typeof risk.confidence_score === 'number'
      ? Math.round(risk.confidence_score * 100)
      : null;

  return (
    <div className="risk-card">
      <div className={`risk-head ${level}`}>
        <div>
          <div className="label">AI Risk Level</div>
          <div className="level">{level}</div>
        </div>
        {confidence !== null && (
          <div className="confidence-ring" style={{ '--pct': confidence }}>
            <div className="confidence-ring-inner">
              <span className="val">{confidence}%</span>
              <span className="lbl">Conf.</span>
            </div>
          </div>
        )}
      </div>

      <div className="risk-grid">
        <Item label="Complaint Summary">{risk.complaint_summary}</Item>
        <Item label="Reasoning">{risk.reasoning}</Item>
        <Item label="Patient Impact">{risk.patient_impact}</Item>
        <Item label="Business Impact">{risk.business_impact}</Item>
        <Item label="Possible Root Cause">{risk.possible_root_cause}</Item>
        <Item label="Suggested CAPA">{risk.suggested_capa}</Item>
        <Item label="Regulatory Concerns">{risk.regulatory_concerns}</Item>
        {risk.recommended_actions?.length > 0 && (
          <div className="risk-item">
            <div className="k">Recommended Next Actions</div>
            <ul>
              {risk.recommended_actions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
