#!/usr/bin/env node

import { readFile } from "node:fs/promises";
import { basename, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const DEFAULT_API_URL = "https://api.inkdrop.app";

function requireCredential(environment, name) {
  const value = environment[name];
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`Missing required ${name} environment variable`);
  }
  return value;
}

function redactCredentials(message, credentials) {
  return credentials.reduce(
    (result, credential) =>
      credential ? result.replaceAll(credential, "[REDACTED]") : result,
    message,
  );
}

function responseMessage(status, body, credentials) {
  let message;
  try {
    const payload = JSON.parse(body);
    const detail =
      typeof payload.message === "string"
        ? payload.message
        : typeof payload.error === "string"
          ? payload.error
          : "";
    message = detail ? `${status} - ${detail.slice(0, 500)}` : `${status}`;
  } catch {
    message = `${status}${body ? ` - ${body.slice(0, 500)}` : ""}`;
  }
  return redactCredentials(message, credentials);
}

export async function publishArtifact({
  artifactPath,
  manifestPath,
  environment = process.env,
  fetchImpl = globalThis.fetch,
  apiUrl = DEFAULT_API_URL,
}) {
  if (!artifactPath || !manifestPath) {
    throw new Error("Artifact and manifest paths are required");
  }

  const accessKeyId = requireCredential(
    environment,
    "INKDROP_ACCESS_KEY_ID",
  );
  const secretAccessKey = requireCredential(
    environment,
    "INKDROP_SECRET_ACCESS_KEY",
  );
  const manifest = JSON.parse(await readFile(manifestPath, "utf8"));
  const expectedArtifact = `${manifest.name}-${manifest.version}.tgz`;
  if (basename(artifactPath) !== expectedArtifact) {
    throw new Error(
      `Artifact name must be ${expectedArtifact}, got ${basename(artifactPath)}`,
    );
  }
  if (typeof fetchImpl !== "function") {
    throw new Error("A fetch implementation is required");
  }

  const endpointBase = new URL(apiUrl);
  if (
    endpointBase.protocol !== "https:" ||
    endpointBase.username ||
    endpointBase.password ||
    !endpointBase.hostname
  ) {
    throw new Error("Inkdrop API URL must be an HTTPS URL without credentials");
  }

  const archive = await readFile(artifactPath);
  const body = new FormData();
  body.append(
    "tarball",
    new Blob([archive], { type: "application/gzip" }),
    expectedArtifact,
  );
  body.append("dryrun", "false");

  const endpoint = new URL(
    `/v2/packages/${encodeURIComponent(manifest.name)}/versions`,
    endpointBase,
  );
  const authorization = Buffer.from(
    `${accessKeyId}:${secretAccessKey}`,
    "utf8",
  ).toString("base64");
  const response = await fetchImpl(endpoint, {
    method: "POST",
    headers: {
      Accept: "application/json",
      Authorization: `Basic ${authorization}`,
      "X-API-KEY": "1",
    },
    body,
    signal: AbortSignal.timeout(60_000),
  });
  const responseBody = await response.text();
  if (!response.ok) {
    throw new Error(
      `Inkdrop registry upload failed: ${responseMessage(
        response.status,
        responseBody,
        [accessKeyId, secretAccessKey, authorization],
      )}`,
    );
  }

  return {
    name: manifest.name,
    version: manifest.version,
  };
}

async function main() {
  const [, , artifactPath, manifestPath] = process.argv;
  if (process.argv.length !== 4) {
    throw new Error("Usage: node scripts/publish.mjs <artifact.tgz> <package.json>");
  }
  const published = await publishArtifact({ artifactPath, manifestPath });
  console.log(`Uploaded ${published.name}@${published.version} to Inkdrop registry`);
}

const entrypoint = process.argv[1]
  ? pathToFileURL(resolve(process.argv[1])).href
  : "";
if (entrypoint === import.meta.url) {
  main().catch(error => {
    console.error(error instanceof Error ? error.message : error);
    process.exitCode = 1;
  });
}
