/** Minimal frontend todo list (walkthrough stub). */
export type Todo = { id: string; title: string };

export function Todos({ items }: { items: Todo[] }) {
  return (
    <ul>
      {items.map((t) => (
        <li key={t.id}>{t.title}</li>
      ))}
    </ul>
  );
}
