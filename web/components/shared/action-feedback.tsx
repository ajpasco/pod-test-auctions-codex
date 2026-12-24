export function ActionFeedback({ progress, error }: { progress?: string; error?: string }) {
  return (
    <>
      <div role="status">{progress}</div>
      {error && <p className="error" role="alert">{error}</p>}
    </>
  );
}
