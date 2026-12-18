export default function DataGrid({ columns: allColumns, rows: allRows }: { columns: string[]; rows: unknown[][] }) {
  // the "extractor" column stores the provider name, so it is not shown
  const keep = allColumns.map((_, i) => i).filter((i) => allColumns[i] !== "extractor");
  const columns = keep.map((i) => allColumns[i]);
  const rows = allRows.map((r) => keep.map((i) => r[i]));
  return (
    <table className="data">
      <thead>
        <tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr>
      </thead>
      <tbody>
        {rows.length ? (
          rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => {
                if (v === null || v === undefined) return <td key={j} className="null">null</td>;
                const t = typeof v === "object" ? JSON.stringify(v) : String(v);
                return <td key={j} title={t}>{t}</td>;
              })}
            </tr>
          ))
        ) : (
          <tr><td colSpan={columns.length} className="null">No rows</td></tr>
        )}
      </tbody>
    </table>
  );
}
