# Muse AI Creator Bot

Bot otomatis pendaftaran akun [muse.ai](https://muse.ai) menggunakan:
- **Playwright** + Chrome TLS fingerprint via `curl_cffi`
- **Outlook OTP Reader API** (verifikasi email)
- **Proxy Residential USA** (wajib — Muse blokir non-US IP)
- **Capsolver** (Turnstile CAPTCHA bypass)

## Quick Start

1. Double-klik `install.bat`
2. Edit `.env` (isi API key, proxy, invite code)
3. Isi `emails.txt` dengan akun Outlook
4. Double-klik `start.bat`

## Output

| File | Isi |
|------|-----|
| `result_account.txt` | `email\|session_token` (untuk buyer) |
| `result.txt` | `email\|pass\|refresh_token\|client_id` (backup) |

## Cara Buyer Login (Session Cookie)

1. Install **Cookie-Editor** di Chrome
2. Buka `https://muse.ai`
3. Set cookie: Name=`session`, Value=`<token dari result_account.txt>`
4. Refresh → langsung masuk

## ⚠️ Keamanan

File `.env`, `emails.txt`, `result_account.txt`, `result.txt` sudah di-exclude dari git.
