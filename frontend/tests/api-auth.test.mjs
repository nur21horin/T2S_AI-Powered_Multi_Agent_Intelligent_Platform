import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";
import ts from "typescript";

const apiFile = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../lib/api.ts");

async function loadApiModule() {
  const source = readFileSync(apiFile, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2022,
    },
  }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(compiled).toString("base64")}`);
}

function setupBrowserSession() {
  const values = new Map([
    ["t2s_access_token", "expired-access"],
    ["t2s_csrf_token", "csrf-current"],
  ]);
  const redirects = [];
  globalThis.window = {
    sessionStorage: {
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
    location: {
      pathname: "/dashboard/student",
      replace: (url) => redirects.push(url),
    },
  };
  return { values, redirects };
}

const jsonResponse = (body, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { "Content-Type": "application/json" },
});

test("concurrent 401 responses share one cookie refresh and retry with the new token", async () => {
  const { values } = setupBrowserSession();
  let refreshRequests = 0;
  let retriedRequests = 0;

  globalThis.fetch = async (url, init = {}) => {
    if (String(url).endsWith("/auth/refresh")) {
      refreshRequests += 1;
      assert.equal(init.credentials, "include");
      assert.equal(init.headers["X-CSRF-Token"], "csrf-current");
      await new Promise((resolve) => setTimeout(resolve, 20));
      return jsonResponse({ access_token: "fresh-access", csrf_token: "csrf-next" });
    }

    if (String(url).endsWith("/auth/me")) {
      if (init.headers.Authorization === "Bearer expired-access") {
        return jsonResponse({ error: { message: "Expired" } }, 401);
      }
      assert.equal(init.headers.Authorization, "Bearer fresh-access");
      retriedRequests += 1;
      return jsonResponse({ id: "user-id" });
    }

    throw new Error(`Unexpected request: ${url}`);
  };

  const { apiRequest } = await loadApiModule();
  const responses = await Promise.all(
    Array.from({ length: 8 }, () => apiRequest("/auth/me")),
  );

  assert.equal(responses.length, 8);
  assert.equal(refreshRequests, 1);
  assert.equal(retriedRequests, 8);
  assert.equal(values.get("t2s_access_token"), "fresh-access");
  assert.equal(values.get("t2s_csrf_token"), "csrf-next");
});

test("failed refresh clears browser tokens and redirects to login", async () => {
  const { values, redirects } = setupBrowserSession();
  globalThis.fetch = async (url) => {
    if (String(url).endsWith("/auth/me")) {
      return jsonResponse({ error: { message: "Expired" } }, 401);
    }
    if (String(url).endsWith("/auth/refresh")) {
      return jsonResponse({ error: { message: "Invalid refresh session" } }, 401);
    }
    throw new Error(`Unexpected request: ${url}`);
  };

  const { apiRequest, ApiError } = await loadApiModule();
  await assert.rejects(apiRequest("/auth/me"), (error) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.status, 401);
    return true;
  });

  assert.equal(values.has("t2s_access_token"), false);
  assert.equal(values.has("t2s_csrf_token"), false);
  assert.deepEqual(redirects, ["/login"]);
});

test("registration sends the backend schema and preserves field validation and conflict errors", async () => {
  let requestBody;
  globalThis.fetch = async (_url, init) => {
    requestBody = JSON.parse(init.body);
    return jsonResponse({
      error: {
        code: "validation_error",
        message: "Request validation failed.",
        details: [{ field: "body.password", message: "String should have at least 12 characters." }],
      },
    }, 422);
  };
  const { registerAccount, ApiError } = await loadApiModule();
  await assert.rejects(registerAccount("person@example.com", "A Person", "short"), (error) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.status, 422);
    assert.equal(error.details[0].field, "body.password");
    return true;
  });
  assert.deepEqual(requestBody, {
    email: "person@example.com",
    full_name: "A Person",
    password: "short",
  });

  globalThis.fetch = async () => jsonResponse({
    error: { code: "conflict", message: "An account with this email already exists." },
  }, 409);
  await assert.rejects(registerAccount("person@example.com", "A Person", "long-enough-password"), (error) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.status, 409);
    assert.match(error.message, /already exists/);
    return true;
  });
});
