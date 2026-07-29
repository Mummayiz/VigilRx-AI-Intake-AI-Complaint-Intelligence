import { useDispatch } from 'react-redux';
import { updateField } from '../../store/slices/complaintSlice';

/**
 * Reusable controlled form field. Renders input / select / textarea and wires
 * changes back to the Redux complaint form. Highlights changed + missing fields.
 */
export default function Field({
  name,
  label,
  value,
  type = 'text',
  options,
  changed,
  missing,
  full,
  placeholder,
}) {
  const dispatch = useDispatch();
  const onChange = (e) =>
    dispatch(updateField({ field: name, value: e.target.value }));

  const cls = [
    'field',
    full ? 'full' : '',
    changed ? 'changed' : '',
    missing ? 'missing' : '',
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={cls}>
      <label htmlFor={name}>{label}</label>
      {options ? (
        <select id={name} value={value || ''} onChange={onChange}>
          <option value="">— Select —</option>
          {options.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>
      ) : type === 'textarea' ? (
        <textarea
          id={name}
          value={value || ''}
          onChange={onChange}
          placeholder={placeholder}
          rows={4}
        />
      ) : (
        <input
          id={name}
          type={type}
          value={value || ''}
          onChange={onChange}
          placeholder={placeholder}
        />
      )}
    </div>
  );
}
