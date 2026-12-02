import assert from "node:assert/strict";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

import { publishArtifact } from "../scripts/publish.mjs";

const PACKAGE_NAME = "test-theme";
const PACKAGE_VERSION = "1.2.3";
const ARTIFACT_NAME = `${PACKAGE_NAME}-${PACKAGE_VERSION}.tgz`;

async function withPackage(callback) {
  const directory = await mkdtemp(join(tmpdir(), "hadal-inkdrop-publish-"));
  const manifestPath = join(directory, "package.json");
  const artifactPath = join(directory, ARTIFACT_NAME);
  try {
    await writeFile(
      manifestPath,
      JSON.stringify({ name: PACKAGE_NAME, version: PACKAGE_VERSION }),
    );
    await writeFile(artifactPath, "release artifact");
    await callback({ artifactPath, manifestPath });
  } finally {
    await rm(directory, { recursive: true });
  }
}

test("uploads the exact release artifact with protected credentials", async () => {
  await withPackage(async ({ artifactPath, manifestPath }) => {
    let request;
    const fetchImpl = async (url, options) => {
      request = { url, options };
      return new Response(JSON.stringify({ ok: true }), { status: 201 });
    };

    const result = await publishArtifact({
      artifactPath,
      manifestPath,
      environment: {
        INKDROP_ACCESS_KEY_ID: "test-key-id",
        INKDROP_SECRET_ACCESS_KEY: "test-secret-key",
      },
      fetchImpl,
      apiUrl: "https://registry.example.test",
    });

    assert.deepEqual(result, {
      name: PACKAGE_NAME,
      version: PACKAGE_VERSION,
    });
    assert.equal(
      request.url.href,
      `https://registry.example.test/v2/packages/${PACKAGE_NAME}/versions`,
    );
    assert.equal(request.options.method, "POST");
    assert.equal(request.options.headers["X-API-KEY"], "1");
    assert.equal(
      request.options.headers.Authorization,
      `Basic ${Buffer.from("test-key-id:test-secret-key").toString("base64")}`,
    );
    assert.ok(request.options.body instanceof FormData);
    assert.equal(request.options.body.get("dryrun"), "false");
    assert.equal(request.options.body.get("tarball").name, ARTIFACT_NAME);
    assert.equal(
      await request.options.body.get("tarball").text(),
      "release artifact",
    );
  });
});

test("fails before upload when a production credential is missing", async () => {
  await withPackage(async ({ artifactPath, manifestPath }) => {
    let called = false;
    await assert.rejects(
      publishArtifact({
        artifactPath,
        manifestPath,
        environment: {
          INKDROP_ACCESS_KEY_ID: "test-key-id",
        },
        fetchImpl: async () => {
          called = true;
          return new Response("", { status: 201 });
        },
      }),
      /Missing required INKDROP_SECRET_ACCESS_KEY/,
    );
    assert.equal(called, false);
  });
});

test("fails on an unsuccessful registry response without exposing credentials", async () => {
  await withPackage(async ({ artifactPath, manifestPath }) => {
    const secret = "sensitive-test-secret";
    await assert.rejects(
      publishArtifact({
        artifactPath,
        manifestPath,
        environment: {
          INKDROP_ACCESS_KEY_ID: "test-key-id",
          INKDROP_SECRET_ACCESS_KEY: secret,
        },
        fetchImpl: async () =>
          new Response(
            JSON.stringify({
              message: `Upload rejected for ${secret}`,
            }),
            { status: 401 },
          ),
      }),
      error => {
        assert.match(error.message, /401 - Upload rejected/);
        assert.match(error.message, /\[REDACTED\]/);
        assert.doesNotMatch(error.message, new RegExp(secret));
        return true;
      },
    );
  });
});

test("rejects an artifact that does not match the manifest", async () => {
  await withPackage(async ({ manifestPath }) => {
    await assert.rejects(
      publishArtifact({
        artifactPath: join(tmpdir(), `${PACKAGE_NAME}-9.9.9.tgz`),
        manifestPath,
        environment: {
          INKDROP_ACCESS_KEY_ID: "test-key-id",
          INKDROP_SECRET_ACCESS_KEY: "test-secret-key",
        },
        fetchImpl: async () => {
          throw new Error("upload should not start");
        },
      }),
      /Artifact name must be test-theme-1\.2\.3\.tgz/,
    );
  });
});

test("rejects a non-HTTPS registry URL before upload", async () => {
  await withPackage(async ({ artifactPath, manifestPath }) => {
    let called = false;
    await assert.rejects(
      publishArtifact({
        artifactPath,
        manifestPath,
        environment: {
          INKDROP_ACCESS_KEY_ID: "test-key-id",
          INKDROP_SECRET_ACCESS_KEY: "test-secret-key",
        },
        fetchImpl: async () => {
          called = true;
          return new Response("", { status: 201 });
        },
        apiUrl: "http://registry.example.test",
      }),
      /must be an HTTPS URL/,
    );
    assert.equal(called, false);
  });
});
