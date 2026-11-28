 # MARKET-003 acquisition

User confirmed intended use is permitted on 2026-11-28; this is a user attestation, not independent licence verification. Run only if applicable permissions cover automated retrieval and local archival. No redistribution.

After CI passes, from the repository root on Windows:

```powershell
.\.venv\Scripts\python.exe -m goldedge.acquire --download --confirm-authorized
```

Requests only the 448 previously fixed discovery hours (2015–2021), serially with a two-second delay after downloads. HTTP errors other than 404 and network URL errors stop subsequent network requests in that attempt. Honor any Retry-After or provider access restriction before manually resuming. Do not circumvent throttling. Repeat the same command to reuse checksum-verified cached files; no automatic retry. Missing and invalid hours remain visible. Interrupted writes may require manual inspection of cache files and checksums; do not silently replace changed source bytes.

Run without flags to evaluate existing cache only. Original BI5 files and manifests remain under ignored local/. The existing SQLite experiment registry records each attempt and coverage outcome. It remains tracked, so review metadata before committing; do not upload raw data. No market ranking or alpha inference. Coverage gate is unchanged. The source format and price unit assumptions still require independent verification. Unit tests use mocked requests only. No 2022–2026 data access.
