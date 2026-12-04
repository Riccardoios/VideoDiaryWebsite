/**
 * videodiary.io edge Worker.
 *
 * The site itself is static HTML in website/, served by the ASSETS binding.
 * This script only adds the agent-facing behaviour that static files can't:
 *
 *  1. Markdown negotiation. A page requested with `Accept: text/markdown`
 *     gets its Markdown copy (generated next to each page by
 *     scripts/build_agent_files.py) instead of the HTML. Browsers never ask
 *     for Markdown, so they keep getting HTML.
 *  2. Link headers on every page pointing agents at that Markdown copy and
 *     at /llms.txt (RFC 8288).
 *
 * Anything else, including every non-page file, is passed through untouched.
 */

// Keep in sync with the Content-Signal line in website/robots.txt.
const CONTENT_SIGNAL = "search=yes, ai-input=yes, ai-train=yes";
// Canonical links always point here, whichever hostname served the request.
const CANONICAL_ORIGIN = "https://videodiary.io";

export default {
  async fetch(request, env) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return env.ASSETS.fetch(request);
    }
    const url = new URL(request.url);

    // Direct request for a Markdown copy, e.g. /guides/foo.md or /llms.txt's links.
    if (url.pathname.endsWith(".md")) {
      const res = await env.ASSETS.fetch(request);
      return res.ok ? markdownResponse(res, request, pageUrlFor(url.pathname)) : res;
    }

    const candidates = markdownCandidates(url.pathname);
    if (candidates.length === 0) {
      return env.ASSETS.fetch(request); // robots.txt, sitemap.xml, favicon, ...
    }

    if (prefersMarkdown(request.headers.get("Accept"))) {
      const found = await findMarkdown(env, url, candidates, request.method);
      if (found) {
        return markdownResponse(found.res, request, pageUrlFor(found.path));
      }
    }

    const res = await env.ASSETS.fetch(request);
    if (!isHtml(res)) {
      return res; // redirects (e.g. /guides -> /guides/), 404s
    }
    const headers = new Headers(res.headers);
    headers.append("Vary", "Accept");
    const found = await findMarkdown(env, url, candidates, "HEAD");
    if (found) {
      headers.append("Link", `<${found.path}>; rel="alternate"; type="text/markdown"`);
    }
    headers.append("Link", '</llms.txt>; rel="describedby"; type="text/plain"');
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  },
};

/** Paths where a page's Markdown copy may live: /about -> /about.md, / -> /index.md. */
function markdownCandidates(pathname) {
  if (pathname.endsWith("/")) return [`${pathname}index.md`];
  const last = pathname.slice(pathname.lastIndexOf("/") + 1);
  if (last.endsWith(".html")) return [`${pathname.slice(0, -5)}.md`];
  if (last.includes(".")) return []; // a file, not a page
  return [`${pathname}.md`, `${pathname}/index.md`];
}

async function findMarkdown(env, url, candidates, method) {
  for (const path of candidates) {
    const res = await env.ASSETS.fetch(new Request(new URL(path, url), { method }));
    if (res.ok) return { path, res };
  }
  return null;
}

/** The HTML page a Markdown copy belongs to: /index.md -> /, /guides/foo.md -> /guides/foo. */
function pageUrlFor(mdPath) {
  const page = mdPath.endsWith("/index.md") ? mdPath.slice(0, -"index.md".length) : mdPath.slice(0, -3);
  return CANONICAL_ORIGIN + page;
}

async function markdownResponse(res, request, pageUrl) {
  const headers = new Headers(res.headers);
  headers.set("Content-Type", "text/markdown; charset=utf-8");
  headers.append("Vary", "Accept");
  headers.set("Content-Signal", CONTENT_SIGNAL);
  headers.append("Link", `<${pageUrl}>; rel="canonical"`);
  headers.delete("Content-Security-Policy-Report-Only");
  if (request.method === "HEAD") {
    return new Response(null, { status: res.status, headers });
  }
  const text = await res.text();
  // Rough token estimate, same bytes/4 heuristic Cloudflare's own converter uses.
  headers.set("x-markdown-tokens", String(Math.ceil(new TextEncoder().encode(text).length / 4)));
  headers.delete("Content-Length");
  return new Response(text, { status: res.status, headers });
}

/** True when the client ranks text/markdown at least as high as text/html. */
function prefersMarkdown(accept) {
  if (!accept || !accept.toLowerCase().includes("text/markdown")) return false;
  let markdown = 0;
  let html = 0;
  for (const part of accept.toLowerCase().split(",")) {
    const [type, ...params] = part.split(";").map((s) => s.trim());
    const qParam = params.find((p) => p.startsWith("q="));
    const q = qParam ? Number.parseFloat(qParam.slice(2)) : 1;
    if (Number.isNaN(q)) continue;
    if (type === "text/markdown") markdown = Math.max(markdown, q);
    else if (type === "text/html") html = Math.max(html, q);
  }
  return markdown > 0 && markdown >= html;
}

function isHtml(res) {
  return res.ok && (res.headers.get("Content-Type") || "").includes("text/html");
}
