export default function Home() {
  return (
    <main className="container flex min-h-screen flex-col items-center justify-center gap-4 text-center">
      <h1 className="text-3xl font-semibold tracking-tight">
        Rusborn Training Platform
      </h1>
      <p className="max-w-md text-muted-foreground">
        Phase 0 scaffold. Auth, content upload, ingestion, RAG, training
        agents, assessment and analytics land in the phases that follow.
      </p>
    </main>
  );
}
