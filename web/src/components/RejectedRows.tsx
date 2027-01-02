import type { Rejected } from '../api/importApi'

export function RejectedRows({ rows }: { rows: Rejected[] }) {
  if (rows.length === 0) return null
  return (
    <table>
      <thead>
        <tr><th>Row</th><th>What is wrong</th></tr>
      </thead>
      <tbody>
        {rows.map(({ row, problems }) => (
          <tr key={row}>
            <td>{row}</td>
            <td>{problems.join('; ')}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
