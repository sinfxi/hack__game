// Cyber Arena — Cloudflare Worker + Container
//
// One singleton Durable Object owns one Container which runs the Python app
// (`python -m app.main`: Telegram bot polling + FastAPI panel + APScheduler).
//
// - Public Worker URL  -> Durable Object -> http://container:8000 (FastAPI panel)
// - Cron trigger (every minute) -> pings the Durable Object so the container
//   is started after deploys/crashes and never sleeps while the bot is online.
// - Secrets (BOT_TOKEN, WEB_SECRET, DATABASE_URL, ...) live in Worker bindings
//   and are passed to the container process as environment variables.

import { DurableObject } from "cloudflare:workers";

const SINGLETON_NAME = "cyber-arena-singleton";
const CONTAINER_PORT = 8000;
const INACTIVITY_TIMEOUT_MS = 15 * 60 * 1000;
const READY_ATTEMPTS = 150;
const READY_DELAY_MS = 250;

/** Build the environment passed to `python -m app.main` inside the container. */
function containerEnv(env) {
  const out = {
    HOST: "0.0.0.0",
    PORT: String(CONTAINER_PORT),
    PYTHONUNBUFFERED: "1",
    TZ: String(env.TZ || "Asia/Tehran"),
  };

  const base = String(env.WEB_BASE_URL || "").trim();
  if ((base.startsWith("https://") || base.startsWith("http://")) && !base.includes("REPLACE-WITH")) {
    out.WEB_BASE_URL = base;
  }

  for (const key of ["BOT_TOKEN", "WEB_SECRET", "DATABASE_URL", "OWNER_TG_ID", "DEFAULT_GROUP_CHAT_ID"]) {
    const value = env[key];
    if (value === undefined || value === null) continue;
    const text = String(value).trim();
    if (text) out[key] = text;
  }
  return out;
}

/** Do not boot the container until the bot token exists, so it does not crash-loop. */
function configProblem(env) {
  const token = String(env.BOT_TOKEN || "").trim();
  if (!token || token === "CHANGE_ME" || !token.includes(":")) {
    return (
      "BOT_TOKEN secret is not set for this Worker.\n" +
      "Add it in Cloudflare Dashboard -> Workers & Pages -> cyber-arena -> Settings -> Variables and Secrets,\n" +
      "or run: npx wrangler secret put BOT_TOKEN"
    );
  }
  return null;
}

function singleton(env) {
  const ns = env.CYBER_ARENA;
  if (!ns) throw new Error("CYBER_ARENA Durable Object binding is missing in wrangler.jsonc");
  if (typeof ns.getByName === "function") return ns.getByName(SINGLETON_NAME);
  return ns.get(ns.idFromName(SINGLETON_NAME));
}

export class CyberArenaContainer extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.starting = undefined;
    this.monitoring = undefined;
    const container = ctx.container;
    if (container && container.running) {
      // The Durable Object restarted while its container is still running:
      // restore the inactivity timeout (it is not persisted across DO restarts).
      void ctx
        .blockConcurrencyWhile(() => container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS))
        .catch((err) => console.error("Restoring container inactivity timeout failed:", err));
    }
  }

  async fetch(request) {
    const container = this.ctx.container;
    if (!container) {
      return new Response("No container is configured for this Durable Object.", { status: 503 });
    }

    // Share startup across concurrent requests; retry after a failed attempt.
    this.starting ??= this.ensureRunning(container).finally(() => {
      this.starting = undefined;
    });

    try {
      await this.starting;
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      console.error("Cyber Arena container failed to start:", err);
      return new Response("Cyber Arena container failed to start: " + message, {
        status: 503,
        headers: { "content-type": "text/plain; charset=utf-8" },
      });
    }

    // Forward the request (panel page, form posts, /health) to the container.
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    url.port = "";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("host");
    return container.getTcpPort(CONTAINER_PORT).fetch(forwarded);
  }

  async ensureRunning(container) {
    if (!container.running) {
      container.start({
        image: container.images.base,
        enableInternet: true,
        env: containerEnv(this.env),
      });
      this.observeExit(container);
      await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
      await this.waitUntilReady(container);
      return;
    }
    this.observeExit(container);
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
  }

  async waitUntilReady(container) {
    const port = container.getTcpPort(CONTAINER_PORT);
    for (let attempt = 0; attempt < READY_ATTEMPTS; attempt += 1) {
      if (!container.running) {
        throw new Error("container exited during startup (check the container logs in the Cloudflare dashboard)");
      }
      try {
        const res = await port.fetch("http://container/health", { signal: AbortSignal.timeout(2000) });
        await res.body?.cancel();
        if (res.ok) return;
      } catch (err) {
        // The HTTP server is not listening yet — keep waiting.
      }
      await scheduler.wait(READY_DELAY_MS);
    }
    throw new Error("container did not become ready on port " + CONTAINER_PORT);
  }

  observeExit(container) {
    if (this.monitoring) return;
    this.monitoring = container
      .monitor()
      .then(() => console.log("Cyber Arena container exited"))
      .catch((err) => console.error("Cyber Arena container errored:", err))
      .finally(() => {
        this.monitoring = undefined;
      });
    this.ctx.waitUntil(this.monitoring);
  }
}

export default {
  async fetch(request, env) {
    const problem = configProblem(env);
    if (problem) {
      return new Response(problem, { status: 503, headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    try {
      return await singleton(env).fetch(request);
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      return new Response("Cyber Arena is unavailable: " + message, { status: 503 });
    }
  },

  async scheduled(controller, env, ctx) {
    const problem = configProblem(env);
    if (problem) {
      console.warn("Keepalive skipped: " + problem);
      return;
    }
    // Wake the Durable Object every minute: starts the container if needed and
    // resets the inactivity timeout so the Telegram bot stays online 24/7.
    const keepalive = singleton(env)
      .fetch("https://container/health", { headers: { "x-cyber-keepalive": "1" } })
      .then(async (res) => {
        await res.body?.cancel();
        if (!res.ok) console.warn("Keepalive /health returned " + res.status);
      })
      .catch((err) => console.error("Keepalive failed:", err));
    ctx.waitUntil(keepalive);
  },
};
