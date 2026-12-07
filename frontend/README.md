# Minute Frontend

### Development

To spin up the frontend

```
npm run dev
```

### Unit tests (Vitest)

```bash
npm run test
```

### Microphone defaults

Settings stores separate in-person and online microphone defaults per user in
this browser. Refreshing the device list preserves unsaved choices that remain
available and only falls back for disconnected devices; it does not save the draft.
Both recording flows wait for the account query to settle before applying a
saved default. Per-recording overrides remain independent of saved preferences.
If the account or saved preferences cannot be loaded, recording uses an available
microphone with a visible warning.

### OpenAPI

After creating or modifying a FastAPI route, regenerate the frontend API client:

```bash
npm run openapi-ts
```

This command will:

1. Generate the latest OpenAPI specification (`fetch-openapi-spec`).
2. Generate the frontend API client from that specification (`generate-client`).

### Feature flags

Two routes are exposed:

- `GET /feature-flags` — the full feature flags configuration document. Wrapped by the
  `useFeatureFlags()` hook.
- `GET /feature-flags/{flag_name}` — whether a single named flag is enabled. Wrapped by the
  `useFeatureFlag(flagName)` hook, which fails closed (`enabled: false`) if the request errors,
  rather than surfacing the error to the caller.

Both hooks live in `hooks/use-feature-flags.ts`. For Server Components, `lib/feature-flags.ts`
exports `getServerFeatureFlag(flagName)`, a server-only equivalent (see below).

#### Retrieval & usage

- `useFeatureFlag`/`useFeatureFlags` are Client Component hooks (`'use client'`, built on
  `useQuery`) — only callable from Client Components.
- `useFeatureFlag` is `enabled: false` while loading, then re-renders once resolved. For flags
  gating routing or first paint, this causes a visible flash/layout shift — use
  `getServerFeatureFlag` in the parent Server Component instead, and pass the result down as a
  prop.
- `getServerFeatureFlag` calls the backend directly (not via `/api/proxy`) and forwards the
  request's ALB auth header, matching `proxy.ts`'s approach for its own backend calls. Fail-closed
  like the hooks, and memoised per request via `cache()`.

Take care over _where_ a flag is enforced, depending on what it's gating:

- A purely cosmetic UI toggle (e.g. showing/hiding a banner) can safely be rendered conditionally
  based on the flag value alone.
- A feature whose UI triggers a server-side action (e.g. a button that calls a mutation/API route)
  must also be gated **in the route itself**. A frontend flag only controls what's rendered, it
  cannot stop a client from calling the underlying API directly (e.g. via devtools or a raw
  request), so without server-side enforcement the flag only hides the feature rather than
  actually restricting access to it.
