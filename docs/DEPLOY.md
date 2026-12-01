# Deploy guide

## 1. Run with Docker on your computer (Windows / Mac / Linux)
1. Install and start **Docker Desktop**; wait for "Engine running". Check: `docker version` shows a Client *and* a Server section.
2. In the project folder create `.env` (Windows PowerShell):
```powershell
$b = New-Object byte[] 48; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
@"
SECRET_KEY=$([Convert]::ToBase64String($b))
DEMO_PASSWORD=Choose-A-Password-1
POSTGRES_PASSWORD=Choose-Another-1
SEED_DEMO_USERS=true
"@ | Set-Content -Encoding ascii .env
```
(Mac/Linux: copy `.env.example` to `.env` and edit the values.)
3. Run `docker compose up --build`. The first build takes about 6 minutes. It is ready when the logs show `Uvicorn running on http://0.0.0.0:8000`.
4. Open http://localhost:8080 (public portal). For officers: **Officer login** with `admin@mplads.test` and your `DEMO_PASSWORD`.
5. In the officer area open **Data & Evaluation**, click **Load simulated data**, then **Run detection**. Refresh the public site to see the works.

Stop: `docker compose down` (keeps data). Start again: `docker compose up -d`. Wipe all data: `docker compose down -v`.
After editing any file, rebuild with `docker compose up -d --build`.

## 2. Deploy to a server
You need an Ubuntu 24.04 VM (2 vCPU, 4 GB RAM), a domain name pointing at it, and ports 22, 80 and 443 open.

```bash
# on your PC
scp mplads-ai.zip USER@SERVER_IP:~
ssh USER@SERVER_IP

# on the server: install Docker, then log out and back in
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER

# unzip and configure
sudo apt install -y unzip && unzip mplads-ai.zip && cd mplads-ai
printf 'SECRET_KEY=%s\nDEMO_PASSWORD=Choose-A-Strong-Password-1\nPOSTGRES_PASSWORD=%s\nSEED_DEMO_USERS=true\n' "$(openssl rand -base64 48)" "$(openssl rand -hex 16)" > .env

# keep the app private to the server (replace YOUR_DOMAIN)
sed -i 's/"8000:8000"/"127.0.0.1:8000:8000"/; s/"8080:80"/"127.0.0.1:8080:80"/; s#http://localhost:8080#https://YOUR_DOMAIN#' docker-compose.yml
docker compose up -d --build

# HTTPS with Caddy (replace YOUR_DOMAIN)
sudo apt install -y caddy
printf 'YOUR_DOMAIN {\n  reverse_proxy 127.0.0.1:8080\n}\n' | sudo tee /etc/caddy/Caddyfile
sudo systemctl reload caddy

# firewall
sudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
```
Open `https://YOUR_DOMAIN`.
Routine commands: `docker compose logs -f api` (errors), `docker compose exec db pg_dump -U mplads mplads > backup.sql` (backup), `docker compose up -d --build` (after uploading a new version).
A quick temporary public link without a server: `cloudflared tunnel --url http://localhost:8080`.

## 3. Things to know
- Users are created once, at first start. Changing `DEMO_PASSWORD` later has no effect (`docker compose down -v` re-creates them and wipes the data).
- `SEED_DEMO_USERS=false` leaves no users at all. Create an admin by hand (README, "Create a user").
- The public site and officer system are one deployment but separate code paths. For a real deployment, serve them on separate hostnames and give the public API a read-only database role limited to a `public` schema of views.
- Map tiles load from OpenStreetMap (internet needed). Use your own tile provider for heavy use.
- The public API has a per-IP rate limit. Behind a proxy it uses the first `X-Forwarded-For` address, so do not expose the API port directly to the internet.
- This is a prototype on simulated data. Keep the "not an official portal" notices, use strong passwords, restrict access, and do not load real or sensitive data until user management, login lockout, database migrations and a security review exist.
