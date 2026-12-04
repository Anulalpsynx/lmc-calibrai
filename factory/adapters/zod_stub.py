"""Stub adapter for colinhacks/zod (TypeScript, pnpm, vitest). NOT implemented.

What a working adapter needs (see TECHNICAL.md, "Extending to other repositories"):
- env_dockerfile: node:22 image pinned by digest, corepack + pnpm (zod >= 4.6 dropped pnpm; pin a
  release such as v4.5.4), `pnpm install --frozen-lockfile && pnpm build` at build time.
- source_dir: packages/zod/src (artifact path), tests in packages/zod/src/**/tests.
- report: `vitest run --reporter=json` parsed into node ids `<file> > <describe> > <test>`.
- mutation operators: a TypeScript AST mutator (e.g. via ts-morph) instead of Python's ast.
"""


class ZodAdapter:
    name = "zod"

    def __getattr__(self, item):
        raise NotImplementedError(
            "The zod adapter is a documented stub. Only the click adapter is implemented; "
            "see factory/adapters/zod_stub.py for what it needs."
        )
