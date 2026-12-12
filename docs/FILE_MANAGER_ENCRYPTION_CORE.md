# File Manager and Encryption Core

This branch adds a Python service foundation in `jarvis_storage.py`.

## Scope

Only two implementation areas are in scope:

1. **File Manager / Supabase Storage** — list buckets, list objects, create folder markers, upload and download files.
2. **Encryption Core** — password-based encryption/decryption of individual files and folder archives.

Hologram Core is intentionally not implemented here.

## Configuration

Install dependencies, copy `.env.example` to `.env`, and configure:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

The real `.env` is ignored by Git. Never place secrets in QML, prompts, logs, or source code. For production, prefer a dedicated least-privilege Supabase key or a trusted local backend that mediates access.

## Security boundary

`JarvisStorage` requires an injected owner-session validator. Every public storage/vault operation checks it. This module is deliberately **not registered as an LLM tool**. The current repository does not yet have a completed owner authentication/session provider, so voice commands and UI wiring are intentionally deferred rather than bypassing OWNER authorization.

## Encryption format

Versioned `JARVISENC1` container using Argon2id (per-object random salt) and AES-256-GCM (random 96-bit nonce; authenticated header). Wrong passwords and modified ciphertext fail authentication. Existing plaintext files are retained; outputs are written to new paths and never silently overwrite existing files.

Folder encryption creates an encrypted ZIP archive. Folder decryption rejects traversal paths and symlinks and removes partial output on failure.

## Current limits

- Objects and encrypted payloads are capped at 256 MiB.
- Operations currently buffer data in memory; streaming encryption is a future hardening task before using very large files.
- Supabase Storage folders are key prefixes; `.keep` creates a visible marker object.
- This is a service foundation, not a finished Admin UI or voice workflow.
