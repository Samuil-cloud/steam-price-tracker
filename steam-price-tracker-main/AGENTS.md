<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `add_connector` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Static Django-port deliverable
- The real deliverable is the static site in site/ (*.html, assets/, PORTING.md; kept out of the root because the build treats a root assets/ folder as server files and fails); the React/TanStack scaffold is ignored. Why: the user ports pages by hand into Django templates.
- Root pages are generated from /tmp-independent conventions: header/footer/messages regions must stay byte-identical across all 7 pages; edit every page in lockstep. Why: they are extracted into base.html.
- Only Bootstrap 5.3 / Bootstrap Icons / Chart.js 4 via CDN, one app.css (st- prefix) and one charts.js; no build step, must work over file://. Why: user's hard constraint.
- Porting markers are HTML comments (BLOCK, FOR/ENDFOR, VAR, URL, CSRF, IF/ELSE/ENDIF), never real DTL tags. Why: pages must render mock data cleanly.
