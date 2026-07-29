// Controlled vocabularies - kept in sync with backend schemas/complaint.py.
export const COMPLAINT_SOURCES = [
  'Hospital', 'Pharmacy', 'Distributor', 'Patient',
  'Healthcare Professional', 'Regulatory Body', 'Internal', 'Other',
];

export const COMPLAINT_TYPES = [
  'Product Quality Defect', 'Packaging Defect', 'Labeling Error',
  'Contamination', 'Adverse Event', 'Efficacy Issue', 'Foreign Particle',
  'Broken/Damaged Product', 'Wrong Product/Mix-up', 'Temperature Excursion',
  'Documentation Error', 'Other',
];

export const SEVERITY_LEVELS = ['Low', 'Medium', 'High', 'Critical'];
export const PRIORITY_LEVELS = ['Low', 'Medium', 'High', 'Urgent'];

export const FIELD_LABELS = {
  complaint_source: 'Complaint Source',
  customer_name: 'Customer Name',
  product_name: 'Product Name',
  product_strength: 'Product Strength / Variant',
  batch_number: 'Batch Number',
  manufacturing_date: 'Manufacturing Date',
  expiry_date: 'Expiry Date',
  quantity_affected: 'Quantity Affected',
  complaint_type: 'Complaint Type',
  complaint_date: 'Complaint Date',
  description: 'Detailed Complaint Description',
  initial_severity: 'Initial Severity',
  priority: 'Priority',
};

export const CHAT_SUGGESTIONS = [
  'Why is this high risk?',
  'Summarise this complaint.',
  'What information is missing?',
  'What should QA investigate?',
  'Suggest corrective actions.',
];

export const EDIT_SUGGESTIONS = [
  'Change severity to High.',
  'Customer name should be Apollo Hospital.',
  'Update quantity affected to 40.',
  'Complaint type should be Packaging Defect.',
];

// One-click demo complaints for the "Describe / Paste" mode. Each exercises a
// different complaint type so the AI reasoning is easy to evaluate.
export const SAMPLE_COMPLAINTS = [
  {
    label: '💉 Foreign particles (Critical)',
    text: `Apollo Hospital's pharmacy received Amoxicillin 500mg injection vials, batch AMX-2024-0847, manufactured 12 March 2024, expiring March 2026. On 22 July 2026 nursing staff noticed visible black particulate matter inside 40 vials before administration. No patient has been dosed. Given the sterile nature of the product, please investigate urgently and advise whether a recall is required. — Dr. Meera Nair, Chief Pharmacist.`,
  },
  {
    label: '🏷️ Labeling error (High)',
    text: `Dr. Sunita Kapoor at Max Super Speciality Hospital reports that a patient returned a sealed bottle of Atorvastatin 20mg tablets, batch ATV-20-5521 (mfg 18 Nov 2025, exp 17 Nov 2027, 30 tablets), because the bottle's front label printed "Atorvastatin 40mg" while the carton and blister foil correctly stated 20mg. No tablets were ingested. This strength mislabelling risks a two-fold dosing error across the batch.`,
  },
  {
    label: '💊 Broken tablets (Medium)',
    text: `Fortis Healthcare reports that a batch of Metformin Hydrochloride 850mg tablets, lot MET-77B (mfg 05 Jan 2026, exp 04 Jan 2028), showed brownish discolouration and cracked/crumbled tablets inside sealed blisters. Approximately 60 tablets are affected. Stock has been quarantined; no adverse reactions reported. Requesting investigation and recall assessment.`,
  },
];
